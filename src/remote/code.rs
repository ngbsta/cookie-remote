//! The six digits of the window, for a phone that cannot come by its camera: an icon on the home screen of an iPhone, for example, which nobody can open with a QR code. Typed at the address in this
//! network they pair by themselves, see local/greet.rs. Typed anywhere else they only bring an ordinary invitation, the same that a QR code carries, and everything after that is as with
//! one: in this house the phone is let in, from anywhere else somebody has to compare the four digits.
//!
//! Six digits can be guessed, and the introduction service sees everybody who comes. So the first two only say where the two meet: in one of a hundred rooms there, whose key is known to
//! all. The other four are never sent, nor is anything out of which they could be found. How that goes is called CPace (draft-irtf-cfrg-cpace), here with nothing but the first half of each
//! point, as that is what browsers give out. Both make the same starting point out of the digits, each multiplies it with a number of its own, and what both get out of the two results is
//! their key. Whoever listens learns nothing on which a list of all codes could be tried. Whoever takes the place of one of the two, the service included, has one guess, and then the window
//! shows another code. After three wrong ones in a row it has to wait, longer each time, and after a single one nobody gets in without the question any more, not even in this house.
//! The other end is web/core/code.js.
use super::curve::lift;
use super::hpke::{Pair, Public};
use super::{places, post, Remote, Tell};
use crate::app::{app, VERSION};
use crate::log;
use crate::plat::{lock, p256_meet, Wire};
use crate::util::{base64url, unbase64url, Lock};
use hmac_sha256::{Hash, HMAC};
use serde_json::{json, Value};
use std::sync::mpsc::{self, RecvTimeoutError};
use std::time::{Duration, Instant};

const KIND: &str = "cookimote code 1";
/// So long may it take until the other one has shown that it knows the digits, and so many may be about it at the same time.
const TALK: Duration = Duration::from_secs(12);
const TALKS: usize = 16;
/// So often a code may move on to another room, because somebody else came into the one it stood in.
const MOVES: u8 = 5;

/// How often in a row somebody came with wrong digits.
#[derive(Default)]
pub struct Wrong {
    n: u32,
    last: Option<Instant>,
}
impl Wrong {
    fn recent(&self) -> u32 {
        if self.last.is_some_and(|t| t.elapsed() < Duration::from_secs(3600)) { self.n } else { 0 }
    }
    /// How long nobody may try. Half a minute after the third one, twice as long after each one more, and never more than an hour.
    fn wait(&self) -> Option<Duration> {
        let n = self.recent().checked_sub(3)?;
        Duration::from_secs((30 << n.min(7)).min(3600)).checked_sub(self.last?.elapsed()).filter(|d| !d.is_zero())
    }
    fn add(&mut self) {
        (self.n, self.last) = (self.recent() + 1, Some(Instant::now()));
    }
}

/// Where the two digits lead: a hub at the introduction service like any other, only that everybody can work out its key.
fn room(code: &str) -> (String, String) {
    let key = format!("cookimote-code-{}", code.get(..2).unwrap_or_default());
    let slot = base64url(&Hash::hash(format!("{key}-slot").as_bytes())[..16]);
    (key, slot)
}
/// The point that both begin with.
fn start(code: &str) -> Public {
    (0..).find_map(|i| lift(&Hash::hash(format!("{KIND}\n{code}\n{i}").as_bytes()))).expect("every second number is one")
}
/// What both know once each has the half of the other. `phone` and `pc`: these halves.
fn shared(code: &str, both: [u8; 32], phone: &[u8], pc: &[u8]) -> [u8; 32] {
    HMAC::mac([format!("{KIND}\n{}\n", &code[..2]).as_bytes(), phone, pc].concat(), both)
}
/// The PC's half, and what follows from both. None if what came is no half of anything.
fn answer(code: &str, from: &Public, theirs: &[u8]) -> Option<([u8; 32], [u8; 32])> {
    let me = Pair::new()?;
    let mine = p256_meet(&me.private, &me.public, from)?;
    let both = p256_meet(&me.private, &me.public, &lift(theirs.try_into().ok()?)?)?;
    Some((mine, shared(code, both, theirs, &mine)))
}

