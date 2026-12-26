//! Photos and files from the phone. They land in Downloads\Cookimote, under a name that never replaces another file.
use crate::app::app;
use crate::asks::{Answer, Ask};
use crate::plat;
use crate::session::Session;
use crate::util::Lock;
use serde_json::json;
use std::fs::{self, File};
use std::io::{self, Read, Write};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

/// Turns whatever the phone calls the file into something Windows accepts.
pub fn safe_name(n: &str) -> String {
    let n: String = n.rsplit(['/', '\\']).next().unwrap_or("").chars().map(|c| if c.is_control() || "<>:\"|?*".contains(c) { '_' } else { c }).collect();
    let n = n.trim().trim_end_matches(['.', ' ']).trim_start_matches('.');
    let (stem, ext) = match n.rsplit_once('.') {
        Some((s, e)) if !s.is_empty() && !e.is_empty() && e.chars().count() <= 10 => (s, format!(".{e}")),
        _ => (n, String::new()),
    };
    let stem: String = stem.chars().take(120).collect();
    let up = stem.split('.').next().unwrap_or("").trim_end().to_ascii_uppercase();
    let device = matches!(up.as_str(), "CON" | "PRN" | "AUX" | "NUL") || (up.len() == 4 && (up.starts_with("COM") || up.starts_with("LPT")) && up.as_bytes()[3].is_ascii_digit());
    match stem.trim_end() {
        "" => format!("cookie{ext}"),
        s if device => format!("_{s}{ext}"),
        s => format!("{s}{ext}"),
    }
}

fn free_name(dir: &Path, name: &str) -> PathBuf {
    let (stem, ext) = match name.rsplit_once('.') {
        Some((s, e)) => (s.to_string(), format!(".{e}")),
        None => (name.to_string(), String::new()),
    };
    (1..10_000).map(|i| dir.join(if i == 1 { name.to_string() } else { format!("{stem} ({i}){ext}") })).find(|p| !p.exists()).unwrap_or_else(|| dir.join(name))
}

struct Partial(PathBuf);
impl Drop for Partial {
    fn drop(&mut self) {
        let _ = fs::remove_file(&self.0);
    }
}

pub fn receive(from: &Arc<Session>, a: Ask) -> Answer {
    let Some(size) = a.size else { return Answer::no(411, "") };
    let dir = plat::inbox();
    if plat::free_space(&dir).is_some_and(|f| f < size.saturating_add(200 << 20)) {
        app().event("file-full", &[]);
        return Answer::no(507, "");
    }
    let name = safe_name(a.q("n"));
    let mut coming = Coming::begin(from);
    match store(a.body, size, &dir, &name, &|| from.removed()) {
        Ok(p) => {
            let shown = p.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or(name);
            app().event("file", &[&shown, &from.name()]);
            coming.name = Some(shown.clone());
            Answer::json(200, json!({"name": shown}))
        }
        Err(e) => {
            // The phone went away or gave up: nothing half-finished is left behind.
            if !matches!(e.kind(), io::ErrorKind::UnexpectedEof | io::ErrorKind::ConnectionReset | io::ErrorKind::ConnectionAborted) {
                app().event("file-failed", &[&name, &e.to_string()]);
            }
            Answer::no(if e.kind() == io::ErrorKind::StorageFull { 507 } else { 500 }, &e.to_string())
        }
    }
}

// ---- one notification for all that come together ----

/// Files that one device sends one after the other.
struct Pile {
    device: String,
    from: String,
    /// How many are on their way right now.
    going: usize,
    names: Vec<String>,
    last: Instant,
}
static PILES: Mutex<Vec<Pile>> = Mutex::new(Vec::new());
/// A device sends the next one at once. If none has begun after this long, that was all.
const CALM: Duration = Duration::from_millis(1200);

