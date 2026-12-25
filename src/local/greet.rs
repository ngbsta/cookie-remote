//! At the door of the home network: a phone proves that it knows a key, or joins with the QR code, the six digits or the key that all
//! phones shared before 3.0. No key ever crosses the network in readable form.
use super::ws::{Outbox, Reader};
use super::Guard;
use crate::app::{app, App};
use crate::devices::{knows, Hello, Joined};
use crate::link::{In, Msg, Out, OLDEST, SPOKEN};
use crate::log;
use crate::nets::Verdict;
use crate::session::{serve, Session};
use crate::util::{cover, hex, hmac, meet, random};
use serde_json::{json, Value};
use std::io;
use std::net::{IpAddr, TcpStream};
use std::sync::Arc;
use std::time::Duration;

/// A phone that knows a key.
struct Pass {
    device: String,
    /// Empty for the shared key of an older version.
    key: String,
    secret: String,
    nonce: String,
    c: String,
    new: bool,
}

pub fn run(s: TcpStream, rest: Vec<u8>, ip: IpAddr, agent: &str) -> io::Result<()> {
    let ours = s.local_addr()?.ip();
    let out = Outbox::start(s.try_clone()?)?;
    let not = |why: &str| log::line("phone", &format!("{} was not let in: {why}", log::browser(agent)));
    match app().nets.verdict(ours) {
        Verdict::Yes => {}
        Verdict::Ask => {
            app().nets.knock(ours);
            not("nobody has said yet whether this network can be trusted");
            out.json(&json!({"t": "no", "why": "ask"}));
            out.close();
            return Ok(());
        }
        Verdict::No | Verdict::Later => {
            not("this network is not trusted");
            out.close();
            return Ok(());
        }
    }
    let mut r = Reader::new(s, out.clone(), rest);
    r.patience(Duration::from_secs(10))?;
    let p = match greet(&mut r, &out, ip) {
        Ok(Ok(p)) => p,
        e => {
            not(e.map_or("it said nothing", |e| e.err().unwrap_or("")));
            out.close();
            return Ok(());
        }
    };
    let a = app();
    let ses = Session::new(out, &p.device, hmac(&p.secret, &format!("http:{}", p.nonce))[..32].to_string(), hmac(&p.secret, &format!("cover:{}", p.nonce)));
    if !p.device.is_empty() {
        a.seen(&p.device, &p.key, Some(ip));
    }
    // The phone checks this in turn, so nobody else on the network can pose as the PC.
    let ok = json!({"h": hmac(&p.secret, &format!("pc:{}:{}", p.c, p.nonce)), "new": p.new});
    let last = || if p.key.is_empty() { a.shared_key().is_some_and(|k| k == p.secret) } else { a.key_of(&p.key).is_some_and(|k| k.1 == p.secret) };
    serve(ses, &mut r, last, ok)
}

/// Either who it is, or why it does not get in.
fn greet(r: &mut Reader, out: &Arc<Outbox>, ip: IpAddr) -> io::Result<Result<Pass, &'static str>> {
    let a = app();
    let g: &Guard = &a.guard;
    if let Some(w) = g.blocked(ip) {
        out.json(&json!({"t": "no", "why": "wait", "s": w.as_secs() + 1}));
        return Ok(Err("too many wrong attempts, it has to wait"));
    }
    let nonce = hex(&random::<16>());
    out.json(&json!({"t": "hi", "n": nonce, "v": SPOKEN, "min": OLDEST}));
    let mut why = "it gave up";
    for _ in 0..6 {
        let Some(Msg::Text(t)) = r.next()? else { return Ok(Err(why)) };
        let v: Value = serde_json::from_str(&t).unwrap_or_default();
        if let Some(who) = too_old(&v) {
            out.json(&json!({"t": "no", "why": "old", "who": who}));
            return Ok(Err(if who == "pc" { "it is newer than this version understands" } else { "its page is too old" }));
        }
        match one(a, &v, &nonce, ip, out) {
            Answer::In(p) => {
                g.ok(ip);
                return Ok(Ok(p));
            }
            // A key that is no longer on the list is no attempt to guess one.
            Answer::Gone => {
                why = "its key is not on the list any more";
                out.json(&json!({"t": "no", "why": "gone"}));
            }
            Answer::Wrong(who) => {
                std::thread::sleep(Duration::from_millis(400));
                let wait = g.fail(ip);
                a.event("wrong-key", &[&who.unwrap_or_else(|| ip.to_string())]);
                why = match v["t"].as_str() {
                    Some("ticket") => "the QR code was used or too old",
                    Some("code") => "wrong digits",
                    _ => "wrong key",
                };
                if let Some(w) = wait {
                    out.json(&json!({"t": "no", "why": "wait", "s": w.as_secs()}));
                    return Ok(Err(why));
                }
                out.json(&json!({"t": "no", "why": v["t"]}));
            }
            Answer::Nonsense => return Ok(Err("it said something else than expected")),
        }
    }
    Ok(Err(why))
}

