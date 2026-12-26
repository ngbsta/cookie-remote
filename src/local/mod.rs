//! The way over the home network: the web server the phone talks to. Nobody from outside is let in, and no key is ever sent over it.
mod give;
mod greet;
pub mod mdns;
pub mod ws;
use crate::app::{app, NAME};
use crate::asks::{self, Answer, Ask, Keep};
use crate::nets::Verdict;
use crate::util::{pairs, same, Lock};
use crate::{pages, pcui, session};
use serde_json::json;
use std::collections::HashMap;
use std::io::{self, Read, Write};
use std::net::{IpAddr, Ipv4Addr, Shutdown, TcpListener, TcpStream};
use std::sync::Mutex;
use std::time::{Duration, Instant};

const MAX_HEAD: usize = 16 << 10;
/// Open connections in all and from one device, so that no single one can shut the others out.
const MAX_OPEN: (usize, usize) = (90, 30);
static OPEN: Mutex<Vec<IpAddr>> = Mutex::new(Vec::new());

/// Home and office networks, link-local and this PC itself. Everything else is dropped before a byte is read.
pub fn is_local(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v) => v.is_private() || v.is_loopback() || v.is_link_local(),
        IpAddr::V6(v) => v.to_ipv4_mapped().map(|v| is_local(IpAddr::V4(v))).unwrap_or(v.is_loopback() || (v.segments()[0] & 0xffc0) == 0xfe80 || (v.segments()[0] & 0xfe00) == 0xfc00),
    }
}

struct Fail {
    n: u32,
    until: Instant,
    last: Instant,
}

/// Counts wrong keys per address. Five are free, then each one doubles the wait, up to an hour.
#[derive(Default)]
pub struct Guard {
    m: Mutex<HashMap<IpAddr, Fail>>,
}

impl Guard {
    pub fn blocked(&self, ip: IpAddr) -> Option<Duration> {
        self.m.get().get(&ip).and_then(|f| f.until.checked_duration_since(Instant::now())).filter(|d| !d.is_zero())
    }
    pub fn fail(&self, ip: IpAddr) -> Option<Duration> {
        let now = Instant::now();
        let mut m = self.m.get();
        m.retain(|_, f| now.duration_since(f.last) < Duration::from_secs(7200));
        if m.len() > 2000 {
            m.clear();
        }
        let f = m.entry(ip).or_insert(Fail { n: 0, until: now, last: now });
        f.n += 1;
        f.last = now;
        if f.n < 5 {
            return None;
        }
        let wait = Duration::from_secs((30u64 << (f.n - 5).min(7)).min(3600));
        f.until = now + wait;
        Some(wait)
    }
    pub fn ok(&self, ip: IpAddr) {
        self.m.get().remove(&ip);
    }
}

pub struct Request {
    pub method: String,
    pub path: String,
    pub query: HashMap<String, String>,
    pub head: HashMap<String, String>,
    pub ip: IpAddr,
}

impl Request {
    pub fn h(&self, k: &str) -> &str {
        self.head.get(k).map(String::as_str).unwrap_or("")
    }
    pub fn q(&self, k: &str) -> &str {
        self.query.get(k).map(String::as_str).unwrap_or("")
    }
    /// What lets a page read the answer that did not come from this very address: the PC has several, and the page stays when one of them stops
    /// working. Pages from anywhere else get none of it, so no web site can find out whether there is a PC with this program.
    fn readable(&self) -> String {
        let o = self.h("origin");
        if o.is_empty() || !origin_ok(o) { String::new() } else { format!("Access-Control-Allow-Origin: {o}\r\nVary: Origin\r\n") }
    }
}

