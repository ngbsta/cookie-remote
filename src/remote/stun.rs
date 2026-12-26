//! Asks a public server from which address our packets come once they have left the house (STUN, RFC 8489), and a phone whether it is where its packets say it is.
use std::net::{IpAddr, Ipv4Addr, Ipv6Addr, SocketAddr, ToSocketAddrs};

const MAGIC: u32 = 0x2112_A442;

pub type Id = [u8; 12];

pub fn question(id: &Id) -> [u8; 20] {
    let mut b = [0; 20];
    b[1] = 1;
    b[4..8].copy_from_slice(&MAGIC.to_be_bytes());
    b[8..].copy_from_slice(id);
    b
}

/// The address in the answer to one of our questions, and to which.
pub fn answer(b: &[u8]) -> Option<(Id, SocketAddr)> {
    let id: Id = b.get(8..20)?.try_into().ok()?;
    if b[..2] != [1, 1] || b[4..8] != MAGIC.to_be_bytes() {
        return None;
    }
    let mut rest = &b[20..];
    while rest.len() >= 4 {
        let (kind, len) = (u16::from_be_bytes([rest[0], rest[1]]), u16::from_be_bytes([rest[2], rest[3]]) as usize);
        let v = rest.get(4..4 + len)?;
        if kind == 0x20 && len >= 8 {
            let mask = [&MAGIC.to_be_bytes()[..], &id].concat();
            let port = u16::from_be_bytes([v[2] ^ mask[0], v[3] ^ mask[1]]);
            let ip: Vec<u8> = v[4..].iter().zip(&mask).map(|(a, m)| a ^ m).collect();
            let ip: IpAddr = if v[1] == 1 { Ipv4Addr::from(<[u8; 4]>::try_from(ip.get(..4)?).ok()?).into() } else { Ipv6Addr::from(<[u8; 16]>::try_from(ip.get(..16)?).ok()?).into() };
            return Some((id, (ip, port).into()));
        }
        rest = rest.get(4 + len.next_multiple_of(4)..)?;
    }
    None
}

/// A question to the phone itself, the way ICE asks it (RFC 8445). Only the one who can read our letter knows the names and the password in it, and the answer has to come from
/// where the question went. So whoever answers really is there, and nobody can pretend it from outside.
pub fn check(id: &Id, names: &str, password: &str) -> Vec<u8> {
    let mut b = question(id).to_vec();
    let put = |b: &mut Vec<u8>, kind: u16, v: &[u8]| {
        b.extend(kind.to_be_bytes());
        b.extend((v.len() as u16).to_be_bytes());
        b.extend(v);
        b.resize(b.len().next_multiple_of(4), 0);
        let n = (b.len() - 20) as u16;
        b[2..4].copy_from_slice(&n.to_be_bytes());
    };
    put(&mut b, 0x0006, names.as_bytes());
    put(&mut b, 0x0024, &1_853_824_767u32.to_be_bytes());
    // We are the one that was called.
    put(&mut b, 0x8029, &id[..8]);
    // Both sums count the length as if they stood there already.
    for (kind, size) in [(0x0008, 20), (0x8028, 4)] {
        let n = (b.len() - 20 + 4 + size) as u16;
        b[2..4].copy_from_slice(&n.to_be_bytes());
        let sum = if kind == 0x0008 { hmac_sha1(password.as_bytes(), &b).to_vec() } else { (crate::zip::crc(0, &b) ^ 0x5354_554e).to_be_bytes().to_vec() };
        put(&mut b, kind, &sum);
    }
    b
}
/// Whether an answer to that comes from somebody who knows the password.
pub fn is_signed(b: &[u8], password: &str) -> bool {
    let mut at = 20;
    while let Some(h) = b.get(at..at + 4) {
        let (kind, len) = (u16::from_be_bytes([h[0], h[1]]), u16::from_be_bytes([h[2], h[3]]) as usize);
        if kind == 0x0008 {
            // The length counts as far as the end of this sum.
            let mut m = b[..at].to_vec();
            m[2..4].copy_from_slice(&((at + 4) as u16).to_be_bytes());
            return !password.is_empty() && b.get(at + 4..at + 24).is_some_and(|s| s == hmac_sha1(password.as_bytes(), &m));
        }
        at += 4 + len.next_multiple_of(4);
    }
    false
}
fn hmac_sha1(key: &[u8], m: &[u8]) -> [u8; 20] {
    let mut k = [0u8; 64];
    if key.len() > 64 {
        k[..20].copy_from_slice(&sha1_smol::Sha1::from(key).digest().bytes());
    } else {
        k[..key.len()].copy_from_slice(key);
    }
    let pad = |x: u8, m: &[u8]| {
        let mut s = sha1_smol::Sha1::new();
        s.update(&k.map(|b| b ^ x));
        s.update(m);
        s.digest().bytes()
    };
    pad(0x5c, &pad(0x36, m))
}

/// Where these servers are right now, of each one address of either kind.
pub fn servers(names: &[String]) -> Vec<SocketAddr> {
    names.iter().flat_map(|n| {
        let all: Vec<SocketAddr> = n.to_socket_addrs().map(Iterator::collect).unwrap_or_default();
        [true, false].into_iter().filter_map(move |four| all.iter().find(|a| a.is_ipv4() == four).copied()).collect::<Vec<_>>()
    }).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::util::unhex;
    /// The first example of RFC 5769, with the attributes in our order: its own sums are checked by the browsers in tests/test_remote.py.
    #[test]
    fn a_question_to_a_phone() {
        // RFC 2202, test case 2.
        assert_eq!(crate::util::hex(&hmac_sha1(b"Jefe", b"what do ya want for nothing?")), "effcdf6ae5eb2fa2d27416d5f184df9c259a7c79");
        let b = check(&[7; 12], "abcd:efgh", "secret");
        assert_eq!((b.len(), u16::from_be_bytes([b[2], b[3]]) as usize), (20 + 16 + 8 + 12 + 24 + 8, b.len() - 20));
        assert!(is_signed(&b, "secret") && !is_signed(&b, "secreT") && !is_signed(&b[..50], "secret") && !is_signed(&b, ""));
        assert_eq!((&b[20..24], &b[24..33], &b[56..60], &b[80..84]), (&[0, 6, 0, 9][..], &b"abcd:efgh"[..], &[0, 8, 0, 20][..], &[0x80, 0x28, 0, 4][..]));
    }
    /// From RFC 5769.
    #[test]
    fn the_examples_of_the_rfc() {
        let id = "b7e7a701bc34d686fa87dfae";
        let four = unhex(&format!("0101003c2112a442{id}8022000b7465737420766563746f7220002000080001a147e112a643")).unwrap();
        assert_eq!(answer(&four), Some((unhex(id).unwrap().try_into().unwrap(), "192.0.2.1:32853".parse().unwrap())));
        let six = unhex(&format!("010100482112a442{id}8022000b7465737420766563746f7220002000140002a1470113a9faa5d3f179bc25f4b5bed2b9d9")).unwrap();
        assert_eq!(answer(&six).unwrap().1, "[2001:db8:1234:5678:11:2233:4455:6677]:32853".parse().unwrap());
        assert!((0..four.len()).all(|n| answer(&four[..n]).is_none()) && answer(&question(&[7; 12])).is_none());
    }
}
