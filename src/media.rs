//! What is playing and how loud the PC is. Nobody is asked about it unless a phone is connected.
//!
//! The players themselves are the business of `plat::Desk`. Here it is decided which of them the phone controls, and what the phones are told.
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
    /// The player somebody chose on a phone.
    Source(String),
    Shuffle(bool),
    Repeat(u8),
    Rate(f64),
    Subs(Pick),
    Lang(Pick),
    Full,
    Volume(u8),
    Mute,
    /// The phone wants to know where the sound can go, and which programs make some.
    Outputs,
    Output(String),
    Program(String, u8),
    ProgramMute(String),
}

impl Cmd {
    /// For the log.
    fn name(&self) -> &'static str {
        match self {
            Cmd::Toggle => "play or pause",
            Cmd::Next => "next",
            Cmd::Prev => "previous",
            Cmd::Seek(_) => "going to a place",
            Cmd::Skip(_) => "some seconds on or back",
            Cmd::Shuffle(_) => "shuffle",
            Cmd::Repeat(_) => "repeat",
            Cmd::Rate(_) => "speed",
            Cmd::Subs(_) => "subtitles",
            Cmd::Lang(_) => "language",
            Cmd::Full => "full screen",
            _ => "sound",
        }
    }
}

/// Which subtitles, or which language.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Pick {
    Switch,
    Next,
    Off,
    At(usize),
}
impl Pick {
    pub fn read(s: &str) -> Option<Pick> {
        Some(match s {
            "t" => Pick::Switch,
            "n" => Pick::Next,
            "-1" => Pick::Off,
            _ => Pick::At(s.parse().ok().filter(|n| *n < 200)?),
        })
    }
}

/// Subtitles or spoken languages, as far as a player lets them be chosen.
#[derive(Clone, Default, PartialEq, Debug)]
#[cfg_attr(not(windows), allow(dead_code))]
pub enum Tracks {
    #[default]
    None,
    /// On and off, no more.
    Switch,
    /// One after the other, without a word about which ones there are. `off`: they can be switched off as well.
    Step { off: bool },
    List { names: Vec<String>, at: Option<usize>, off: bool },
}
impl Tracks {
    fn json(&self) -> Value {
        match self {
            Tracks::None => Value::Null,
            Tracks::Switch => json!({"off": true}),
            Tracks::Step { off } => json!({"step": true, "off": off}),
            Tracks::List { names, at, off } => json!({"l": names, "i": at.map_or(-1, |i| i as i64), "off": off}),
        }
    }
}

/// A program that has something loaded, as far as it takes to choose between several.
#[derive(Clone, Default, PartialEq, Debug)]
pub struct Seen {
    pub id: String,
    pub app: String,
    pub title: String,
    pub playing: bool,
    /// How many windows lie on top of its own: 0 is the one in front.
    pub depth: usize,
    /// It is the one Windows itself would send a media key to.
    pub first: bool,
}

/// Everything about the one that is being controlled. What a player cannot do stays empty, and the phone shows no button for it.
#[derive(Clone, Default, PartialEq, Debug)]
pub struct Show {
    pub title: String,
    pub artist: String,
    pub album: String,
    pub playing: bool,
    pub pos: i64,
    pub dur: i64,
    pub rate: f64,
    pub can_seek: bool,
    /// It goes ten seconds on or back by itself, without being told a place.
    pub can_skip: bool,
    pub can_next: bool,
    pub can_prev: bool,
    pub can_rate: bool,
    pub shuffle: Option<bool>,
    pub repeat: Option<u8>,
    pub subs: Tracks,
    pub langs: Tracks,
    pub full: bool,
    /// Changes when the cover does; empty when there is none.
    pub art: String,
    /// A setting of the player that would make more possible. The phone says so once.
    pub hint: &'static str,
}

#[derive(Clone, Default, PartialEq, Debug)]
pub struct Volume {
    pub level: u8,
    pub mute: bool,
    pub device: String,
}

/// One program in Windows' own mixer.
#[derive(Clone, Default, PartialEq, Debug)]
pub struct Program {
    pub id: String,
    pub name: String,
    pub level: u8,
    pub mute: bool,
}

