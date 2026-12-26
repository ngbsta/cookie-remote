//! The line to the introduction service. All that comes through it are letters that are opened
//! elsewhere, plus the one word that this version is no longer safe.
use super::Tell;
use crate::app::{app, VERSION};
use crate::log;
use crate::plat::{self, Wire};
use serde_json::{json, Value};
use std::sync::mpsc::{self, RecvTimeoutError};
use std::time::{Duration, Instant};

/// So often it is asked whether anybody is still there. A router forgets a quiet line, and a PC that slept would not notice.
const PING: Duration = Duration::from_secs(240);
const ANSWER: Duration = Duration::from_secs(12);

/// Why one round came to its end.
enum End {
    /// It was said that this version is not safe any more.
    Off,
    /// It stood for a while, or never.
    Lost(bool),
}

pub fn run() {
    let mut tries = 0;
    loop {
        app().remote.until_on();
        match round() {
            End::Off => tries = 0,
            End::Lost(stood) => {
                if stood {
                    log::line("remote", "the line to the introduction service broke");
                }
                tries = if stood { 0 } else { tries + 1 };
                app().remote.line(false);
                // 2, 4, 8 … seconds, at most five minutes, and not all PCs of the world at the same moment.
                let wait = 2000u64 << tries.min(7);
                app().remote.rest(Duration::from_millis(wait.min(300_000) + u64::from(crate::util::random::<1>()[0]) * 8));
            }
        }
    }
}

fn round() -> End {
    let r = &app().remote;
    let Some((places, key, hub)) = r.where_to() else { return End::Off };
    let (tx, rx) = mpsc::channel();
    let wire = match Wire::open(&places.signal, &format!("/1/{hub}"), &key, tx.clone()) {
        Ok(w) => w,
        Err(e) => {
            log::line("remote", &format!("no line to the introduction service: {}", log::fault(&e)));
            return End::Lost(false);
        }
    };
    r.connect(Some(tx));
    let hello = || wire.send(&json!({"t": "hello", "ver": VERSION, "slots": app().remote.slots()}).to_string());
    hello();
    let (t0, mut stood) = (Instant::now(), false);
    let mut net = plat::addresses();
    let (mut asked, mut due): (Option<Instant>, Instant) = (Some(t0), t0 + PING);
    // How often the slots were told and how often the service has said that it knows them, and who waits for that.
    let (mut said, mut known, mut waiting) = (1u64, 0u64, Vec::new());
    let end = loop {
        let now = Instant::now();
        if asked.is_some_and(|t| now > t + ANSWER) {
            break End::Lost(stood);
        }
        // Another network, or a long sleep: the old line may be dead without a sign.
        if now >= due || plat::addresses() != net {
            net = plat::addresses();
            if asked.is_none() {
                wire.send("ping");
                asked = Some(now);
            }
            due = now + PING;
        }
        match rx.recv_timeout(Duration::from_secs(5)) {
            Ok(Tell::Heard(Some(t))) => {
                asked = None;
                if t == "pong" {
                    continue;
                }
                let v: Value = serde_json::from_str(&t).unwrap_or_default();
                let text = |k: &str| v[k].as_str().unwrap_or("");
                match text("t") {
                    "hello" => {
                        known += 1;
                        waiting.retain(|(n, w): &(u64, mpsc::Sender<()>)| {
                            let wait = *n > known;
                            if !wait {
                                let _ = w.send(());
                            }
                            wait
                        });
                        if !std::mem::replace(&mut stood, true) {
                            log::line("remote", "the line to the introduction service stands");
                            r.line(true);
                        }
                    }
                    "letter" => r.letter(text("from"), text("slot"), text("m")),
                    "unsafe" => {
                        r.unsafe_now();
                        break End::Off;
                    }
                    _ => {}
                }
            }
            Ok(Tell::Heard(None)) => break if r.is_on() { End::Lost(stood) } else { End::Off },
            Ok(Tell::Slots(w)) => {
                hello();
                said += 1;
                waiting.extend(w.map(|w| (said, w)));
            }
            Ok(Tell::Say(s)) => {
                wire.send(&s);
            }
            Ok(Tell::Off) => break End::Off,
            Err(RecvTimeoutError::Timeout) => {}
            Err(RecvTimeoutError::Disconnected) => break End::Off,
        }
    };
    r.connect(None);
    end
}
