//! A file for the day on which something does not work: what happened when, and why, so that it can go along with a report.
//!
//! Somebody may put it where everybody reads it. So it holds nothing that belongs to a person: nothing that was typed or copied, no keys and no codes, no names of
//! files, films, songs, windows, of the PC or its phones, no address that was opened and none on the internet. Whoever writes a line says it in words of his own;
//! what comes from elsewhere (an error of Windows, a fault on the phone) goes through `harmless` first. A phone appears with the first letters of its place on the list.
//! It is never sent anywhere.
use crate::app::{build, App};
use crate::plat;
use crate::util::Lock;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};

const NAME: &str = "cookimote.log";
/// The part before that. Together they never take more than twice this.
const OLD: &str = "cookimote.old.log";
const MOST: u64 = 300 << 10;
/// The same line again within this time is only counted.
const SAME: Duration = Duration::from_secs(60);

struct Log {
    dir: PathBuf,
    last: String,
    again: u32,
    at: Instant,
}
static LOG: Mutex<Option<Log>> = Mutex::new(None);
/// For the last words of a program that is dying: nothing may be waited for then.
static WHERE: OnceLock<PathBuf> = OnceLock::new();

pub fn file(dir: &Path) -> PathBuf {
    dir.join(NAME)
}
/// From here on lines are kept. The first ones say what this PC is like.
pub fn start(a: &App) {
    let _ = WHERE.set(a.dir.clone());
    *LOG.get() = Some(Log { dir: a.dir.clone(), last: String::new(), again: 0, at: Instant::now() });
    let c = a.cfg.get();
    let far = c.devices.iter().filter(|d| !d.far.is_empty()).count();
    let text = format!("{} on {}, {} processors; {} devices, {far} of them from afar; remote access {}", build(), plat::system(), std::thread::available_parallelism().map_or(0, |n| n.get()), c.devices.len(), if c.remote.on { "on" } else { "off" });
    drop(c);
    line("start", &text);
}
pub fn line(about: &str, what: &str) {
    let mut l = LOG.get();
    let Some(l) = l.as_mut() else { return };
    let text = format!("{about:<8} {what}");
    if text == l.last && l.at.elapsed() < SAME {
        l.again += 1;
        return;
    }
    if l.again > 0 {
        let n = std::mem::take(&mut l.again);
        l.write(&format!("         … {n} more of these"));
    }
    l.write(&text);
    (l.last, l.at) = (text, Instant::now());
}
/// The program ends here, and not because anybody wanted it to.
#[cfg_attr(not(windows), allow(dead_code))]
pub fn crash(what: &str) {
    if let Some(d) = WHERE.get() {
        put(d, &format!("{:<8} {what}", "crash"));
    }
}
impl Log {
    fn write(&self, text: &str) {
        if file(&self.dir).metadata().is_ok_and(|m| m.len() > MOST) {
            let _ = std::fs::rename(file(&self.dir), self.dir.join(OLD));
        }
        put(&self.dir, text);
    }
}
fn put(dir: &Path, text: &str) {
    if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(file(dir)) {
        let _ = f.write_all(format!("{}  {text}\r\n", plat::clock()).as_bytes());
    }
}

/// A word from elsewhere counts only if it is one of these.
pub fn one_of<'a>(s: &str, l: &[&'a str]) -> &'a str {
    l.iter().find(|x| **x == s).copied().unwrap_or("something else")
}
/// Which phone, without its name.
pub fn who(device: &str) -> String {
    if device.is_empty() { "an old page".into() } else { format!("device {}", crate::util::clip(device, 4)) }
}
/// What of the things that happen may be said beside their name: which of their arguments.
pub fn event(id: &str, args: &[&str]) {
    let safe: &[usize] = match id {
        "started" | "fault" | "timer-on" | "late" | "save-failed" | "screen-gdi" | "screen-failed" | "touch-failed" | "no-webview" | "far-failed" => &[0],
        "file-failed" => &[1],
        // Kinds of addresses, not the addresses.
        "far-none" | "far-strict" => &[1, 2],
        _ => &[],
    };
    let more: Vec<String> = safe.iter().filter_map(|i| args.get(*i)).map(|a| harmless(a)).collect();
    line("event", &if more.is_empty() { id.to_string() } else { format!("{id}: {}", more.join(", ")) });
}

