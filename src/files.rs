//! Photos and files from the phone. They land in Downloads\Cookimote, under a name that never replaces another file.
use crate::local::{reply, Request};
use crate::{plat, session};
use crate::app::app;
use crate::util::Lock;
use serde_json::json;
use std::fs::{self, File};
use std::io::{self, Read, Write};
use std::net::{Shutdown, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::Mutex;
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

/// The answer to a file that is not wanted. The phone may still be sending it, and closing the connection right away would
/// take the answer along: so the rest is let in and thrown away, for a while.
pub fn refuse(mut s: TcpStream, code: u16, why: &str) -> io::Result<()> {
    reply(&mut s, code, "application/json", json!({"why": why}).to_string().as_bytes(), "", true)?;
    s.shutdown(Shutdown::Write)?;
    s.set_read_timeout(Some(Duration::from_secs(3)))?;
    let (t0, mut b) = (Instant::now(), vec![0u8; 64 << 10]);
    while t0.elapsed() < Duration::from_secs(60) && s.read(&mut b)? > 0 {}
    Ok(())
}

pub fn receive(mut s: TcpStream, first: Vec<u8>, q: &Request) -> io::Result<()> {
    let Some(from) = session::by_token(q.q("s")) else {
        return refuse(s, 403, "");
    };
    let Ok(size) = q.h("content-length").parse::<u64>() else {
        return refuse(s, 411, "");
    };
    let dir = plat::inbox();
    if plat::free_space(&dir).is_some_and(|f| f < size.saturating_add(200 << 20)) {
        app().event("file-full", &[]);
        return refuse(s, 507, "");
    }
    let name = safe_name(q.q("n"));
    match store(&mut s, first, size, &dir, &name) {
        Ok(p) => {
            let shown = p.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or(name);
            app().event("file", &[&shown, &from.name()]);
            plat::notify("file", &[&shown, &from.name()]);
            reply(&mut s, 200, "application/json", json!({"name": shown}).to_string().as_bytes(), "", true)
        }
        Err(e) => {
            // The phone went away or gave up: nothing half-finished is left behind.
            if !matches!(e.kind(), io::ErrorKind::UnexpectedEof | io::ErrorKind::ConnectionReset | io::ErrorKind::ConnectionAborted) {
                app().event("file-failed", &[&name, &e.to_string()]);
            }
            refuse(s, if e.kind() == io::ErrorKind::StorageFull { 507 } else { 500 }, &e.to_string())
        }
    }
}

fn store(s: &mut TcpStream, first: Vec<u8>, size: u64, dir: &Path, name: &str) -> io::Result<PathBuf> {
    fs::create_dir_all(dir)?;
    let tmp = Partial(dir.join(format!(".{}.part", crate::util::hex(&crate::util::random::<6>()))));
    let mut f = File::create(&tmp.0)?;
    let n = (first.len() as u64).min(size);
    f.write_all(&first[..n as usize])?;
    let mut left = size - n;
    s.set_read_timeout(Some(Duration::from_secs(30)))?;
    let mut b = vec![0u8; 256 << 10];
    while left > 0 {
        let want = (b.len() as u64).min(left) as usize;
        let r = s.read(&mut b[..want])?;
        if r == 0 {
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
