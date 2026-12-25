//! The clipboard, one way or the other, and only when somebody asks for it on the phone. Nothing of it is kept or noted down: what comes goes
//! straight to the clipboard of Windows, what leaves is read at that very moment.
use crate::app::app;
use crate::asks::{Answer, Ask};
use crate::session::Session;
use crate::{keys, plat};
use serde_json::json;
use std::sync::Arc;
use std::time::Duration;

/// More than this would make a phone or the program that pastes it freeze. In bytes.
pub const TEXT: usize = 1 << 20;
pub const PICTURE: usize = 20 << 20;

pub enum Content {
    Text(String),
    /// As a PNG.
    Picture(Vec<u8>),
    /// Copied in the Explorer. They take the other way, as files.
    Files,
    Nothing,
}

/// What the phone gets: a letter that says what it is, and the thing itself. A password manager marks what it copies as secret. Then only "s"
/// is sent, until the phone asks again with `sure`.
pub fn answer(to: &Session, sure: bool) -> Vec<u8> {
    let (what, secret) = plat::clip_read();
    let out = |kind: u8, b: &[u8], most: usize| if b.len() > most { format!("b{}", b.len()).into_bytes() } else { [&[kind], b].concat() };
    let r = match &what {
        Content::Nothing => b"n".to_vec(),
        Content::Files => b"f".to_vec(),
        _ if secret && !sure => b"s".to_vec(),
        Content::Text(t) => out(b't', t.as_bytes(), TEXT),
        Content::Picture(p) => out(b'i', p, PICTURE),
    };
    if matches!(r[0], b't' | b'i') {
        app().event("clip-out", &[&to.name()]);
    }
    r
}

/// Puts on the clipboard what a phone sent, and pastes it where the caret is if `paste` says so.
pub fn put(from: &Session, kind: &str, body: Vec<u8>, paste: bool) -> Result<(), &'static str> {
    let picture = kind == "i";
    if body.len() > if picture { PICTURE } else { TEXT } {
        return Err("big");
    }
    let what = if picture { Content::Picture(body) } else { Content::Text(String::from_utf8(body).map_err(|_| "failed")?) };
    if !plat::clip_write(&what) {
        return Err("failed");
    }
    app().event("clip-in", &[&from.name()]);
    if paste {
        // The program in front hears of the change first.
        std::thread::sleep(Duration::from_millis(60));
        plat::keys(&keys::tap("c", "v"));
    }
    Ok(())
}

pub fn receive(from: &Arc<Session>, a: Ask) -> Answer {
    let Some(size) = a.size else { return Answer::no(411, "") };
    if size > PICTURE as u64 {
        return Answer::no(413, "big");
    }
    let mut body = vec![0; size as usize];
    if a.body.read_exact(&mut body).is_err() {
        return Answer::no(500, "failed");
    }
    match put(from, a.q("k"), body, a.q("paste") == "1") {
        Ok(()) => Answer::json(200, json!({})),
        Err(why) => Answer::no(if why == "big" { 413 } else { 500 }, why),
    }
}