/// Opens the first free port of each group: 80 keeps the address short, 2665 spells COOK on a phone keypad.
pub fn listen() -> io::Result<Vec<u16>> {
    let groups: Vec<Vec<u16>> = match crate::util::test_switch("COOKIMOTE_PORTS") {
        Some(v) => v.split(',').map(|g| g.split('-').filter_map(|p| p.parse().ok()).collect()).collect(),
        None => vec![vec![80], (2665..2675).collect()],
    };
    let mut open = Vec::new();
    let mut last = io::Error::from(io::ErrorKind::AddrInUse);
    for g in groups {
        for p in g {
            match TcpListener::bind((Ipv4Addr::UNSPECIFIED, p)) {
                Ok(l) => {
                    crate::util::forever("accept", 128, move || accept(&l))?;
                    open.push(p);
                    break;
                }
                Err(e) => last = e,
            }
        }
    }
    if open.contains(&80) {
        refuse_https();
    }
    if open.is_empty() {
        return Err(last);
    }
    *app().ports.get() = open.clone();
    Ok(open)
}

/// Safari tries https first for an address without a port. Answering "no" at once saves it the wait that a silent firewall causes.
fn refuse_https() {
    if let Ok(l) = TcpListener::bind((Ipv4Addr::UNSPECIFIED, 443)) {
        let _ = std::thread::Builder::new().name("no-https".into()).stack_size(64 << 10).spawn(move || for s in l.incoming() {
            match s {
                Ok(s) => drop(s.shutdown(Shutdown::Both)),
                Err(_) => std::thread::sleep(Duration::from_millis(50)),
            }
        });
    }
}

struct Seat(IpAddr);
impl Seat {
    fn take(ip: IpAddr) -> Option<Seat> {
        let mut o = OPEN.get();
        let room = is_local(ip) && o.len() < MAX_OPEN.0 && o.iter().filter(|x| **x == ip).count() < MAX_OPEN.1;
        room.then(|| {
            o.push(ip);
            Seat(ip)
        })
    }
}
impl Drop for Seat {
    fn drop(&mut self) {
        let mut o = OPEN.get();
        if let Some(i) = o.iter().position(|x| *x == self.0) {
            o.swap_remove(i);
        }
    }
}

fn accept(l: &TcpListener) {
    loop {
        match l.accept() {
            Ok((s, a)) => {
                let Some(seat) = Seat::take(a.ip()) else { continue };
                if s.local_addr().is_ok_and(|l| app().nets.verdict(l.ip()) == Verdict::No) {
                    continue;
                }
                let _ = std::thread::Builder::new().name("client".into()).stack_size(512 << 10).spawn(move || {
                    let _seat = seat;
                    let _ = serve(s, a.ip());
                });
            }
            Err(_) => std::thread::sleep(Duration::from_millis(50)),
        }
    }
}