/// Holds the room for a code for as long as the window shows it.
pub fn show(code: String, moves: u8) {
    let _ = std::thread::Builder::new().name("code".into()).stack_size(512 << 10).spawn(move || {
        if hold(&code) && moves < MOVES {
            // Another PC shows a code in the same room, or the line broke. Then this one is of no use, and there is another.
            app().other_code(&code, moves + 1);
        }
    });
}
/// True if the room was lost.
fn hold(code: &str) -> bool {
    let r = &app().remote;
    let Some(places) = places().filter(|_| r.up()) else { return false };
    let (from, (key, slot)) = (start(code), room(code));
    let (tx, rx) = mpsc::channel();
    let wire = match Wire::open(&places.signal, &format!("/1/{}", post::hub_of(&key)), &key, tx) {
        Ok(w) => w,
        Err(e) => {
            log::line("remote", &format!("no room for the code: {}", log::fault(&e)));
            return false;
        }
    };
    wire.send(&json!({"t": "hello", "ver": VERSION, "slots": [slot]}).to_string());
    let say = |to: &str, v: Value| wire.send(&json!({"t": "letter", "to": to, "m": v.to_string()}).to_string());
    // Who has begun, what he and this PC share if he knows the digits, and since when. By that alone nobody learns anything, so it is no guess, and it keeps nobody else out.
    let mut talks: Vec<(String, [u8; 32], Instant)> = Vec::new();
    while app().code_is(code) {
        talks.retain(|t| t.2.elapsed() < TALK);
        let heard = match rx.recv_timeout(Duration::from_millis(300)) {
            Ok(Tell::Heard(Some(t))) => serde_json::from_str::<Value>(&t).unwrap_or_default(),
            Ok(Tell::Heard(None)) | Err(RecvTimeoutError::Disconnected) => return true,
            _ => continue,
        };
        if heard["t"] != "letter" {
            continue;
        }
        let who = heard["from"].as_str().unwrap_or_default();
        let v: Value = serde_json::from_str(heard["m"].as_str().unwrap_or_default()).unwrap_or_default();
        let bytes = |k: &str| v[k].as_str().and_then(unbase64url).unwrap_or_default();
        match talks.iter().position(|t| t.0 == who) {
            None if v["a"].is_string() => {
                if let Some(w) = r.s.get().wrong.wait() {
                    say(who, json!({"no": "wait", "s": w.as_secs() + 1}));
                    continue;
                }
                match answer(code, &from, &bytes("a")) {
                    Some((mine, key)) => {
                        say(who, json!({"b": base64url(&mine)}));
                        if talks.len() >= TALKS {
                            talks.remove(0);
                        }
                        talks.push((who.into(), key, Instant::now()));
                    }
                    None => { say(who, json!({"no": "code"})); }
                }
            }
            Some(i) if v["p"].is_string() => {
                let key = talks.remove(i).1;
                // This is the one guess that he has. A wrong one is the end of this code, and of everybody else who has begun with it.
                if bytes("p") != HMAC::mac(b"phone", key) {
                    say(who, json!({"no": "code"}));
                    wrong(r, code);
                    return false;
                }
                let (k, n) = (HMAC::mac(b"key", key), HMAC::mac(b"iv", key));
                let sealed = app().use_code(code).then(|| r.by_code()).flatten().and_then(|i| lock(k.first_chunk()?, n.first_chunk()?, &[], json!({"i": i, "pc": crate::plat::pc_name()}).to_string().as_bytes()));
                say(who, sealed.map_or(json!({"no": "code"}), |s| json!({"i": base64url(&s)})));
                log::line("remote", "somebody typed the code: that phone has an invitation now");
                return false;
            }
            _ => { say(who, json!({"no": "code"})); }
        }
    }
    false
}
fn wrong(r: &Remote, code: &str) {
    r.s.get().wrong.add();
    log::line("remote", "somebody came with wrong digits: the window shows another code");
    app().event("wrong-key", &["internet"]);
    app().other_code(code, 0);
}

impl Remote {
    /// Whether the next one with the right digits may be let in without a question, if it is in this house.
    fn nobody_guessed(&self) -> bool {
        self.s.get().wrong.recent() == 0
    }
    /// The invitation that the right digits bring. It is handed out only once the introduction service knows of it, as the phone comes back with it at once.
    fn by_code(&self) -> Option<String> {
        let sure = self.nobody_guessed();
        let (tx, rx) = mpsc::channel();
        let text = self.for_code(sure, tx)?;
        let _ = rx.recv_timeout(Duration::from_secs(4));
        Some(text)
    }
    /// A phone that came with the digits is in, so it was the right one.
    pub(super) fn code_worked(&self) {
        self.s.get().wrong = Wrong::default();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// What the phone does, see web/core/code.js.
    fn phone(code: &str) -> (Pair, [u8; 32]) {
        let me = Pair::new().unwrap();
        let mine = p256_meet(&me.private, &me.public, &start(code)).unwrap();
        (me, mine)
    }
    #[test]
    fn only_the_same_digits_lead_to_the_same_key() {
        let (me, mine) = phone("123456");
        for (code, same) in [("123456", true), ("123457", false), ("923456", false)] {
            let (theirs, key) = answer(code, &start(code), &mine).unwrap();
            let both = p256_meet(&me.private, &me.public, &lift(&theirs).unwrap()).unwrap();
            assert_eq!(shared("123456", both, &mine, &theirs) == key, same, "{code}");
        }
        // What is no half of a point is not answered, nor is anything of another length.
        assert!(answer("123456", &start("123456"), &[255; 32]).is_none() && answer("123456", &start("123456"), &[1; 31]).is_none());
        assert!(start("000001") != start("000002") && room("123456") == room("129999") && room("123456") != room("133456"));
    }
    #[test]
    fn waiting_gets_longer() {
        let mut w = Wrong::default();
        let mut l = vec![];
        for _ in 0..12 {
            l.push(w.wait().map_or(0, |d| d.as_secs_f64().round() as u64));
            w.add();
        }
        assert_eq!(l, [0, 0, 0, 30, 60, 120, 240, 480, 960, 1920, 3600, 3600]);
    }
}
