//! Answers "where is cookimote.local?" on the home network (multicast DNS), so the phone has an address that does not change with the IP.
//! It also goes by the name it had before 3.0, as icons on home screens still lead there.
use crate::app::app;
use crate::nets::Verdict;
use crate::plat;
use crate::util::Lock;
use socket2::{Domain, Protocol, Socket, Type};
use std::io;
use std::net::{Ipv4Addr, SocketAddr, SocketAddrV4, UdpSocket};
use std::time::{Duration, Instant};

const GROUP: Ipv4Addr = Ipv4Addr::new(224, 0, 0, 251);
const PORT: u16 = 5353;
const A: u16 = 1;
const AAAA: u16 = 28;
const NSEC: u16 = 47;
const ANY: u16 = 255;

struct Question {
    name: String,
    kind: u16,
    unicast: bool,
}

fn u16_at(b: &[u8], i: usize) -> Option<u16> {
    Some(u16::from_be_bytes([*b.get(i)?, *b.get(i + 1)?]))
}

/// Reads a name, following compression pointers. Returns it with the index after it.
fn name(b: &[u8], mut i: usize) -> Option<(String, usize)> {
    let (mut o, mut end, mut hops) = (String::new(), None, 0);
    loop {
        let n = *b.get(i)? as usize;
        if n & 0xc0 == 0xc0 {
            end.get_or_insert(i + 2);
            i = (n & 0x3f) << 8 | *b.get(i + 1)? as usize;
            hops += 1;
            if hops > 16 {
                return None;
            }
            continue;
        }
        if n == 0 {
            return Some((o, end.unwrap_or(i + 1)));
        }
        if n > 63 || o.len() > 255 {
            return None;
        }
        if !o.is_empty() {
            o.push('.');
        }
        o.push_str(&String::from_utf8_lossy(b.get(i + 1..i + 1 + n)?).to_lowercase());
        i += n + 1;
    }
}

fn questions(b: &[u8]) -> Option<Vec<Question>> {
    if u16_at(b, 2)? & 0x8000 != 0 {
        return None;
    }
    let mut i = 12;
    let mut v = Vec::new();
    for _ in 0..u16_at(b, 4)?.min(40) {
        let (n, e) = name(b, i)?;
        v.push(Question { name: n, kind: u16_at(b, e)?, unicast: u16_at(b, e + 2)? & 0x8000 != 0 });
        i = e + 4;
    }
    Some(v)
}

/// Addresses that a response gives for a name.
fn answers(b: &[u8], want: &str) -> Option<Vec<Ipv4Addr>> {
    if u16_at(b, 2)? & 0x8000 == 0 {
        return None;
    }
    let mut i = 12;
    for _ in 0..u16_at(b, 4)? {
        i = name(b, i)?.1 + 4;
    }
    let mut v = Vec::new();
    for _ in 0..(u16_at(b, 6)? as u32 + u16_at(b, 8)? as u32 + u16_at(b, 10)? as u32).min(100) {
        let (n, e) = name(b, i)?;
        let (kind, len) = (u16_at(b, e)?, u16_at(b, e + 8)? as usize);
        let d = b.get(e + 10..e + 10 + len)?;
        if n == want && kind == A && len == 4 {
            v.push(Ipv4Addr::new(d[0], d[1], d[2], d[3]));
        }
        i = e + 10 + len;
    }
    Some(v)
}

fn put_name(o: &mut Vec<u8>, n: &str) {
    for l in n.split('.') {
        o.push(l.len() as u8);
        o.extend(l.as_bytes());
    }
    o.push(0);
}

fn query(n: &str) -> Vec<u8> {
    let mut o = vec![0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0];
    put_name(&mut o, n);
    o.extend([0, ANY as u8, 0x80, 1]);
    o
}

/// The address, plus a note that there is no IPv6 one, so the phone does not wait for it.
fn response(id: u16, n: &str, ip: Ipv4Addr, kind: u16, ttl: u32, legacy: bool) -> Vec<u8> {
    let mut o = Vec::with_capacity(96);
    let a = kind != AAAA;
    o.extend(id.to_be_bytes());
    o.extend([0x84, 0, 0, legacy as u8, 0, 1, 0, 0, 0, a as u8]);
    if legacy {
        put_name(&mut o, n);
        o.extend(kind.to_be_bytes());
        o.extend([0, 1]);
    }
    let at = |o: &mut Vec<u8>, first: bool| if first && !legacy { put_name(o, n) } else { o.extend([0xc0, 12]) };
    let class = if legacy { [0u8, 1] } else { [0x80, 1] };
    let mut first = true;
    if a {
        at(&mut o, first);
        first = false;
        o.extend(A.to_be_bytes());
        o.extend(class);
        o.extend(ttl.to_be_bytes());
        o.extend([0, 4]);
        o.extend(ip.octets());
    }
    at(&mut o, first);
    o.extend(NSEC.to_be_bytes());
    o.extend(class);
    o.extend(ttl.to_be_bytes());
    o.extend([0, 5, 0xc0, 12, 0, 1, 0x40]);
    o
}

fn socket() -> io::Result<UdpSocket> {
    let s = Socket::new(Domain::IPV4, Type::DGRAM, Some(Protocol::UDP))?;
    s.set_reuse_address(true)?;
    s.bind(&SocketAddr::from((Ipv4Addr::UNSPECIFIED, PORT)).into())?;
    s.set_multicast_ttl_v4(255)?;
    s.set_multicast_loop_v4(true)?;
    Ok(s.into())
}

struct Host {
    s: UdpSocket,
    ips: Vec<Ipv4Addr>,
    names: Vec<String>,
}

