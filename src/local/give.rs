//! A file for a phone at home, from the disk of this PC straight into the browser over there, which keeps it by itself. It may be of any size. Whoever loses the
//! connection goes on where it broke off. The address opens this one sending and nothing else, see send.rs.
use super::{reply, Request};
use crate::app::app;
use crate::send::{self, Sending};
use crate::util::percent_encode;
use crate::zip::Part;
use std::cell::Cell;
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::net::{Shutdown, TcpStream};
use std::sync::Arc;
use std::time::{Duration, Instant};

/// A phone that asks its owner something first, or lies there with its screen off, takes nothing meanwhile.
const PATIENCE: Duration = Duration::from_secs(900);
const PIECE: usize = 32 << 10;
/// What has left and is not over there yet stands in a queue somewhere on the way, in this PC or in the router, and the touchpad and the live screen stand behind it. So there
/// is never more of it than the line carries in this time. Left to itself Windows fills every buffer it finds, which can be half a second.
const QUEUE: f64 = 0.02;

/// What stands under /get/KEY/WHAT/NAME: one of the files by its number, or "all" of them as one. The name is only there for the browser.
pub fn give(s: &mut TcpStream, q: &Request) -> io::Result<()> {
    let mut p = q.path.split('/').skip(2);
    let (key, what) = (p.next().unwrap_or(""), p.next().unwrap_or(""));
    let Some(x) = send::by_key(key, q.ip) else { return sorry(s, 404, "left") };
    if !x.alive() {
        return sorry(s, 410, if let send::State::Bad(why) = x.state() { why } else { "left" });
    }
    if x.state() == send::State::Coming {
        return sorry(s, 409, "come");
    }
    let one = what.parse::<usize>().ok().filter(|i| *i < x.files.len());
    let (parts, name) = match one {
        Some(i) => (vec![Part::File(i, x.files[i].size)], x.files[i].name.clone()),
        None if what == "all" => match x.as_one() {
            Ok(l) => (l, "Cookimote.zip".into()),
            Err(why) => return sorry(s, code(why), why),
        },
        None => return sorry(s, 404, "left"),
    };
    // Every file is looked at before anything leaves. What is wrong with one of them is better said now than in the middle.
    if let Some(why) = parts.iter().find_map(|p| if let Part::File(i, _) = p { x.open(*i).err() } else { None }) {
        return sorry(s, code(why), why);
    }
    let all: u64 = parts.iter().map(Part::len).sum();
    if !q.q("page").is_empty() {
        return between(s, &x, key, what, &name, all);
    }
    let tag = format!("\"{}-{what}\"", x.id);
    let fresh = q.h("if-range").is_empty() || q.h("if-range") == tag;
    let (from, to, part) = match range(q.h("range"), all).filter(|_| fresh) {
        Some(Some((a, b))) => (a, b, true),
        Some(None) => return reply(s, 416, "text/plain", b"", &format!("Content-Range: bytes */{all}\r\n"), true),
        None => (0, all, false),
    };
    let kind = if one.is_some() { send::kind(&name) } else { "application/zip" };
    // Only a photo is ever shown. Everything else is handed over to be kept, so that nothing in it can act in the name of this page.
    let show = !q.q("see").is_empty() && kind.starts_with("image/");
    // Safari puts a PDF in the place of the page even if it is told to keep it. What it does not know it asks about, and the page stays.
    let kind = if show || q.q("keep").is_empty() { kind } else { "application/octet-stream" };
    let plain: String = name.chars().map(|c| if c.is_ascii_graphic() && !"\"\\%".contains(c) || c == ' ' { c } else { '_' }).collect();
    let mut head = format!("HTTP/1.1 {}\r\nContent-Length: {}\r\nContent-Type: {kind}\r\nAccept-Ranges: bytes\r\nETag: {tag}\r\n", if part { "206 Partial Content" } else { "200 OK" }, to - from);
    if part {
        head += &format!("Content-Range: bytes {from}-{}/{all}\r\n", to - 1);
    }
    head += &format!("Content-Disposition: {}; filename=\"{plain}\"; filename*=UTF-8''{}\r\n", if show { "inline" } else { "attachment" }, percent_encode(&name));
    head += "X-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nCache-Control: private, no-store\r\nContent-Security-Policy: default-src 'none'; sandbox\r\nConnection: close\r\n\r\n";
    s.set_write_timeout(Some(PATIENCE))?;
    s.write_all(head.as_bytes())?;
    if q.method == "HEAD" {
        return Ok(());
    }
    // A photo that is shown on the page has not been taken yet.
    if show {
        return pour(s, &x, &parts, from, to, |_, _| {});
    }
    x.begins(one, from);
    let at = Cell::new(from);
    let r = pour(s, &x, &parts, from, to, |a, b| {
        x.got(one, a, b);
        at.set(b);
    })
    .and_then(|_| {
        // What was written may still be on its way. It has arrived once the other end, which knows how much there is, closes the connection.
        s.shutdown(Shutdown::Write)?;
        s.set_read_timeout(Some(PATIENCE))?;
        while s.read(&mut [0u8; 512])? > 0 {}
        Ok(())
    });
    x.ends(one, from, at.get(), r.is_ok());
    r
}