/// One file on its way. `name` is what it is called in its folder, once it is there.
struct Coming {
    device: String,
    name: Option<String>,
}
impl Coming {
    fn begin(from: &Session) -> Coming {
        let device = if from.device.is_empty() { from.name() } else { from.device.clone() };
        let mut l = PILES.get();
        match l.iter_mut().find(|p| p.device == device) {
            Some(p) => p.going += 1,
            None => {
                l.push(Pile { device: device.clone(), from: from.name(), going: 1, names: Vec::new(), last: Instant::now() });
                let d = device.clone();
                let _ = std::thread::Builder::new().name("pile".into()).stack_size(256 << 10).spawn(move || tell(&d));
            }
        }
        Coming { device, name: None }
    }
}
impl Drop for Coming {
    fn drop(&mut self) {
        if let Some(p) = PILES.get().iter_mut().find(|p| p.device == self.device) {
            p.going -= 1;
            p.last = Instant::now();
            p.names.extend(self.name.take());
        }
    }
}
/// Waits until no more come, and says once what has come.
fn tell(device: &str) {
    let pile = loop {
        std::thread::sleep(CALM / 6);
        let mut l = PILES.get();
        let Some(i) = l.iter().position(|p| p.device == device) else { return };
        if l[i].going == 0 && l[i].last.elapsed() >= CALM {
            break l.swap_remove(i);
        }
    };
    let say = |id: &str, what: &str| crate::lang::tray(app().lang(), id, &[what, &pile.from]);
    match &pile.names[..] {
        [] => {}
        [one] => plat::came(say("file", one), &pile.names),
        l => plat::came(say("files", &l.len().to_string()), l),
    }
}

/// `end` says that nobody wants it any more.
fn store(s: &mut dyn Read, size: u64, dir: &Path, name: &str, end: &dyn Fn() -> bool) -> io::Result<PathBuf> {
    fs::create_dir_all(dir)?;
    let tmp = Partial(dir.join(format!(".{}.part", crate::util::hex(&crate::util::random::<6>()))));
    let mut f = File::create(&tmp.0)?;
    let mut left = size;
    let mut b = vec![0u8; 256 << 10];
    while left > 0 {
        let want = (b.len() as u64).min(left) as usize;
        let r = s.read(&mut b[..want])?;
        if r == 0 || end() {
            return Err(io::ErrorKind::UnexpectedEof.into());
        }
        f.write_all(&b[..r])?;
        left -= r as u64;
    }
    f.flush()?;
    drop(f);
    // Two phones may send files with the same name at the same time.
    static NAME: Mutex<()> = Mutex::new(());
    let _turn = NAME.get();
    let p = free_name(dir, name);
    fs::rename(&tmp.0, &p)?;
    Ok(p)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn names() {
        for (a, b) in [
            ("IMG_0042.JPG", "IMG_0042.JPG"), ("../../Windows/evil.exe", "evil.exe"), ("a\\b\\c.txt", "c.txt"), ("a:b?.pdf", "a_b_.pdf"),
            ("", "cookie"), ("...", "cookie"), (".hidden", "hidden"), ("CON.txt", "_CON.txt"), ("com1", "_com1"), ("last dot.", "last dot"), ("Übung é.docx", "Übung é.docx"), ("com", "com"),
        ] {
            assert_eq!(safe_name(a), b, "{a}");
        }
        assert!(safe_name(&"é".repeat(400)).chars().count() == 120);
    }
    #[test]
    fn never_replaces() {
        let d = std::env::temp_dir().join(format!("cookimote-f-{}", crate::util::hex(&crate::util::random::<4>())));
        fs::create_dir_all(&d).unwrap();
        fs::write(d.join("a.txt"), "1").unwrap();
        fs::write(d.join("a (2).txt"), "2").unwrap();
        assert_eq!(free_name(&d, "a.txt"), d.join("a (3).txt"));
        assert_eq!(free_name(&d, "b"), d.join("b"));
        let _ = fs::remove_dir_all(&d);
    }
}
