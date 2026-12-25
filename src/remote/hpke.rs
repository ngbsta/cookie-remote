//! Sealed letters, as RFC 9180 (HPKE) describes them: DHKEM(P-256, HKDF-SHA256), HKDF-SHA256, AES-128-GCM. Browsers, iOS and Android have
//! all of the parts. A letter can only be opened by the one it is for, and shows that it comes from the one who says so. With a third
//! secret in the mix ("psk", what an invitation carries) it also shows that the sender has seen that.
use crate::plat::{lock, p256_meet, p256_pair, unlock};
use hmac_sha256::{HKDF, HMAC};

/// A private key and the public one that belongs to it.
#[derive(Clone, PartialEq)]
pub struct Pair {
    pub private: [u8; 32],
    pub public: Public,
}
pub type Public = [u8; 65];
impl Pair {
    pub fn new() -> Option<Pair> {
        p256_pair().map(|(private, public)| Pair { private, public })
    }
    fn meet(&self, theirs: &Public) -> Option<[u8; 32]> {
        p256_meet(&self.private, &self.public, theirs)
    }
}

/// What both ends have to agree on, or the letter does not open.
#[derive(Clone, Copy)]
pub struct About<'a> {
    pub info: &'a [u8],
    pub aad: &'a [u8],
    /// The third secret and what it is called. Both empty if there is none.
    pub psk: (&'a [u8], &'a [u8]),
}

const KEM: &[u8] = b"KEM\x00\x10";
const HPKE: &[u8] = b"HPKE\x00\x10\x00\x01\x00\x01";

fn extract(suite: &[u8], salt: &[u8], label: &str, ikm: &[u8]) -> [u8; 32] {
    HMAC::mac([b"HPKE-v1", suite, label.as_bytes(), ikm].concat(), if salt.is_empty() { &[0; 32] } else { salt })
}
fn expand<const N: usize>(suite: &[u8], prk: &[u8; 32], label: &str, info: &[u8]) -> [u8; N] {
    let mut o = [0; N];
    HKDF::expand(&mut o, prk, [&(N as u16).to_be_bytes()[..], b"HPKE-v1", suite, label.as_bytes(), info].concat());
    o
}
fn shared(first: [u8; 32], second: [u8; 32], enc: &Public, to: &Public, from: &Public) -> [u8; 32] {
    let prk = extract(KEM, &[], "eae_prk", &[first, second].concat());
    expand(KEM, &prk, "shared_secret", &[&enc[..], to, from].concat())
}
fn schedule(shared: &[u8; 32], a: &About) -> ([u8; 16], [u8; 12]) {
    // The way with a proof of who sends it, without and with a third secret.
    let mode = if a.psk.0.is_empty() { 2 } else { 3 };
    let ctx = [&[mode][..], &extract(HPKE, &[], "psk_id_hash", a.psk.1), &extract(HPKE, &[], "info_hash", a.info)].concat();
    let s = extract(HPKE, shared, "secret", a.psk.0);
    (expand(HPKE, &s, "key", &ctx), expand(HPKE, &s, "base_nonce", &ctx))
}

fn seal_with(once: &Pair, from: &Pair, to: &Public, a: &About, msg: &[u8]) -> Option<Vec<u8>> {
    let (key, nonce) = schedule(&shared(once.meet(to)?, from.meet(to)?, &once.public, to, &from.public), a);
    Some([&once.public[..], &lock(&key, &nonce, a.aad, msg)?].concat())
}
pub fn seal(from: &Pair, to: &Public, a: &About, msg: &[u8]) -> Option<Vec<u8>> {
    seal_with(&Pair::new()?, from, to, a, msg)
}
pub fn open(me: &Pair, from: &Public, a: &About, letter: &[u8]) -> Option<Vec<u8>> {
    let (enc, ct) = letter.split_first_chunk::<65>()?;
    let (key, nonce) = schedule(&shared(me.meet(enc)?, me.meet(from)?, enc, &me.public, from), a);
    unlock(&key, &nonce, a.aad, ct)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::util::{hex, unhex};
    fn b<const N: usize>(s: &str) -> [u8; N] {
        unhex(s).unwrap().try_into().unwrap()
    }
    fn about<'a>(v: &'a [Vec<u8>]) -> About<'a> {
        About { info: &v[0], aad: &v[1], psk: (&v[2], &v[3]) }
    }
    /// The examples of the RFC itself, from github.com/cfrg/draft-irtf-cfrg-hpke.
    #[test]
    fn the_examples_of_the_rfc() {
        let l: serde_json::Value = serde_json::from_str(include_str!("../../tests/hpke.json")).unwrap();
        for v in l.as_array().unwrap() {
            let s = |k: &str| v[k].as_str().unwrap_or("");
            let pair = |k: &str| Pair { private: b(s(&format!("sk{k}m"))), public: b(s(&format!("pk{k}m"))) };
            let (once, from, to) = (pair("E"), pair("S"), pair("R"));
            let e = &v["encryptions"][0];
            let t: Vec<Vec<u8>> = [s("info"), e["aad"].as_str().unwrap(), s("psk"), s("psk_id")].iter().map(|h| unhex(h).unwrap()).collect();
            let (a, pt) = (about(&t), unhex(e["pt"].as_str().unwrap()).unwrap());
            assert_eq!(hex(&shared(once.meet(&to.public).unwrap(), from.meet(&to.public).unwrap(), &once.public, &to.public, &from.public)), s("shared_secret"));
            let letter = seal_with(&once, &from, &to.public, &a, &pt).unwrap();
            assert_eq!(hex(&letter), format!("{}{}", s("enc"), e["ct"].as_str().unwrap()));
            assert_eq!(open(&to, &from.public, &a, &letter).unwrap(), pt);
        }
        assert_eq!(l.as_array().unwrap().iter().map(|v| v["mode"].as_u64().unwrap()).collect::<Vec<_>>(), [2, 3]);
    }
    #[test]
    fn only_the_right_ones() {
        let (me, you, other) = (Pair::new().unwrap(), Pair::new().unwrap(), Pair::new().unwrap());
        let a = About { info: b"i", aad: b"a", psk: (&[], &[]) };
        let l = seal(&you, &me.public, &a, "halló".as_bytes()).unwrap();
        assert_eq!(open(&me, &you.public, &a, &l).unwrap(), "halló".as_bytes());
        assert!(seal(&you, &me.public, &a, b"halli").unwrap() != seal(&you, &me.public, &a, b"halli").unwrap());
        // Somebody else, from somebody else, about something else, with a third secret, changed on its way, too short.
        assert!(open(&other, &you.public, &a, &l).is_none() && open(&me, &other.public, &a, &l).is_none());
        for x in [About { info: b"x", ..a }, About { aad: b"x", ..a }, About { psk: (&[7; 32], b"p"), ..a }] {
            assert!(open(&me, &you.public, &x, &l).is_none());
        }
        for i in 0..l.len() {
            let mut x = l.clone();
            x[i] ^= 1;
            assert!(open(&me, &you.public, &a, &x).is_none(), "{i}");
        }
        assert!((0..l.len()).all(|n| open(&me, &you.public, &a, &l[..n]).is_none()));
        // A place that is not on the curve would give the key away bit by bit.
        let mut off = you.public;
        off[64] ^= 1;
        assert!(me.meet(&off).is_none() && me.meet(&[0; 65]).is_none() && me.meet(&[4; 65]).is_none());
    }
}