/// Some browsers would put the file in the place of the page, and then there is no way back. For those this small page comes first, in a window of its own.
fn between(s: &mut TcpStream, x: &Sending, key: &str, what: &str, name: &str, all: u64) -> io::Result<()> {
    let (lang, word) = (app().lang(), crate::util::hex(&crate::util::random::<12>()));
    let n = x.files.len();
    let title = if what == "all" { crate::lang::say("phone", lang, "filesN", &[&n.to_string()]) } else { name.into() };
    let page = crate::pages::between(lang, &word, &title, all, &format!("/get/{key}/{what}/{}", percent_encode(name)));
    let rules = format!("Cache-Control: private, no-store\r\nReferrer-Policy: no-referrer\r\nContent-Security-Policy: default-src 'none'; img-src 'self'; style-src 'nonce-{word}'; script-src 'nonce-{word}'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'\r\n");
    reply(s, 200, "text/html; charset=utf-8", page.as_bytes(), &rules, true)
}

/// Keeps the queue short, see QUEUE: how much may be on its way follows what the line has carried last.
struct Pace {
    since: Instant,
    sent: usize,
    room: usize,
}
impl Pace {
    fn new(s: &TcpStream) -> Self {
        let _ = socket2::SockRef::from(s).set_send_buffer_size(128 << 10);
        Self { since: Instant::now(), sent: 0, room: 128 << 10 }
    }
    fn wrote(&mut self, s: &TcpStream, n: usize) {
        self.sent += n;
        let t = self.since.elapsed().as_secs_f64();
        if t < 0.2 {
            return;
        }
        let room = ((self.sent as f64 / t * QUEUE) as usize).clamp(64 << 10, 2 << 20);
        if room.abs_diff(self.room) > self.room / 8 && socket2::SockRef::from(s).set_send_buffer_size(room).is_ok() {
            self.room = room;
        }
        (self.since, self.sent) = (Instant::now(), 0);
    }
}

/// Writes what lies between two places of the whole, and says how far it is.
fn pour(s: &mut TcpStream, x: &Arc<Sending>, parts: &[Part], from: u64, to: u64, how: impl Fn(u64, u64)) -> io::Result<()> {
    let (mut at, mut b, mut pace) = (0u64, vec![0u8; PIECE], Pace::new(s));
    for p in parts {
        let (start, end) = (at, at + p.len());
        at = end;
        if end <= from || start >= to {
            continue;
        }
        let (mut i, z) = (from.max(start) - start, to.min(end) - start);
        match p {
            Part::Bytes(b) => s.write_all(&b[i as usize..z as usize])?,
            Part::File(n, _) => {
                let broken = |_| io::Error::from(io::ErrorKind::InvalidData);
                let mut f = x.open(*n).map_err(broken)?;
                f.seek(SeekFrom::Start(i))?;
                while i < z {
                    let want = (z - i).min(PIECE as u64) as usize;
                    f.read_exact(&mut b[..want])?;
                    // Taken back on the PC, or changed by another program in the meantime: better none than a broken one.
                    if !x.alive() || !x.same(*n, &f) {
                        return Err(io::ErrorKind::InvalidData.into());
                    }
                    s.write_all(&b[..want])?;
                    pace.wrote(s, want);
                    how(start + i, start + i + want as u64);
                    i += want as u64;
                }
            }
        }
        how(start.max(from), to.min(end));
    }
    Ok(())
}

/// What a browser asks for that goes on somewhere. None: everything. Some(None): there is no such part.
#[allow(clippy::option_option)]
fn range(h: &str, all: u64) -> Option<Option<(u64, u64)>> {
    let (a, b) = h.strip_prefix("bytes=")?.split_once('-').filter(|(_, b)| !b.contains(','))?;
    let num = |s: &str| s.trim().parse::<u64>().ok();
    let (from, to) = match (num(a), num(b)) {
        (Some(a), Some(b)) if b >= a => (a, b.saturating_add(1).min(all)),
        (Some(a), None) if b.trim().is_empty() => (a, all),
        (None, Some(n)) if a.trim().is_empty() => (all.saturating_sub(n), all),
        _ => return None,
    };
    Some((from < to).then_some((from, to)))
}

fn code(why: &str) -> u16 {
    match why {
        "locked" => 423,
        "come" => 409,
        _ => 410,
    }
}
/// It may stand alone in a window of its own, so it says what is the matter in words.
fn sorry(s: &mut TcpStream, code: u16, why: &str) -> io::Result<()> {
    let text = crate::lang::say("phone", app().lang(), &format!("file-{why}"), &[]);
    let page = format!("<!doctype html><html><head><meta charset=\"utf-8\"><title>Cookimote</title><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"></head><body style=\"margin:0;padding:30% 30px;background:#0b1230;color:#e9eef9;text-align:center;font:600 19px/1.45 system-ui,sans-serif\">{text}</body></html>");
    reply(s, code, "text/html; charset=utf-8", page.as_bytes(), "Cache-Control: no-store\r\nContent-Security-Policy: default-src 'none'; style-src 'unsafe-inline'\r\n", true)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ranges() {
        for (h, w) in [
            ("", None), ("bytes=0-", Some(Some((0, 100)))), ("bytes=10-19", Some(Some((10, 20)))), ("bytes=90-500", Some(Some((90, 100)))), ("bytes=-5", Some(Some((95, 100)))), ("bytes=100-", Some(None)), ("bytes=-0", Some(None)),
            ("bytes=5-1", None), ("bytes=0-1,5-6", None), ("lines=0-1", None), ("bytes=a-b", None),
        ] {
            assert_eq!(range(h, 100), w, "{h}");
        }
        // Nothing of an empty file can be asked for in part.
        assert_eq!(range("bytes=0-", 0), Some(None));
    }
}
