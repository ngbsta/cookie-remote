//! What is playing and how loud the PC is. Windows is asked only while a phone is connected.
use crate::app::app;
use crate::plat;
use crate::session::Session;
use crate::util::Lock;
use serde_json::{json, Value};
use std::collections::VecDeque;
use std::sync::{Arc, Condvar, Mutex};
use std::time::{Duration, Instant};

#[derive(Debug, Clone, PartialEq)]
pub enum Cmd {
    Toggle,
    Next,
    Prev,
    Seek(i64),
    Skip(i64),
    Source(String),
    Shuffle(bool),
    Repeat(u8),
    Rate(f64),
    Volume(u8),
    Mute,
    /// The phone wants to know where the sound can go.
    Outputs,
    Output(String),
}

#[derive(Clone, Default, PartialEq, Debug)]
pub struct Now {
    /// Every program that is playing or paused: id and readable name.
    pub sources: Vec<(String, String)>,
    pub src: String,
    pub app: String,
    pub title: String,
    pub artist: String,
    pub album: String,
    pub playing: bool,
    pub pos: i64,
    pub dur: i64,
    pub rate: f64,
    pub can_seek: bool,
    pub can_next: bool,
    pub can_prev: bool,
    pub can_rate: bool,
    pub shuffle: Option<bool>,
    pub repeat: Option<u8>,
    /// Changes when the cover does; empty when there is none.
    pub art: String,
}

#[derive(Clone, Default, PartialEq, Debug)]
pub struct Volume {
    pub level: u8,
    pub mute: bool,
    pub device: String,
}

pub type Art = Arc<(&'static str, Vec<u8>)>;

#[derive(Default)]
struct Queue {
    cmds: VecDeque<Cmd>,
    hello: bool,
}

#[derive(Default)]
pub struct Media {
    q: Mutex<Queue>,
    cv: Condvar,
    art: Mutex<Option<(String, Art)>>,
    last: Mutex<(Option<Now>, Option<Volume>)>,
}

impl Media {
    pub fn send(&self, c: Cmd) {
        let mut q = self.q.get();
        // While a finger drags the volume, only its latest place matters.
        if matches!((&c, q.cmds.back()), (Cmd::Volume(_), Some(Cmd::Volume(_)))) {
            q.cmds.pop_back();
        }
        if q.cmds.len() < 50 {
            q.cmds.push_back(c);
        }
        self.cv.notify_one();
    }
    pub fn hello(&self, _: &Session) {
        self.q.get().hello = true;
        self.cv.notify_one();
    }
    pub fn wake(&self) {
        self.cv.notify_one();
    }
    pub fn art(&self, v: &str) -> Option<Art> {
        self.art.get().as_ref().filter(|a| a.0 == v).map(|a| a.1.clone())
    }
    pub fn set_art(&self, v: String, kind: &'static str, data: Vec<u8>) {
        *self.art.get() = Some((v, Arc::new((kind, data))));
    }

    /// Runs for the life of the program on its own thread.
    pub fn run(&self) {
        let mut player: Option<plat::Player> = None;
        let mut fast = Instant::now();
        let mut said: Option<(Now, Instant)> = None;
        let mut told = Instant::now();
        let mut silent = false;
        loop {
            let (cmds, hello) = {
                let mut q = self.q.get();
                while app().sessions.get().is_empty() {
                    q.cmds.clear();
                    said = None;
                    *self.last.get() = (None, None);
                    q = self.cv.wait(q).unwrap_or_else(|e| e.into_inner());
                }
                if q.cmds.is_empty() && !q.hello {
                    let t = if fast > Instant::now() { 220 } else { 900 };
                    q = self.cv.wait_timeout(q, Duration::from_millis(t)).unwrap_or_else(|e| e.into_inner()).0;
                }
                (std::mem::take(&mut q.cmds), std::mem::take(&mut q.hello))
            };
            let p = player.get_or_insert_with(plat::Player::new);
            for c in cmds {
                fast = Instant::now() + Duration::from_millis(2500);
                if matches!(c, Cmd::Outputs | Cmd::Output(_)) {
                    if matches!(c, Cmd::Output(_)) && !p.command(&c) {
                        app().phones_json(&json!({"t": "outbad"}));
                    } else if c == Cmd::Outputs {
                        let (list, cur) = p.outputs();
                        app().phones_json(&json!({"t": "outs", "l": list, "cur": cur}));
                    }
                    continue;
                }
                if !p.command(&c) {
                    // Nobody to talk to: press the media key a keyboard would have.
                    let k = match c {
                        Cmd::Toggle => "play",
                        Cmd::Next => "next",
                        Cmd::Prev => "prev",
                        Cmd::Mute => "mute",
                        Cmd::Skip(ms) if ms < 0 => "left",
                        Cmd::Skip(_) => "right",
                        _ => continue,
                    };
                    plat::keys(&crate::keys::tap("", k));
                }
            }
            let v = p.volume();
            let n = p.now();
            let (old_n, old_v) = std::mem::replace(&mut *self.last.get(), (n.clone(), v.clone()));
            if v != old_v || hello {
                app().phones_json(&match &v {
                    Some(v) => json!({"t": "vol", "v": v.level, "m": v.mute, "d": v.device}),
                    None => json!({"t": "vol", "v": Value::Null}),
                });
                let none = v.is_some_and(|v| v.device.is_empty());
                if std::mem::replace(&mut silent, none) != none && none {
                    app().event("no-sound", &[]);
                }
            }
            let at = Instant::now();
            let news = match (&n, &said) {
                (None, None) => old_n.is_some(),
                (Some(n), Some((s, t))) => {
                    let run = if s.playing { (at.duration_since(*t).as_millis() as f64 * s.rate) as i64 } else { 0 };
                    let same = Now { pos: 0, ..n.clone() } == Now { pos: 0, ..s.clone() };
                    !same || (n.pos - s.pos - run).abs() > 1200
                }
                _ => true,
            };
            if news || hello || at.duration_since(told) > Duration::from_secs(15) {
                told = at;
                app().phones_json(&now_json(n.as_ref()));
                said = n.map(|n| (n, at));
            }
        }
    }
}

fn now_json(n: Option<&Now>) -> Value {
    let Some(n) = n else { return json!({"t": "now", "on": false}) };
    json!({
        "t": "now", "on": true, "src": n.src, "list": n.sources.iter().map(|(i, a)| json!([i, a])).collect::<Vec<_>>(),
        "app": n.app, "title": n.title, "by": n.artist, "album": n.album, "play": n.playing, "pos": n.pos, "dur": n.dur, "rate": n.rate,
        "seek": n.can_seek, "next": n.can_next, "prev": n.can_prev, "rates": n.can_rate, "mix": n.shuffle, "loop": n.repeat, "art": n.art,
    })
}
