//! Several files as one, for browsers that take only one at a time. Every byte of it is known before the first one leaves, so it can be fetched in
//! pieces and goes on where it was cut off. Nothing is packed tighter: photos and films are already.

/// A file that goes in.
pub struct Entry {
    pub name: String,
    pub size: u64,
    pub crc: u32,
    /// When it was changed last, in seconds since 1970.
    pub time: u64,
}

/// The whole is a row of these.
#[derive(Debug, PartialEq)]
pub enum Part {
    Bytes(Vec<u8>),
    /// The file with this number, from its beginning to its end.
    File(usize, u64),
}
impl Part {
    pub fn len(&self) -> u64 {
        match self {
            Part::Bytes(b) => b.len() as u64,
            Part::File(_, n) => *n,
        }
    }
}

/// From here on a number does not fit into the old fields and stands in an additional one (ZIP64).
const BIG: u64 = 0xffff_ffff;

/// Day and time as MS-DOS wrote them, in Greenwich. Whoever knows better takes the exact one that stands beside it.
fn dos(t: u64) -> [u16; 2] {
    let (day, s) = ((t / 86_400) as i64 + 719_468, t % 86_400);
    // Years begin on 1 March here, so that the odd day is the last one. A block of 400 years always has the same length.
    let e = day.rem_euclid(146_097);
    let y = (e - e / 1460 + e / 36_524 - e / 146_096) / 365;
    let d = e - (365 * y + y / 4 - y / 100);
    let m = (5 * d + 2) / 153;
    let month = if m < 10 { m + 3 } else { m - 9 };
    let year = (y + day.div_euclid(146_097) * 400 + (month < 3) as i64 - 1980).clamp(0, 127);
    [(s % 60 / 2 | (s / 60 % 60) << 5 | (s / 3600) << 11) as u16, ((d - (153 * m + 2) / 5 + 1) | month << 5 | year << 9) as u16]
}

struct Out(Vec<u8>);
impl Out {
    fn two(&mut self, l: &[u16]) -> &mut Self {
        l.iter().for_each(|v| self.0.extend(v.to_le_bytes()));
        self
    }
    fn four(&mut self, l: &[u32]) -> &mut Self {
        l.iter().for_each(|v| self.0.extend(v.to_le_bytes()));
        self
    }
    fn eight(&mut self, l: &[u64]) -> &mut Self {
        l.iter().for_each(|v| self.0.extend(v.to_le_bytes()));
        self
    }
    /// The additional fields: the numbers that are too big for their place, and the time.
    fn more(big: Vec<u64>, time: u64) -> Vec<u8> {
        let mut o = Out(Vec::new());
        if !big.is_empty() {
            o.two(&[1, big.len() as u16 * 8]).eight(&big);
        }
        o.two(&[0x5455, 5]).0.push(1);
        o.four(&[time.min(BIG) as u32]);
        o.0
    }
}

pub fn plan(l: &[Entry]) -> Vec<Part> {
    let (mut parts, mut at, mut list) = (Vec::new(), 0u64, Out(Vec::new()));
    let short = |n: u64| n.min(BIG) as u32;
    for (i, e) in l.iter().enumerate() {
        let [time, date] = dos(e.time);
        let big = e.size >= BIG;
        // The sign that the name is UTF-8, and no packing.
        let head = |need: u16| [need, 0x800, 0, time, date];
        let more = Out::more(if big { vec![e.size; 2] } else { Vec::new() }, e.time);
        let mut o = Out(Vec::new());
        o.four(&[0x0403_4b50]).two(&head(if big { 45 } else { 20 })).four(&[e.crc, short(e.size), short(e.size)]).two(&[e.name.len() as u16, more.len() as u16]);
        o.0.extend(e.name.bytes());
        o.0.extend(more);

        let far: Vec<u64> = [(big, e.size), (big, e.size), (at >= BIG, at)].iter().filter(|x| x.0).map(|x| x.1).collect();
        let need = if far.is_empty() { 20 } else { 45 };
        let more = Out::more(far, e.time);
        list.four(&[0x0201_4b50]).two(&[need]).two(&head(need)).four(&[e.crc, short(e.size), short(e.size)]).two(&[e.name.len() as u16, more.len() as u16, 0, 0, 0]).four(&[0x20, short(at)]);
        list.0.extend(e.name.bytes());
        list.0.extend(more);
        at += o.0.len() as u64 + e.size;
        parts.extend([Part::Bytes(o.0), Part::File(i, e.size)]);
    }
    let (n, size) = (l.len() as u64, list.0.len() as u64);
    if n >= 0xffff || at >= BIG || size >= BIG {
        list.four(&[0x0606_4b50]).eight(&[44]).two(&[45, 45]).four(&[0, 0]).eight(&[n, n, size, at]);
        list.four(&[0x0706_4b50, 0]).eight(&[at + size]).four(&[1]);
    }
    let few = n.min(0xffff) as u16;
    list.four(&[0x0605_4b50]).two(&[0, 0, few, few]).four(&[short(size), short(at)]).two(&[0]);
    parts.push(Part::Bytes(list.0));
    parts
}

