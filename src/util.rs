//! Small helpers shared by every module.
use std::sync::{Mutex, MutexGuard};
use std::time::{SystemTime, UNIX_EPOCH};

/// Lock that survives a panic in another thread: the app must keep serving the phone.
pub trait Lock<T> {
    fn get(&self) -> MutexGuard<'_, T>;
}
impl<T> Lock<T> for Mutex<T> {
    fn get(&self) -> MutexGuard<'_, T> {
        self.lock().unwrap_or_else(|e| e.into_inner())
    }
}

/// Runs a part of the program that is needed for as long as the program runs. Should it ever fail, it starts again.
pub fn forever(name: &str, stack_kb: usize, f: impl Fn() + Send + 'static) -> std::io::Result<()> {
    let run = move || {
        while std::panic::catch_unwind(std::panic::AssertUnwindSafe(&f)).is_err() {
            std::thread::sleep(std::time::Duration::from_millis(500));
        }
    };
    std::thread::Builder::new().name(name.into()).stack_size(stack_kb << 10).spawn(run).map(|_| ())
}

pub fn unix_ms() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis() as u64).unwrap_or(0)
}

pub fn random<const N: usize>() -> [u8; N] {
    let mut b = [0u8; N];
    // Without a working random source there is no safe key, so refuse to go on.
    getrandom::fill(&mut b).expect("no secure random source");
    b
}

pub fn hex(b: &[u8]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect()
}

pub fn unhex(s: &str) -> Option<Vec<u8>> {
    (s.is_ascii() && s.len() % 2 == 0).then_some(())?;
    (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).ok()).collect()
}

/// A secret made together over an open line (X25519). Takes the other end's half; gives our half and the secret.
pub fn meet(theirs: &str) -> Option<(String, String)> {
    let u: [u8; 32] = unhex(theirs)?.try_into().ok()?;
    let k = random::<32>();
    let s = x25519_dalek::x25519(k, u);
    // Some made-up halves always lead to nothing but zeros.
    (s != [0; 32]).then(|| (hex(&x25519_dalek::x25519(k, x25519_dalek::X25519_BASEPOINT_BYTES)), hex(&s)))
}
/// Covers something so that only the one who has the secret can read it. `once` may never come twice with the same secret.
pub fn cover(what: &[u8], secret: &str, once: &str) -> String {
    let mask = |i: usize| hmac_sha256::HMAC::mac(if i == 0 { once.into() } else { format!("{once}:{i}") }, secret);
    hex(&what.chunks(32).enumerate().flat_map(|(i, c)| c.iter().zip(mask(i)).map(|(a, b)| a ^ b).collect::<Vec<u8>>()).collect::<Vec<u8>>())
}

const B64: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
pub fn base64(b: &[u8]) -> String {
    let mut o = String::with_capacity(b.len().div_ceil(3) * 4);
    for c in b.chunks(3) {
        let n = (c[0] as u32) << 16 | (*c.get(1).unwrap_or(&0) as u32) << 8 | *c.get(2).unwrap_or(&0) as u32;
        for i in 0..4 {
            o.push(if i <= c.len() { B64[(n >> (18 - 6 * i)) as usize & 63] as char } else { '=' });
        }
    }
    o
}

/// The kind of base64 that can stand in an address, without the signs that only fill up.
pub fn base64url(b: &[u8]) -> String {
    base64(b).trim_end_matches('=').replace('+', "-").replace('/', "_")
}
pub fn unbase64url(s: &str) -> Option<Vec<u8>> {
    let mut o = Vec::with_capacity(s.len() * 3 / 4);
    for c in s.as_bytes().chunks(4) {
        let mut n = 0u32;
        for x in c {
            n = n << 6 | B64.iter().position(|y| *y == match x { b'-' => b'+', b'_' => b'/', x => *x })? as u32;
        }
        match c.len() {
            4 => o.extend(&n.to_be_bytes()[1..]),
            3 => o.extend(&(n >> 2).to_be_bytes()[2..]),
            2 => o.push((n >> 4) as u8),
            _ => return None,
        }
    }
    Some(o)
}

