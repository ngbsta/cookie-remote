//! What a phone asks for beside the conversation: pictures, the themes, files, the clipboard, the page itself. The same answers whatever way it came:
//! over the home network a question is an HTTP request (local/), from elsewhere it comes through a channel of its own (remote/peer.rs).
use crate::app::app;
use crate::session::Session;
use crate::{clip, files, pages, send};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::io::Read;
use std::sync::Arc;

pub struct Ask<'a> {
    /// The phone, once it has proved who it is.
    pub from: Option<Arc<Session>>,
    /// Whether it hands something in, how much, and where to read it.
    pub post: bool,
    pub size: Option<u64>,
    pub body: &'a mut dyn Read,
    pub path: &'a str,
    pub query: &'a HashMap<String, String>,
}
impl Ask<'_> {
    pub fn q(&self, k: &str) -> &str {
        self.query.get(k).map(String::as_str).unwrap_or("")
    }
}

/// How long the phone may keep an answer.
pub enum Keep {
    Never,
    Minutes,
    /// What stands under this path never changes: the build is part of its address.
    Forever,
}
pub struct Answer {
    /// As in HTTP.
    pub code: u16,
    pub kind: &'static str,
    pub body: Vec<u8>,
    pub keep: Keep,
}
impl Answer {
    pub fn json(code: u16, v: Value) -> Answer {
        Answer { code, kind: "application/json", body: v.to_string().into_bytes(), keep: Keep::Never }
    }
    pub fn no(code: u16, why: &str) -> Answer {
        Answer::json(code, json!({"why": why}))
    }
}

/// None if there is nothing under this path.
pub fn answer(a: Ask) -> Option<Answer> {
    let known = |a: Ask, f: fn(&Arc<Session>, Ask) -> Answer| match a.from.clone() {
        Some(s) => f(&s, a),
        None => Answer::no(403, ""),
    };
    Some(match (a.post, a.path) {
        (true, "/up") => known(a, files::receive),
        (true, "/clip") => known(a, clip::receive),
        (false, "/clip") => known(a, |s, a| Answer { code: 200, kind: "application/octet-stream", body: clip::answer(s, a.q("sure") == "1"), keep: Keep::Never }),
        (false, "/get") => known(a, send::piece),
        (false, "/thumb") => known(a, send::thumb),
        (false, "/art") => {
            a.from.as_ref()?;
            let art = app().media.art(a.q("v"))?;
            Answer { code: 200, kind: art.0, body: art.1.clone(), keep: Keep::Minutes }
        }
        (false, p) => {
            let (kind, body) = pages::theme(p.strip_prefix("/theme/")?)?;
            Answer { code: 200, kind, body, keep: Keep::Forever }
        }
        _ => return None,
    })
}