impl Host {
    fn join(&mut self) {
        // Where phones are kept out nobody has to hear of us either.
        let now: Vec<Ipv4Addr> = plat::addresses().into_iter().filter(|a| app().nets.verdict((*a).into()) != Verdict::No).collect();
        // Always again: sleep and Wi-Fi changes can end it without a sign, and joining twice does no harm.
        for ip in &now {
            let _ = self.s.join_multicast_v4(&GROUP, ip);
        }
        self.ips = now;
    }
    fn multicast(&self, via: Ipv4Addr, b: &[u8]) {
        let _ = socket2::SockRef::from(&self.s).set_multicast_if_v4(&via);
        let _ = self.s.send_to(b, (GROUP, PORT));
    }
    fn announce(&self, ttl: u32) {
        for (ip, n) in self.ips.iter().flat_map(|ip| self.names.iter().map(move |n| (ip, n))) {
            self.multicast(*ip, &response(0, n, *ip, A, ttl, false));
        }
    }
    /// Our own address on the network the question came from.
    fn near(&self, from: Ipv4Addr) -> Option<Ipv4Addr> {
        let bits = |a: &Ipv4Addr| (u32::from(*a) ^ u32::from(from)).leading_zeros();
        self.ips.iter().copied().max_by_key(bits)
    }
    /// True when some other device already answers to this name.
    fn taken(&self, n: &str) -> bool {
        let q = query(n);
        for ip in &self.ips {
            self.multicast(*ip, &q);
        }
        let end = Instant::now() + Duration::from_millis(500);
        let mut b = [0u8; 4096];
        while let Some(left) = end.checked_duration_since(Instant::now()).filter(|d| !d.is_zero()) {
            let _ = self.s.set_read_timeout(Some(left));
            if let Ok((l, _)) = self.s.recv_from(&mut b) {
                if answers(&b[..l], n).unwrap_or_default().iter().any(|a| !self.ips.contains(a)) {
                    return true;
                }
            }
        }
        false
    }
    /// Takes the first name of its kind that no other PC at home has: "cookimote", "cookimote2" and so on.
    fn call(&mut self, base: &str) -> String {
        let mut n = format!("{base}.local");
        for i in 2..6 {
            if !self.taken(&n) {
                break;
            }
            n = format!("{base}{i}.local");
        }
        self.names.push(n.clone());
        n
    }
    fn reply(&self, b: &[u8], from: SocketAddrV4) {
        let Some(q) = questions(b) else { return };
        for q in q.iter().filter(|q| self.names.contains(&q.name) && matches!(q.kind, A | AAAA | ANY)) {
            let Some(ip) = self.near(*from.ip()) else { return };
            let legacy = from.port() != PORT;
            if legacy {
                let _ = self.s.send_to(&response(u16_at(b, 0).unwrap_or(0), &q.name, ip, q.kind, 10, true), from);
            } else {
                let r = response(0, &q.name, ip, q.kind, 120, false);
                if q.unicast {
                    let _ = self.s.send_to(&r, from);
                }
                self.multicast(ip, &r);
            }
        }
    }
}

pub fn run() {
    let Ok(s) = socket() else {
        app().event("no-name", &[]);
        return;
    };
    let mut h = Host { s, ips: Vec::new(), names: Vec::new() };
    h.join();
    let n = h.call("cookimote");
    *app().host.get() = Some(n);
    app().windows_changed();
    h.announce(120);
    h.call(crate::before::HOST);
    h.announce(120);
    let mut again = Some(Instant::now() + Duration::from_secs(1));
    let t0 = Instant::now();
    let mut look = t0 + Duration::from_secs(3);
    let mut b = [0u8; 9000];
    loop {
        let now = Instant::now();
        if again.is_some_and(|t| now >= t) {
            h.announce(120);
            again = None;
        }
        if now >= look {
            // Right after logging in, the network may still be on its way.
            look = now + Duration::from_secs(if now < t0 + Duration::from_secs(60) { 3 } else { 20 });
            let old = h.ips.clone();
            h.join();
            if h.ips != old {
                h.announce(120);
                app().windows_changed();
            }
        }
        let wait = again.unwrap_or(look).min(look).saturating_duration_since(Instant::now()).max(Duration::from_millis(1));
        let _ = h.s.set_read_timeout(Some(wait));
        match h.s.recv_from(&mut b) {
            Ok((n, SocketAddr::V4(from))) if super::is_local((*from.ip()).into()) => h.reply(&b[..n], from),
            Err(e) if !matches!(e.kind(), io::ErrorKind::WouldBlock | io::ErrorKind::TimedOut) => std::thread::sleep(Duration::from_millis(20)),
            _ => {}
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ask_and_answer() {
        let q = questions(&query("cookimote.local")).unwrap();
        assert_eq!((q.len(), q[0].name.as_str(), q[0].kind, q[0].unicast), (1, "cookimote.local", ANY, true));
        let ip = Ipv4Addr::new(192, 168, 0, 7);
        for legacy in [false, true] {
            assert_eq!(answers(&response(5, "cookimote.local", ip, A, 120, legacy), "cookimote.local").unwrap(), [ip]);
            assert!(answers(&response(5, "cookimote.local", ip, AAAA, 120, legacy), "cookimote.local").unwrap().is_empty());
        }
        assert!(questions(&response(0, "cookimote.local", ip, A, 120, false)).is_none());
    }
    #[test]
    fn broken_packets_are_ignored() {
        assert!(questions(&[]).is_none());
        let mut loops = query("cookimote.local");
        loops[12] = 0xc0;
        loops[13] = 12;
        assert!(questions(&loops).is_none());
        assert!(questions(&query("cookimote.local")[..20]).is_none());
    }
}
