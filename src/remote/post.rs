//! What stands on the letters between a phone and this PC, and what an invitation is made of. The other end is door/door.js.
use super::hpke::{open, seal, About, Pair, Public};
use crate::util::{base64url, unbase64url};
use hmac_sha256::{Hash, HMAC};
use serde_json::Value;

/// The language of the letters, and the oldest one that is still understood.
pub const SPOKEN: u64 = 1;
pub const OLDEST: u64 = 1;
const INFO: &[u8] = b"cookimote remote 1";
const NAME: &[u8] = b"invitation";

/// A hub is called after the key that proves whose it is.
pub fn hub_of(key: &str) -> String {
    base64url(&Hash::hash(key.as_bytes())[..16])
}

/// What only the one who got the invitation knows. The slot its letter comes through and the third secret of the seal both follow from it.
#[derive(Clone, PartialEq)]
pub struct Ticket(pub [u8; 32]);
impl Ticket {
    pub fn new() -> Ticket {
        Ticket(crate::util::random())
    }
    pub fn slot(&self) -> String {
        base64url(&HMAC::mac(b"slot", self.0)[..16])
    }
    fn psk(&self) -> [u8; 32] {
        HMAC::mac(b"psk", self.0)
    }
    /// The invitation itself, as it stands in a QR code or an address: version, hub, secret, and our public key in its short form.
    pub fn text(&self, hub: &str, me: &Public) -> String {
        let hub = unbase64url(hub).unwrap_or_default();
        base64url(&[&[SPOKEN as u8][..], &hub, &self.0, &[2 | me[64] & 1], &me[1..33]].concat())
    }
}

/// Where a letter belongs: what it is, through which slot of which hub it goes, and for an answer to what.
pub struct Place<'a> {
    pub hub: &'a str,
    pub slot: &'a str,
}
impl Place<'_> {
    fn aad(&self, what: &str) -> Vec<u8> {
        [what, self.hub, self.slot].join("\n").into_bytes()
    }
    /// Reads a letter from a phone. "offer" begins a connection, "more" adds to it.
    pub fn read(&self, what: &str, me: &Pair, from: &Public, ticket: Option<&Ticket>, letter: &[u8]) -> Option<Value> {
        let psk = ticket.map(Ticket::psk);
        let about = About { info: INFO, aad: &self.aad(what), psk: psk.as_ref().map_or((&[], &[]), |p| (&p[..], NAME)) };
        serde_json::from_slice(&open(me, from, &about, letter)?).ok()
    }
    /// Writes one to it. `to_what` is the number of the offer that it answers, so an old answer fits no new question.
    pub fn write(&self, me: &Pair, to: &Public, to_what: u64, v: &Value) -> Option<String> {
        let about = About { info: INFO, aad: &self.aad(&format!("answer {to_what}")), psk: (&[], &[]) };
        Some(base64url(&seal(me, to, &about, v.to_string().as_bytes())?))
    }
}

/// The four digits that the window and the phone both show, so that the right one is let in. They follow from the first letter.
pub fn digits(letter: &[u8]) -> String {
    let h = Hash::hash(letter);
    format!("{:04}", u32::from_be_bytes([h[0], h[1], h[2], h[3]]) % 10_000)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    #[test]
    fn an_invitation() {
        let (t, me) = (Ticket([7; 32]), Pair::new().unwrap());
        let s = t.text(&hub_of("key"), &me.public);
        let b = unbase64url(&s).unwrap();
        assert_eq!((b.len(), b[0], hub_of("key").len(), t.slot().len(), s.len()), (82, 1, 22, 22, 110));
        assert_eq!((&b[17..49], &b[50..], b[49]), (&[7; 32][..], &me.public[1..33], if me.public[64] % 2 == 1 { 3 } else { 2 }));
        assert!(Ticket::new() != Ticket::new() && t.psk() != t.0);
    }
    #[test]
    fn letters_belong_where_they_were_sent() {
        let (pc, phone) = (Pair::new().unwrap(), Pair::new().unwrap());
        let (here, there) = (Place { hub: "h", slot: "s" }, Place { hub: "h", slot: "t" });
        let l = unbase64url(&here.write(&pc, &phone.public, 5, &json!({"a": 1})).unwrap()).unwrap();
        let read = |p: &Place, what: &str| p.read(what, &phone, &pc.public, None, &l);
        assert_eq!(read(&here, "answer 5"), Some(json!({"a": 1})));
        assert!(read(&there, "answer 5").is_none() && read(&here, "answer 6").is_none() && read(&here, "offer").is_none());
        assert_eq!(digits(&l).len(), 4);
    }
}
