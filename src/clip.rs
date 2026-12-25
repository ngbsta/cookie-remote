//! The clipboard, one way or the other, and only when somebody asks for it on the phone. Nothing of it is kept or noted down: what comes goes
//! straight to the clipboard of Windows, what leaves is read at that very moment.
use crate::app::app;
use crate::files::refuse;
use crate::local::{reply, Request};
use crate::session::{self, Session};
use crate::{keys, plat};
use serde_json::json;
use std::io::{self, Read};
use std::net::TcpStream;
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

/// The same over the home network.
pub fn receive(mut s: TcpStream, first: Vec<u8>, q: &Request) -> io::Result<()> {
    let Some(from) = session::by_token(q.q("s")) else { return refuse(s, 403, "") };
    let Ok(size) = q.h("content-length").parse::<usize>() else { return refuse(s, 411, "") };
    if size > PICTURE {
        return refuse(s, 413, "big");
    }
    s.set_read_timeout(Some(Duration::from_secs(30)))?;
    let mut body = first;
    body.truncate(size);
    let have = body.len();
    body.resize(size, 0);
    s.read_exact(&mut body[have..])?;
    match put(&from, q.q("k"), body, q.q("paste") == "1") {
        Ok(()) => reply(&mut s, 200, "application/json", b"{}", "", true),
        Err(why) => reply(&mut s, if why == "big" { 413 } else { 500 }, "application/json", json!({"why": why}).to_string().as_bytes(), "", true),
    }
}