fn serve(mut s: TcpStream, ip: IpAddr) -> io::Result<()> {
    s.set_nodelay(true)?;
    s.set_write_timeout(Some(Duration::from_secs(15)))?;
    let mut buf: Vec<u8> = Vec::new();
    loop {
        s.set_read_timeout(Some(Duration::from_secs(15)))?;
        let end = loop {
            if let Some(i) = buf.windows(4).position(|w| w == b"\r\n\r\n") {
                break i;
            }
            if buf.len() > MAX_HEAD {
                return reply(&mut s, 431, "text/plain", b"", "", true);
            }
            let mut t = [0u8; 4096];
            let n = s.read(&mut t)?;
            if n == 0 {
                return Ok(());
            }
            buf.extend_from_slice(&t[..n]);
        };
        let rest = buf.split_off(end + 4);
        let Some(q) = parse(&buf, ip) else {
            return reply(&mut s, 400, "text/plain", b"", "", true);
        };
        buf = rest;
        if !host_ok(q.h("host")) {
            return reply(&mut s, 403, "text/plain", b"", "", true);
        }
        match (q.method.as_str(), q.path.as_str()) {
            ("GET", "/ws") | ("GET", "/pcws") if !q.h("sec-websocket-key").is_empty() => {
                // A web page from somewhere else may not use the browser it is open in as a bridge to us.
                if !origin_ok(q.h("origin")) {
                    return reply(&mut s, 403, "text/plain", b"", "", true);
                }
                if q.path == "/pcws" && !(ip.is_loopback() && same(q.q("t"), &app().pc_token)) {
                    return reply(&mut s, 403, "text/plain", b"", "", true);
                }
                write!(s, "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {}\r\n\r\n", ws::accept_key(q.h("sec-websocket-key")))?;
                s.set_write_timeout(None)?;
                return if q.path == "/ws" { greet::run(s, buf, ip, q.h("user-agent")) } else { pcui::run(s, buf) };
            }
            ("POST", _) => return take(s, buf, &q),
            ("GET" | "HEAD", p) if p.starts_with("/get/") => return give::give(&mut s, &q),
            ("GET", _) => route(&mut s, &q)?,
            ("HEAD", _) => {
                let mut v = Vec::new();
                route(&mut v, &q)?;
                v.truncate(v.windows(4).position(|w| w == b"\r\n\r\n").map_or(0, |i| i + 4));
                s.write_all(&v)?;
            }
            ("OPTIONS", _) if !q.readable().is_empty() => {
                let may = "Access-Control-Allow-Methods: GET, POST\r\nAccess-Control-Allow-Headers: Content-Type\r\nAccess-Control-Allow-Private-Network: true\r\nAccess-Control-Max-Age: 600\r\n";
                reply(&mut s, 204, "text/plain", b"", &(q.readable() + may), false)?;
            }
            _ => return reply(&mut s, 405, "text/plain", b"", "", true),
        }
        if q.h("connection").eq_ignore_ascii_case("close") {
            return Ok(());
        }
    }
}

/// What follows the head of a request, as far as it belongs to it.
struct Body {
    first: Vec<u8>,
    s: TcpStream,
    left: u64,
}
impl Read for Body {
    fn read(&mut self, b: &mut [u8]) -> io::Result<usize> {
        let most = (b.len() as u64).min(self.left) as usize;
        let n = if self.first.is_empty() { self.s.read(&mut b[..most])? } else {
            let n = most.min(self.first.len());
            b[..n].copy_from_slice(&self.first[..n]);
            self.first.drain(..n);
            n
        };
        self.left -= n as u64;
        Ok(n)
    }
}

/// Something a phone hands in.
fn take(mut s: TcpStream, first: Vec<u8>, q: &Request) -> io::Result<()> {
    s.set_read_timeout(Some(Duration::from_secs(30)))?;
    let size = q.h("content-length").parse::<u64>().ok();
    let mut body = Body { first, s: s.try_clone()?, left: size.unwrap_or(0) };
    let a = asks::answer(Ask { from: session::by_token(q.q("s"), q.ip), post: true, size, body: &mut body, path: &q.path, query: &q.query }).unwrap_or_else(|| Answer::no(404, ""));
    reply(&mut s, a.code, a.kind, &a.body, &q.readable(), true)?;
    if body.left > 0 {
        // It was not wanted, but the phone may still be sending it, and closing the connection right away would take the answer along: so the
        // rest is let in and thrown away, for a while.
        s.shutdown(Shutdown::Write)?;
        s.set_read_timeout(Some(Duration::from_secs(3)))?;
        let (t0, mut b) = (Instant::now(), vec![0u8; 64 << 10]);
        while t0.elapsed() < Duration::from_secs(60) && s.read(&mut b)? > 0 {}
    }
    Ok(())
}

fn parse(b: &[u8], ip: IpAddr) -> Option<Request> {
    let t = std::str::from_utf8(b).ok()?;
    let mut l = t.split("\r\n");
    let mut first = l.next()?.split(' ');
    let (method, target) = (first.next()?.to_string(), first.next()?);
    if !target.starts_with('/') {
        return None;
    }
    let (path, query) = target.split_once('?').unwrap_or((target, ""));
    Some(Request {
        method,
        path: path.to_string(),
        query: pairs(query),
        head: l.filter_map(|h| h.split_once(':')).map(|(k, v)| (k.trim().to_ascii_lowercase(), v.trim().to_string())).collect(),
        ip,
    })
}

