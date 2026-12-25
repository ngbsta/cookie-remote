//! Asks a public server from which address our packets come once they have left the house (STUN, RFC 8489).
use std::net::{IpAddr, Ipv4Addr, Ipv6Addr, SocketAddr, ToSocketAddrs};

/// Free and open to everybody. Two of them, because a router that gives every partner another address is one through which hardly anybody gets.
pub const SERVERS: [&str; 2] = ["stun.cloudflare.com:3478", "stun.l.google.com:19302"];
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

/// Where the servers are right now, of each one address of either kind.
pub fn servers() -> Vec<SocketAddr> {
    let list = crate::util::test_switch("COOKIMOTE_STUN");
    let names: Vec<&str> = list.as_deref().map_or(SERVERS.to_vec(), |l| l.split(',').filter(|s| !s.is_empty()).collect());
    names.iter().flat_map(|n| {
        let all: Vec<SocketAddr> = n.to_socket_addrs().map(Iterator::collect).unwrap_or_default();
        [true, false].into_iter().filter_map(move |four| all.iter().find(|a| a.is_ipv4() == four).copied()).collect::<Vec<_>>()
    }).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::util::unhex;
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