/// Which player the phone controls: the one that somebody chose, for as long as it is there. Otherwise the one that plays,
/// of several the one in front, and if none does the one that played last.
#[derive(Default)]
pub struct Choice {
    pick: Option<String>,
    last: Option<String>,
}
impl Choice {
    pub fn pick(&mut self, id: String) {
        self.pick = Some(id);
    }
    pub fn of<'a>(&mut self, l: &'a [Seen]) -> Option<&'a Seen> {
        let find = |id: &Option<String>| id.as_ref().and_then(|id| l.iter().find(|s| s.id == *id));
        let picked = find(&self.pick);
        if picked.is_none() {
            self.pick = None;
        }
        let s = picked
            .or_else(|| l.iter().filter(|s| s.playing).min_by_key(|s| (s.depth, self.last.as_ref() != Some(&s.id))))
            .or_else(|| find(&self.last))
            .or_else(|| l.iter().min_by_key(|s| (!s.first, s.depth)))?;
        if s.playing || self.last.is_none() {
            self.last = Some(s.id.clone());
        }
        Some(s)
    }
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
}

/// What the phones know.
#[derive(Clone, PartialEq, Debug)]
enum Told {
    /// Nothing is on. True if a browser is in front: its keys for subtitles and full screen work even so.
    Idle(bool),
    On { id: String, app: String, list: Vec<(String, String, String)>, show: Show },
}