/// Only names that can belong to this PC, so a web page elsewhere cannot reach us under its own domain.
fn host_ok(h: &str) -> bool {
    let name = h.rsplit_once(':').filter(|(_, p)| p.bytes().all(|b| b.is_ascii_digit())).map(|(n, _)| n).unwrap_or(h).trim_end_matches('.').to_ascii_lowercase();
    name.parse::<Ipv4Addr>().is_ok() || name == "localhost" || name.ends_with(".local") || (!name.is_empty() && name == crate::plat::pc_name().to_lowercase())
}

/// Where the page comes from that asks. An app says nothing about that, or will get an origin of its own that stands here. Never "null": any page
/// on the internet can call itself so. Only the tests open the screens from a file.
fn origin_ok(o: &str) -> bool {
    o.is_empty() || o.strip_prefix("http://").is_some_and(host_ok) || crate::util::test_switch("COOKIMOTE_ORIGIN").is_some_and(|x| x == o)
}

pub fn reply(s: &mut impl Write, code: u16, kind: &str, body: &[u8], extra: &str, close: bool) -> io::Result<()> {
    let word = match code {
        200 => "OK",
        204 => "No Content",
        304 => "Not Modified",
        400 => "Bad Request",
        403 => "Forbidden",
        404 => "Not Found",
        405 => "Method Not Allowed",
        409 => "Conflict",
        410 => "Gone",
        411 => "Length Required",
        413 => "Content Too Large",
        416 => "Range Not Satisfiable",
        423 => "Locked",
        431 => "Header Too Large",
        507 => "Insufficient Storage",
        _ => "Error",
    };
    let mut o = format!("HTTP/1.1 {code} {word}\r\nContent-Length: {}\r\nContent-Type: {kind}\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\n{extra}{}\r\n", body.len(), if close { "Connection: close\r\n" } else { "" }).into_bytes();
    o.extend_from_slice(body);
    s.write_all(&o)
}

const RULES: &str = "Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline' blob:; style-src 'unsafe-inline'; img-src 'self' data: blob: http:; media-src data: blob:; font-src data:; worker-src blob:; connect-src *; frame-ancestors 'none'; base-uri 'none'; form-action 'none'\r\nCache-Control: no-cache\r\nVary: Accept-Encoding\r\n";

fn page(s: &mut impl Write, q: &Request, p: &pages::Page) -> io::Result<()> {
    let head = format!("{RULES}ETag: {}\r\n", p.etag);
    // The layout test shows the page inside a frame. The Windows build has no such door.
    #[cfg(not(windows))]
    let head = if crate::util::test_switch("COOKIMOTE_FRAME").is_some() { head.replace("frame-ancestors 'none'; ", "") } else { head };
    const HTML: &str = "text/html; charset=utf-8";
    if q.h("if-none-match") == p.etag {
        reply(s, 304, HTML, b"", &head, false)
    } else if q.h("accept-encoding").contains("gzip") {
        reply(s, 200, HTML, &p.gz, &format!("{head}Content-Encoding: gzip\r\n"), false)
    } else {
        reply(s, 200, HTML, &p.html(), &head, false)
    }
}