/// Letters and digits that survive being read aloud or copied by hand, five bits in each.
pub fn random_text<const N: usize>() -> String {
    const A: &[u8; 32] = b"abcdefghijkmnpqrstuvwxyz23456789";
    random::<N>().iter().map(|x| A[(*x & 31) as usize] as char).collect()
}
/// A key of 130 bits.
pub fn new_key() -> String {
    random_text::<26>()
}

pub fn hmac(key: &str, msg: &str) -> String {
    hex(&hmac_sha256::HMAC::mac(msg.as_bytes(), key.as_bytes()))
}

/// Compare without telling an attacker how many characters were right.
pub fn same(a: &str, b: &str) -> bool {
    a.len() == b.len() && a.bytes().zip(b.bytes()).fold(0u8, |d, (x, y)| d | (x ^ y)) == 0
}

/// What stands behind the ? of a path.
pub fn pairs(query: &str) -> std::collections::HashMap<String, String> {
    query.split('&').filter_map(|p| p.split_once('=')).map(|(k, v)| (k.to_string(), percent_decode(v))).collect()
}
/// For a name that stands in an address or in a header.
pub fn percent_encode(s: &str) -> String {
    s.bytes().map(|b| if b.is_ascii_alphanumeric() || b"-._~".contains(&b) { (b as char).to_string() } else { format!("%{b:02X}") }).collect()
}
fn percent_decode(s: &str) -> String {
    let b = s.as_bytes();
    let mut o = Vec::with_capacity(b.len());
    let mut i = 0;
    while i < b.len() {
        if b[i] == b'%' {
            if let Some(v) = b.get(i + 1..i + 3).and_then(|h| std::str::from_utf8(h).ok()).and_then(|h| u8::from_str_radix(h, 16).ok()) {
                o.push(v);
                i += 3;
                continue;
            }
        }
        o.push(if b[i] == b'+' { b' ' } else { b[i] });
        i += 1;
    }
    String::from_utf8_lossy(&o).into_owned()
}

/// What Windows is asked to open for a favourite: an address, a program, a folder or something like steam://open/main.
#[cfg_attr(not(windows), allow(dead_code))]
pub fn address(target: &str) -> String {
    let t = target.trim().trim_matches('"');
    let host = t.split(['/', '?', '#']).next().unwrap_or(t);
    // "nas:5000" is a place, "tel:112" and "steam:" say what kind of address follows.
    let (name, port) = match host.rsplit_once(':') {
        Some((n, p)) if (1..=5).contains(&p.len()) && p.bytes().all(|b| b.is_ascii_digit()) && !["tel", "sms", "callto"].contains(&n) => (n, true),
        _ => (host, false),
    };
    let scheme = !port && t.split_once(':').is_some_and(|(s, _)| s.len() > 1 && s.chars().all(|c| c.is_ascii_alphanumeric() || "+-.".contains(c)));
    let path = t.contains('\\') || t.get(1..2) == Some(":") || !(port || t.contains('.')) || t.to_lowercase().ends_with(".exe");
    if scheme || path {
        return t.to_string();
    }
    // What stands at home, a router or a small server, hardly ever speaks https.
    let home = !name.contains('.') || name.parse::<std::net::Ipv4Addr>().is_ok() || [".local", ".lan", ".home", ".internal"].iter().any(|e| name.to_ascii_lowercase().ends_with(e));
    format!("http{}://{t}", if home { "" } else { "s" })
}

/// Longest prefix of `s` with at most `n` characters.
pub fn clip(s: &str, n: usize) -> &str {
    s.char_indices().nth(n).map(|(i, _)| &s[..i]).unwrap_or(s)
}

pub fn gzip(data: &[u8]) -> Vec<u8> {
    let mut o = vec![0x1f, 0x8b, 8, 0, 0, 0, 0, 0, 0, 255];
    o.extend(miniz_oxide::deflate::compress_to_vec(data, 8));
    o.extend(crate::zip::crc(0, data).to_le_bytes());
    o.extend((data.len() as u32).to_le_bytes());
    o
}