/// A text from elsewhere, without anything in it that could be somebody's: what stands in quotation marks, addresses of every kind, paths.
pub fn harmless(s: &str) -> String {
    let mut o = String::new();
    let mut end: Option<char> = None;
    for c in s.chars().map(|c| if c.is_control() { ' ' } else { c }) {
        match end {
            Some(e) if c == e => end = None,
            Some(_) => {}
            None => {
                end = match c {
                    '"' | '`' => Some(c),
                    '\'' if !o.ends_with(char::is_alphanumeric) => Some(c),
                    '“' | '„' | '”' => Some('”'),
                    '‘' => Some('’'),
                    '«' => Some('»'),
                    _ => None,
                };
                o.push(if end.is_some() { '…' } else { c });
            }
        }
    }
    let words = o.split(' ').map(|w| {
        let digits = |sep: char, n: usize| w.split(sep).filter(|p| p.chars().any(|c| c.is_ascii_digit())).count() > n;
        let path = w.contains('\\') || w.matches('/').count() > 1 || (w.starts_with('/') && w.len() > 1);
        if w.contains("://") || w.contains('@') || digits('.', 3) || (digits(':', 2) && w.matches(':').count() > 2) || (path && !w.contains(".rs:") && !w.contains(".js")) { "…" } else { w }
    });
    crate::util::clip(&words.collect::<Vec<_>>().join(" "), 220).to_string()
}

/// An error of the system. Windows has no words for some, but every one has a number.
pub fn fault(e: &std::io::Error) -> String {
    match e.raw_os_error() {
        Some(n) if e.to_string().contains("FormatMessage") => format!("Windows error {}", if n as u32 >> 16 == 0x8007 { n & 0xffff } else { n }),
        _ => harmless(&e.to_string()),
    }
}

/// What a browser says about itself, in short: "iPhone, iOS 26.1, Safari 26.1".
pub fn browser(ua: &str) -> String {
    let after = |k: &str| ua.split_once(k).map(|x| x.1.split(|c: char| !(c.is_ascii_digit() || c == '.' || c == '_')).next().unwrap_or("").replace('_', ".")).filter(|v| !v.is_empty());
    let short = |v: String| v.split('.').take(2).collect::<Vec<_>>().join(".");
    let has = |k: &str| ua.contains(k);
    let what = if has("iPhone") { "iPhone" } else if has("iPad") { "iPad" } else if has("Android") { if has("Mobile") { "Android phone" } else { "Android tablet" } } else if has("Macintosh") { "iPad or Mac" } else { "something else" };
    let system = after("CPU OS ").or(after("iPhone OS ")).map(|v| format!("iOS {}", short(v))).or(after("Android ").map(|v| format!("Android {}", short(v))));
    let browser = [("SamsungBrowser/", "Samsung Internet"), ("EdgA/", "Edge"), ("EdgiOS/", "Edge"), ("OPR/", "Opera"), ("CriOS/", "Chrome"), ("FxiOS/", "Firefox"), ("Firefox/", "Firefox"), ("Chrome/", "Chrome"), ("Version/", "Safari")].into_iter().find_map(|(k, n)| Some(format!("{n} {}", short(after(k)?))));
    [Some(what.to_string()), system, browser].into_iter().flatten().collect::<Vec<_>>().join(", ")
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn nothing_of_anybody() {
        for (s, w) in [
            ("The system cannot find the file specified. (os error 2)", "The system cannot find the file specified. (os error 2)"),
            ("cannot open \"C:\\Users\\Me\\my diary.txt\" now", "cannot open … now"),
            ("C:\\Users\\Me\\diary.txt is gone", "… is gone"),
            ("no answer from 203.0.113.7:443 or 2001:db8:0:1::7 or https://some.where/a?b=c", "no answer from … or … or …"),
            ("Unexpected token 'x', “secret word” is not JSON", "Unexpected token …, … is not JSON"),
            ("TypeError can't read it at phone.js 12:44", "TypeError can't read it at phone.js 12:44"),
            ("src/session.rs:12 and me@some.where", "src/session.rs:12 and …"),
        ] {
            assert_eq!(harmless(s), w);
        }
        assert!(harmless(&"long ".repeat(200)).len() <= 220);
    }
    #[test]
    fn browsers() {
        for (u, w) in [
            ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Mobile/15E148 Safari/604.1", "iPhone, iOS 18.7, Safari 26.1"),
            ("Mozilla/5.0 (iPhone; CPU iPhone OS 26_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/143.0.7499.38 Mobile/15E148 Safari/604.1", "iPhone, iOS 26.1, Chrome 143.0"),
            ("Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/29.0 Chrome/136.0.0.0 Mobile Safari/537.36", "Android phone, Android 14, Samsung Internet 29.0"),
            ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Safari/605.1.15", "iPad or Mac, Safari 26.1"),
            ("", "something else"),
        ] {
            assert_eq!(browser(u), w);
        }
    }
}