/// The checksum that a ZIP asks for, eight bytes at a time: it has to keep up with the disk.
const TABLE: [[u32; 256]; 8] = {
    let mut t = [[0u32; 256]; 8];
    let mut i = 0;
    while i < 256 {
        let (mut c, mut k) = (i as u32, 0);
        while k < 8 {
            c = if c & 1 != 0 { c >> 1 ^ 0xedb8_8320 } else { c >> 1 };
            k += 1;
        }
        t[0][i] = c;
        i += 1;
    }
    let mut j = 1;
    while j < 8 {
        let mut i = 0;
        while i < 256 {
            let p = t[j - 1][i];
            t[j][i] = p >> 8 ^ t[0][(p & 255) as usize];
            i += 1;
        }
        j += 1;
    }
    t
};
/// Goes on from the checksum of what came before, which is 0 at the beginning.
pub fn crc(before: u32, b: &[u8]) -> u32 {
    let mut c = !before;
    let mut eights = b.chunks_exact(8);
    for x in &mut eights {
        let (a, z) = (u32::from_le_bytes([x[0], x[1], x[2], x[3]]) ^ c, u32::from_le_bytes([x[4], x[5], x[6], x[7]]));
        let at = |t: usize, v: u32, s: u32| TABLE[t][(v >> s & 255) as usize];
        c = at(7, a, 0) ^ at(6, a, 8) ^ at(5, a, 16) ^ at(4, a, 24) ^ at(3, z, 0) ^ at(2, z, 8) ^ at(1, z, 16) ^ at(0, z, 24);
    }
    for x in eights.remainder() {
        c = c >> 8 ^ TABLE[0][((c ^ *x as u32) & 255) as usize];
    }
    !c
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn checksums() {
        assert_eq!((crc(0, b"123456789"), crc(0, b"")), (0xcbf4_3926, 0));
        let b: Vec<u8> = (0..1000u32).map(|i| (i * 7 % 251) as u8).collect();
        for cut in [0, 1, 7, 8, 500, 999, 1000] {
            assert_eq!(crc(crc(0, &b[..cut]), &b[cut..]), crc(0, &b));
        }
    }
    #[test]
    fn days() {
        // 1 March 2024, 13:45:58, and the first day MS-DOS knows.
        assert_eq!(dos(1_709_300_758), [13 << 11 | 45 << 5 | 29, 44 << 9 | 3 << 5 | 1]);
        assert_eq!((dos(315_532_800)[1], dos(0)[1] >> 9), (1 << 5 | 1, 0));
    }
    /// tests/test_files.py opens the real thing. Here only what would need gigabytes there.
    #[test]
    fn beyond_four_gigabytes() {
        let e = |size| Entry { name: "ü.bin".into(), size, crc: 1, time: 1 };
        let l = plan(&[e(5 << 30), e(3)]);
        let Part::Bytes(end) = &l[4] else { panic!() };
        let at = l[..4].iter().map(Part::len).sum::<u64>();
        assert!(end.windows(4).any(|w| w == 0x0606_4b50u32.to_le_bytes()) && end.windows(8).any(|w| w == at.to_le_bytes()));
        assert!(!plan(&[e(3)]).iter().any(|p| matches!(p, Part::Bytes(b) if b.windows(4).any(|w| w == 0x0606_4b50u32.to_le_bytes()))));
    }
}