/// Switches for the tests. The program people run on Windows does not listen to them.
pub fn test_switch(name: &str) -> Option<String> {
    if cfg!(windows) { None } else { std::env::var(name).ok() }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn a_failed_part_starts_again() {
        static N: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
        forever("attempt", 128, || if N.fetch_add(1, std::sync::atomic::Ordering::SeqCst) == 0 { panic!("on purpose") }).unwrap();
        std::thread::sleep(std::time::Duration::from_millis(900));
        assert_eq!(N.load(std::sync::atomic::Ordering::SeqCst), 2);
    }
    #[test]
    fn a_secret_over_an_open_line() {
        // The other end, done by hand.
        let k = random::<32>();
        let half = hex(&x25519_dalek::x25519(k, x25519_dalek::X25519_BASEPOINT_BYTES));
        let (mine, secret) = meet(&half).unwrap();
        assert_eq!(secret, hex(&x25519_dalek::x25519(k, unhex(&mine).unwrap().try_into().unwrap())));
        let key = new_key();
        let sent = cover(key.as_bytes(), &secret, "ab");
        assert_ne!(sent, hex(key.as_bytes()));
        let m = unhex(&hmac(&secret, "ab")).unwrap();
        assert_eq!(unhex(&sent).unwrap().iter().zip(m).map(|(a, b)| a ^ b).collect::<Vec<u8>>(), key.as_bytes());
        assert!(meet("").is_none() && meet(&"00".repeat(32)).is_none() && meet("abcd").is_none());
    }
    #[test]
    fn what_favourites_open() {
        for (a, b) in [
            ("youtube.com", "https://youtube.com"), (" https://a.b/c?d=e:5 ", "https://a.b/c?d=e:5"), ("example.org:8443/x", "https://example.org:8443/x"), ("a.b/c:80", "https://a.b/c:80"),
            ("steam://open/main", "steam://open/main"), ("mailto:a@b.c", "mailto:a@b.c"), ("tel:112", "tel:112"), ("spotify:track:4uLU6hMCjMI75M1A2tKUQC", "spotify:track:4uLU6hMCjMI75M1A2tKUQC"), ("ms-settings:display", "ms-settings:display"),
            ("notepad", "notepad"), ("\"C:\\Program Files\\a.b\\x.exe\"", "C:\\Program Files\\a.b\\x.exe"), ("C:/Games/x.exe", "C:/Games/x.exe"), ("\\\\nas\\films", "\\\\nas\\films"), ("vlc.exe", "vlc.exe"),
            // things at home: a router, a home server, a PC with a name. Hardly any of them speaks https.
            ("192.168.0.1", "http://192.168.0.1"), ("192.168.0.10:8123", "http://192.168.0.10:8123"), ("192.168.0.10:8123/lovelace", "http://192.168.0.10:8123/lovelace"), ("localhost:3000", "http://localhost:3000"),
            ("nas:5000", "http://nas:5000"), ("homeassistant.local:8123", "http://homeassistant.local:8123"), ("router.lan", "http://router.lan"),
        ] {
            assert_eq!(address(a), b, "{a}");
        }
    }
    #[test]
    fn encodings() {
        assert_eq!(base64(b"M"), "TQ==");
        assert_eq!(base64(b"Ma"), "TWE=");
        assert_eq!(base64(b"Man"), "TWFu");
        for n in 0..9 {
            let b: Vec<u8> = (0..n).map(|i| (i * 71 + 250) as u8).collect();
            assert_eq!(unbase64url(&base64url(&b)), Some(b));
        }
        assert_eq!((base64url(&[251, 255]), unbase64url("a"), unbase64url("a b!")), ("-_8".into(), None, None));
        assert_eq!(percent_decode("a%20b%C3%A9+c%"), "a bé c%");
        assert_eq!((percent_encode("ç 1&%.jpg").as_str(), percent_decode(&percent_encode("写真 🍪+%20")).as_str()), ("%C3%A7%201%26%25.jpg", "写真 🍪+%20"));
        assert_eq!(clip("éüö", 2), "éü");
        assert_eq!(hmac("key", "The quick brown fox jumps over the lazy dog"), "f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8");
        assert!(same("ab", "ab") && !same("ab", "ac") && !same("a", "ab"));
        assert_eq!(new_key().len(), 26);
        assert_eq!(unhex("00ff7a"), Some(vec![0, 255, 122]));
        assert!(unhex("0").is_none() && unhex("zz").is_none() && unhex("éé").is_none());
        let g = gzip(b"hello hello hello");
        assert_eq!(miniz_oxide::inflate::decompress_to_vec(&g[10..g.len() - 8]).unwrap(), b"hello hello hello");
    }
}