fn route(s: &mut impl Write, q: &Request) -> io::Result<()> {
    const DAY: &str = "Cache-Control: max-age=86400\r\n";
    match q.path.as_str() {
        "/" => page(s, q, &pages::phone()),
        "/pc" if q.ip.is_loopback() && same(q.q("t"), &app().pc_token) => page(s, q, &pages::pc()),
        // Lets a phone that came in by IP find a lasting name, and check that it leads to this same PC.
        "/id" => reply(s, 200, "application/json", json!({"app": NAME, "id": app().run, "names": app().addresses().iter().filter(|a| a.contains(".local")).collect::<Vec<_>>()}).to_string().as_bytes(), &(q.readable() + "Cache-Control: no-store\r\n"), false),
        "/favicon.ico" | "/icon-48.png" => reply(s, 200, "image/png", pages::ICON_48, DAY, false),
        "/icon-512.png" => reply(s, 200, "image/png", pages::TILE_512, DAY, false),
        p if p.starts_with("/apple-touch-icon") => reply(s, 200, "image/png", pages::TILE_180, DAY, false),
        #[cfg(not(windows))]
        p if p.starts_with("/test/") => {
            let r = crate::plat::test(p, q);
            reply(s, 200, "application/json", r.as_bytes(), "", false)
        }
        p => match asks::answer(Ask { from: session::by_token(q.q("s"), q.ip), post: false, size: None, body: &mut io::empty(), path: p, query: &q.query }) {
            Some(a) => {
                let keep = match a.keep {
                    Keep::Never => "no-store",
                    Keep::Minutes => "max-age=600",
                    Keep::Forever => "max-age=31536000, immutable",
                };
                reply(s, a.code, a.kind, &a.body, &format!("{}Cache-Control: {keep}\r\n", q.readable()), false)
            }
            None => reply(s, 404, "text/plain", b"", "", false),
        },
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_local_addresses() {
        for a in ["192.168.0.12", "10.1.2.3", "172.16.4.4", "169.254.1.1", "127.0.0.1", "::1", "fe80::1", "fd00::5", "::ffff:192.168.1.2"] {
            assert!(is_local(a.parse().unwrap()), "{a}");
        }
        for a in ["8.8.8.8", "172.32.0.1", "100.64.0.1", "2001:db8::1", "::ffff:1.1.1.1"] {
            assert!(!is_local(a.parse().unwrap()), "{a}");
        }
    }
    #[test]
    fn host_names() {
        for h in ["192.168.0.5", "192.168.0.5:2665", "cookimote.local", "Cookimote.local.:80", &crate::plat::pc_name(), "localhost:2665"] {
            assert!(host_ok(h), "{h}");
        }
        for h in ["", "evil", "evil.com", "evil.com:80", "cookimote.local.evil.com"] {
            assert!(!host_ok(h), "{h}");
        }
        assert!(origin_ok("") && origin_ok("http://cookimote.local") && origin_ok("http://192.168.0.5:2665"));
        assert!(!origin_ok("https://evil.com") && !origin_ok("http://evil.com") && !origin_ok("null"));
    }
    #[test]
    fn guard_backs_off() {
        let g = Guard::default();
        let ip: IpAddr = "192.168.0.9".parse().unwrap();
        for _ in 0..4 {
            assert!(g.fail(ip).is_none() && g.blocked(ip).is_none());
        }
        assert_eq!(g.fail(ip).unwrap().as_secs(), 30);
        assert_eq!(g.fail(ip).unwrap().as_secs(), 60);
        assert!(g.blocked(ip).is_some() && g.blocked("192.168.0.10".parse().unwrap()).is_none());
        for _ in 0..40 {
            g.fail(ip);
        }
        assert_eq!(g.fail(ip).unwrap().as_secs(), 3600);
        g.ok(ip);
        assert!(g.blocked(ip).is_none());
    }
    #[test]
    fn request_line() {
        let r = parse(b"GET /up?n=a%20b&s=1 HTTP/1.1\r\nHost: x\r\nX-A:  y \r\n\r\n", "127.0.0.1".parse().unwrap()).unwrap();
        assert_eq!((r.path.as_str(), r.q("n"), r.h("x-a")), ("/up", "a b", "y"));
        assert!(parse(b"GET http://x/ HTTP/1.1\r\n\r\n", "127.0.0.1".parse().unwrap()).is_none());
    }
}