/// Which of the two has to be updated before they understand each other.
fn too_old(v: &Value) -> Option<&'static str> {
    let speaks = v["v"].as_u64().unwrap_or(2);
    if speaks < OLDEST { Some("phone") } else if v["min"].as_u64().unwrap_or(0) > SPOKEN { Some("pc") } else { None }
}

enum Answer {
    In(Pass),
    Gone,
    /// The name of the device, if the key it did not know is one of the list.
    Wrong(Option<String>),
    Nonsense,
}

fn one(a: &App, v: &Value, nonce: &str, ip: IpAddr, out: &Outbox) -> Answer {
    let text = |k: &str| v[k].as_str().unwrap_or("").to_string();
    let (c, h) = (text("c"), text("h"));
    let hello = || Hello { name: text("name"), tablet: v["kind"] == "tablet", ip };
    let new = v["v"].as_u64().unwrap_or(2) >= 3;
    // Gives the phone a key of its own. `mix` ties the cover to something only the right phone knows, if there is such a thing.
    let give = |theirs: &(String, String), mix: &str| {
        let j: Joined = a.join(&hello());
        let (mine, secret) = theirs;
        let secret = if mix.is_empty() { secret.clone() } else { hmac(mix, secret) };
        out.json(&json!({"t": "yours", "d": j.key, "p": mine, "k": cover(j.secret.as_bytes(), &secret, &format!("{}:{mine}", text("p")))}));
        a.windows_changed();
        Answer::In(Pass { device: j.device, key: j.key, secret: j.secret, nonce: nonce.into(), c: c.clone(), new: j.new })
    };
    match v["t"].as_str() {
        Some("auth") if v["d"].is_string() => match a.key_of(&text("d")) {
            None => Answer::Gone,
            Some((device, key)) if knows(&key, nonce, &c, &h) => {
                // The same phone may hold an older key as well, from a time before it was paired again.
                if let Some(other) = v["was"]["d"].as_str().filter(|o| a.key_of(o).is_some_and(|k| knows(&k.1, nonce, &c, v["was"]["h"].as_str().unwrap_or("")))) {
                    a.merge(&device, other);
                }
                Answer::In(Pass { device, key: text("d"), secret: key, nonce: nonce.into(), c, new: false })
            }
            Some((device, _)) => Answer::Wrong(a.device(&device).map(|d| d.name)),
        },
        Some("auth") => match a.shared_key() {
            None => Answer::Gone,
            Some(key) if !knows(&key, nonce, &c, &h) => Answer::Wrong(None),
            Some(key) if new => match meet(&text("p")) {
                Some(m) => give(&m, &key),
                None => Answer::Nonsense,
            },
            // A page of an older version that is still open. It sees the new version in the answer and loads itself again.
            Some(key) => Answer::In(Pass { device: String::new(), key: String::new(), secret: key, nonce: nonce.into(), c, new: false }),
        },
        Some("ticket") => match meet(&text("p")).and_then(|m| Some((m, a.tickets.take(&text("d"), ip, |s| knows(s, nonce, &c, &h))?))) {
            Some((m, (ticket, again))) => match give(&m, &ticket) {
                Answer::In(p) => Answer::In(Pass { new: p.new || again, ..p }),
                other => other,
            },
            None => Answer::Wrong(None),
        },
        Some("code") if new => match meet(&text("p")).filter(|_| a.try_code(&text("d"))) {
            Some(m) => give(&m, ""),
            None => Answer::Wrong(None),
        },
        Some("code") => Answer::Wrong(None),
        _ => Answer::Nonsense,
    }
}