impl Media {
    pub fn send(&self, c: Cmd) {
        let mut q = self.q.get();
        // While a finger drags a volume, only its latest place matters.
        let same = match (&c, q.cmds.back()) {
            (Cmd::Volume(_), Some(Cmd::Volume(_))) => true,
            (Cmd::Program(a, _), Some(Cmd::Program(b, _))) => a == b,
            _ => false,
        };
        if same {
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
        let mut desk: Option<plat::Desk> = None;
        let mut choice = Choice::default();
        let mut fast = Instant::now();
        let mut said: Option<(Told, Instant)> = None;
        let mut vol: Option<Volume> = None;
        let mut silent = false;
        loop {
            let (cmds, hello) = {
                let mut q = self.q.get();
                while app().sessions.get().is_empty() {
                    q.cmds.clear();
                    (said, vol, desk) = (None, None, None);
                    q = self.cv.wait(q).unwrap_or_else(|e| e.into_inner());
                }
                if q.cmds.is_empty() && !q.hello {
                    let t = if fast > Instant::now() { 220 } else { 900 };
                    q = self.cv.wait_timeout(q, Duration::from_millis(t)).unwrap_or_else(|e| e.into_inner()).0;
                }
                (std::mem::take(&mut q.cmds), std::mem::take(&mut q.hello))
            };
            let d = desk.get_or_insert_with(plat::Desk::new);
            for c in cmds {
                fast = Instant::now() + Duration::from_millis(2500);
                match c {
                    Cmd::Source(id) => choice.pick(id),
                    Cmd::Outputs => app().phones_json(&outs(d)),
                    Cmd::Output(_) => {
                        if !d.sound(&c) {
                            app().phones_json(&json!({"t": "outbad"}));
                        }
                    }
                    Cmd::Volume(_) | Cmd::Mute | Cmd::Program(..) | Cmd::ProgramMute(_) => {
                        d.sound(&c);
                    }
                    _ => {
                        let l = d.look();
                        match (choice.of(&l), said.as_ref().map(|s| &s.0)) {
                            // What the phone shows is what it speaks to. If that has just closed, its button is not meant for another one.
                            (Some(s), Some(Told::On { id, .. })) if s.id == *id => {
                                if !d.act(id, &c) {
                                    crate::log::line("player", &format!("{}: {} did not work", d.called(id), c.name()));
                                }
                            }
                            (None, _) => nobody(d, &c),
                            _ => {}
                        }
                    }
                }
            }
            let v = d.volume();
            if v != vol || hello {
                app().phones_json(&match &v {
                    Some(v) => json!({"t": "vol", "v": v.level, "m": v.mute, "d": v.device}),
                    None => json!({"t": "vol", "v": Value::Null}),
                });
                let none = v.as_ref().is_some_and(|v| v.device.is_empty());
                if std::mem::replace(&mut silent, none) != none && none {
                    app().event("no-sound", &[]);
                }
                vol = v;
            }
            let l = d.look();
            let now = choice.of(&l).and_then(|s| {
                let list = l.iter().map(|s| (s.id.clone(), s.app.clone(), s.title.clone())).collect();
                Some(Told::On { id: s.id.clone(), app: s.app.clone(), list, show: d.show(&s.id)? })
            });
            let now = now.unwrap_or_else(|| Told::Idle(d.web()));
            let at = Instant::now();
            let news = said.as_ref().is_none_or(|(old, t)| match (&now, old) {
                (Told::On { show: n, .. }, Told::On { show: o, .. }) => {
                    let run = if o.playing { (at.duration_since(*t).as_millis() as f64 * o.rate) as i64 } else { 0 };
                    let mut same = now.clone();
                    if let Told::On { show, .. } = &mut same {
                        show.pos = o.pos;
                    }
                    same != *old || (n.pos - o.pos - run).abs() > 1200
                }
                _ => now != *old,
            });
            if news || hello || said.as_ref().is_some_and(|s| at.duration_since(s.1) > Duration::from_secs(15)) {
                app().phones_json(&now.json());
                said = Some((now, at));
            }
        }
    }
}

/// Nothing is on. The media key a keyboard would have can still wake up a player that has only just been opened; in a browser that is in
/// front its own keys work. Anything else would end up in a window that has nothing to do with it.
fn nobody(d: &mut plat::Desk, c: &Cmd) {
    let k = match c {
        Cmd::Toggle => "play",
        Cmd::Next => "next",
        Cmd::Prev => "prev",
        Cmd::Subs(_) | Cmd::Full | Cmd::Skip(_) => {
            d.web_key(c);
            return;
        }
        _ => return,
    };
    plat::keys(&crate::keys::tap("", k));
}

fn outs(d: &mut plat::Desk) -> Value {
    let (list, cur) = d.outputs();
    let apps: Vec<Value> = d.programs().into_iter().map(|p| json!([p.id, p.name, p.level, p.mute])).collect();
    json!({"t": "outs", "l": list, "cur": cur, "apps": apps})
}

impl Told {
    fn json(&self) -> Value {
        let Told::On { id, app, list, show: s } = self else { return json!({"t": "now", "on": false, "web": *self == Told::Idle(true)}) };
        json!({
            "t": "now", "on": true, "src": id, "list": list, "app": app, "title": s.title, "by": s.artist, "album": s.album, "play": s.playing, "pos": s.pos, "dur": s.dur, "rate": s.rate,
            "seek": s.can_seek, "skip": s.can_skip, "next": s.can_next, "prev": s.can_prev, "rates": s.can_rate, "mix": s.shuffle, "loop": s.repeat,
            "subs": s.subs.json(), "langs": s.langs.json(), "full": s.full, "art": s.art, "hint": s.hint,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn one(id: &str, playing: bool, depth: usize) -> Seen {
        Seen { id: id.into(), playing, depth, ..Default::default() }
    }
    fn is(c: &mut Choice, l: &[Seen]) -> String {
        c.of(l).map(|s| s.id.clone()).unwrap_or_default()
    }
    #[test]
    fn which_one() {
        let mut c = Choice::default();
        assert_eq!(is(&mut c, &[]), "");
        // Nothing plays: the one Windows would take, then the one that is further in front.
        let first = Seen { first: true, ..one("spotify", false, 9) };
        assert_eq!(is(&mut Choice::default(), &[one("chrome", false, 1), first.clone()]), "spotify");
        assert_eq!(is(&mut Choice::default(), &[one("chrome", false, 3), one("vlc", false, 2)]), "vlc");
        // The one that plays, of several the one in front.
        assert_eq!(is(&mut c, &[one("chrome", false, 0), one("vlc", true, 4)]), "vlc");
        assert_eq!(is(&mut c, &[one("chrome", true, 0), one("vlc", true, 4)]), "chrome");
        assert_eq!(is(&mut c, &[one("chrome", true, 5), one("vlc", true, 4)]), "vlc");
        // Paused: the last one that played stays.
        assert_eq!(is(&mut c, &[one("chrome", false, 0), one("vlc", false, 4)]), "vlc");
        // Of two without a window the one it was.
        assert_eq!(is(&mut c, &[one("a", true, 99), one("vlc", true, 99)]), "vlc");
    }
    #[test]
    fn chosen_by_hand() {
        let mut c = Choice::default();
        let l = [one("chrome", true, 0), one("vlc", false, 4)];
        assert_eq!(is(&mut c, &l), "chrome");
        c.pick("vlc".into());
        assert_eq!((is(&mut c, &l), is(&mut c, &l)), ("vlc".into(), "vlc".into()));
        // Until it is closed. When it comes back it was not chosen any more.
        assert_eq!(is(&mut c, &l[..1]), "chrome");
        assert_eq!(is(&mut c, &l), "chrome");
        c.pick("nobody".into());
        assert_eq!(is(&mut c, &l), "chrome");
    }
    #[test]
    fn what_a_phone_can_say() {
        assert_eq!([Pick::read("t"), Pick::read("n"), Pick::read("-1"), Pick::read("3"), Pick::read("-2"), Pick::read("999"), Pick::read("")], [Some(Pick::Switch), Some(Pick::Next), Some(Pick::Off), Some(Pick::At(3)), None, None, None]);
        assert_eq!(Tracks::List { names: vec!["a".into()], at: None, off: true }.json(), json!({"l": ["a"], "i": -1, "off": true}));
        assert_eq!(Tracks::None.json(), Value::Null);
    }
}
