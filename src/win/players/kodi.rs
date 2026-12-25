//! Kodi: answers questions in JSON on a port of this PC, unless somebody has switched that off in its settings.
use super::*;
use crate::media::{Pick, Tracks};
use crate::plat::desk::fills;
use crate::title;
use serde_json::{json, Value};
use std::io::{Read, Write};
use std::net::{Ipv4Addr, SocketAddr, TcpStream};

pub static CARDS: &[Card] = &[Card { name: "Kodi", exes: &["kodi"], meet: Some(|| Box::new(Kodi { line: None, rest: Vec::new(), n: 0, id: 0, rate: 1.0, pos: 0, dur: 0, aim: None, shut: false })), ..CARD }];

struct Kodi {
    line: Option<TcpStream>,
    rest: Vec<u8>,
    n: u64,
    /// The number of the player inside it that is busy: one for films, one for music.
    id: i64,
    rate: f64,
    pos: i64,
    dur: i64,
    aim: Option<Aim>,
    /// It is open, but nobody answers at its port.
    shut: bool,
}

/// Where it was sent. While it is still busy with one jump it drops the next, so it is told again until it is there.
struct Aim {
    to: i64,
    since: Instant,
    told: Instant,
}

/// Cuts the first whole JSON value off a stream. Kodi puts one straight after the other, news in between.
fn first(b: &mut Vec<u8>) -> Option<Value> {
    let mut s = serde_json::Deserializer::from_slice(b).into_iter::<Value>();
    let v = s.next()?.ok()?;
    let n = s.byte_offset();
    b.drain(..n);
    Some(v)
}

impl Kodi {
    fn ask(&mut self, method: &str, params: Value) -> Option<Value> {
        let r = self.talk(method, params);
        if r.is_none() {
            self.line = None;
            self.rest.clear();
        }
        r
    }
    fn talk(&mut self, method: &str, params: Value) -> Option<Value> {
        if self.line.is_none() {
            let s = TcpStream::connect_timeout(&SocketAddr::from((Ipv4Addr::LOCALHOST, 9090)), Duration::from_millis(250));
            self.shut = s.is_err();
            let s = s.ok()?;
            s.set_read_timeout(Some(Duration::from_millis(300))).ok()?;
            s.set_write_timeout(Some(Duration::from_millis(300))).ok()?;
            self.line = Some(s);
        }
        self.n += 1;
        let line = self.line.as_mut()?;
        line.write_all(json!({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}).to_string().as_bytes()).ok()?;
        let end = Instant::now() + Duration::from_millis(600);
        let mut b = [0u8; 8192];
        while Instant::now() < end && self.rest.len() < 1 << 20 {
            while let Some(mut v) = first(&mut self.rest) {
                if v["id"] == self.n {
                    return Some(v["result"].take());
                }
            }
            match line.read(&mut b) {
                Ok(n) if n > 0 => self.rest.extend_from_slice(&b[..n]),
                _ => return None,
            }
        }
        None
    }
}
impl Kodi {
    fn jump(&mut self, to: i64) -> bool {
        if self.dur <= 0 {
            return false;
        }
        let to = to.clamp(0, self.dur);
        self.aim = Some(Aim { to, since: Instant::now(), told: Instant::now() });
        self.pos = to;
        self.seek(to)
    }
    fn seek(&mut self, to: i64) -> bool {
        self.ask("Player.Seek", json!({"playerid": self.id, "value": {"time": at(to)}})).is_some()
    }
    /// Looks after the last jump: is it there?
    fn arrive(&mut self) {
        let Some(a) = &mut self.aim else { return };
        let (to, gone) = (a.to, a.since.elapsed());
        if gone > Duration::from_secs(4) || (to - 2500..to + gone.as_millis() as i64 + 2500).contains(&self.pos) {
            self.aim = None;
            return;
        }
        self.pos = to;
        if a.told.elapsed() > Duration::from_millis(500) {
            a.told = Instant::now();
            self.seek(to);
        }
    }
}
fn ms(v: &Value) -> i64 {
    let n = |k: &str| v[k].as_i64().unwrap_or(0);
    ((n("hours") * 60 + n("minutes")) * 60 + n("seconds")) * 1000 + n("milliseconds")
}
fn at(ms: i64) -> Value {
    json!({"hours": ms / 3_600_000, "minutes": ms / 60_000 % 60, "seconds": ms / 1000 % 60, "milliseconds": ms % 1000})
}
/// Every track: the code of its language, and what else it is called. The phone knows what the languages are called in its own.
fn tracks(all: &Value, now: &Value, off: Option<bool>) -> Tracks {
    let s = |t: &Value, k: &str| t[k].as_str().unwrap_or("").to_string();
    let names: Vec<String> = all.as_array().into_iter().flatten().map(|t| format!("{}\t{}", s(t, "language"), s(t, "name"))).collect();
    let at = now["index"].as_u64().map(|i| i as usize).filter(|i| *i < names.len());
    if names.is_empty() || (off.is_none() && names.len() < 2) { Tracks::None } else { Tracks::List { names, at: at.filter(|_| off != Some(false)), off: off.is_some() } }
}

impl Talk for Kodi {
    fn look(&mut self, _: &Win) -> Look {
        let Some(l) = self.ask("Player.GetActivePlayers", json!({})) else {
            // It may well be playing, but all that is left is what every player gets.
            return if self.shut { Look::On(Show { title: "Kodi".into(), playing: true, rate: 1.0, hint: "kodi", ..Default::default() }) } else { Look::Quiet };
        };
        let Some(id) = l[0]["playerid"].as_i64() else { return Look::Nothing };
        self.id = id;
        let film = l[0]["type"] != "audio";
        let Some(p) = self.ask("Player.GetProperties", json!({"playerid": id, "properties": ["time", "totaltime", "speed", "canseek", "subtitles", "currentsubtitle", "subtitleenabled", "audiostreams", "currentaudiostream", "shuffled", "repeat"]})) else { return Look::Quiet };
        let Some(i) = self.ask("Player.GetItem", json!({"playerid": id, "properties": ["title", "file", "artist", "album", "showtitle", "season", "episode", "year"]})).map(|mut i| i["item"].take()) else { return Look::Quiet };
        let s = |k: &str| i[k].as_str().unwrap_or("").to_string();
        let (name, show, year) = (s("title"), s("showtitle"), i["year"].as_i64().unwrap_or(0));
        let title = match (name.is_empty(), show.is_empty()) {
            (false, false) => format!("{show} S{:02}E{:02} {name}", i["season"].as_i64().unwrap_or(0).max(0), i["episode"].as_i64().unwrap_or(0).max(0)),
            (false, true) if film && year > 1900 => format!("{name} ({year})"),
            (false, true) => name,
            _ => title::shown(&Some(s("file")).filter(|f| !f.is_empty()).unwrap_or(s("label"))),
        };
        let speed = p["speed"].as_f64().unwrap_or(0.0);
        (self.pos, self.dur) = (ms(&p["time"]), ms(&p["totaltime"]));
        self.arrive();
        let dur = self.dur;
        Look::On(Show {
            title, artist: i["artist"][0].as_str().unwrap_or("").into(), album: s("album"), playing: speed != 0.0, pos: self.pos, dur, rate: if speed > 0.0 { self.rate } else { 1.0 },
            can_seek: p["canseek"] == true && dur > 0, can_next: true, can_prev: true, can_rate: film, shuffle: (!film).then(|| p["shuffled"] == true),
            repeat: (!film).then(|| match p["repeat"].as_str() { Some("one") => 1, Some("all") => 2, _ => 0 }),
            subs: tracks(&p["subtitles"], &p["currentsubtitle"], Some(p["subtitleenabled"] == true)), langs: tracks(&p["audiostreams"], &p["currentaudiostream"], None), full: film, ..Default::default()
        })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        let id = self.id;
        let sub = |x: Value, on: bool| json!({"playerid": id, "subtitle": x, "enable": on});
        let (m, p) = match c {
            Cmd::Toggle => ("Player.PlayPause", json!({"playerid": id})),
            Cmd::Next => ("Player.GoTo", json!({"playerid": id, "to": "next"})),
            Cmd::Prev => ("Player.GoTo", json!({"playerid": id, "to": "previous"})),
            Cmd::Seek(to) => return self.jump(*to),
            // Several touches in a row add up, whether it has followed the first yet or not.
            Cmd::Skip(d) => return self.jump(self.aim.as_ref().map_or(self.pos, |a| a.to) + d),
            Cmd::Rate(r) => {
                // It knows two kinds of speed: this is the one with sound, in steps of a tenth.
                let (from, to) = (self.rate, r.clamp(0.8, 1.5));
                self.rate = to;
                let up = to > from;
                for _ in 0..((to - from).abs() * 10.0).round() as i32 {
                    self.ask("Player.SetTempo", json!({"playerid": id, "tempo": if up { "increment" } else { "decrement" }}));
                }
                return true;
            }
            Cmd::Shuffle(on) => ("Player.SetShuffle", json!({"playerid": id, "shuffle": on})),
            Cmd::Repeat(n) => {
                let to = ["off", "one", "all"][(*n).min(2) as usize];
                ("Player.SetRepeat", json!({"playerid": id, "repeat": to}))
            }
            Cmd::Subs(Pick::Switch) => {
                let on = self.ask("Player.GetProperties", json!({"playerid": id, "properties": ["subtitleenabled"]})).is_some_and(|p| p["subtitleenabled"] == true);
                ("Player.SetSubtitle", json!({"playerid": id, "subtitle": if on { "off" } else { "on" }}))
            }
            Cmd::Subs(Pick::Next) => ("Player.SetSubtitle", sub(json!("next"), true)),
            Cmd::Subs(Pick::Off) => ("Player.SetSubtitle", json!({"playerid": id, "subtitle": "off"})),
            Cmd::Subs(Pick::At(i)) => ("Player.SetSubtitle", sub(json!(i), true)),
            Cmd::Lang(Pick::At(i)) => {
                if self.ask("Player.SetAudioStream", json!({"playerid": id, "stream": i})).is_some_and(|r| r == "OK") {
                    return true;
                }
                // For a film that was opened from outside it refuses that, but not to go on to the next one.
                let Some(p) = self.ask("Player.GetProperties", json!({"playerid": id, "properties": ["audiostreams", "currentaudiostream"]})) else { return false };
                let (n, at) = (p["audiostreams"].as_array().map_or(0, |l| l.len()), p["currentaudiostream"]["index"].as_u64().unwrap_or(0) as usize);
                for _ in 0..(*i + n).saturating_sub(at) % n.max(1) {
                    self.ask("Input.ExecuteAction", json!({"action": "audionextlanguage"}));
                }
                return n > 0;
            }
            Cmd::Lang(_) => ("Input.ExecuteAction", json!({"action": "audionextlanguage"})),
            Cmd::Full => {
                // It has two kinds: its window fills the screen, and in the window the film instead of the menus. Both are meant here.
                let film = self.ask("GUI.GetProperties", json!({"properties": ["fullscreen"]})).is_some_and(|p| p["fullscreen"] == true);
                let window = fills(w.hwnd());
                if !film {
                    self.ask("GUI.SetFullscreen", json!({"fullscreen": true}));
                }
                if window && !film {
                    return true;
                }
                ("Input.ExecuteAction", json!({"action": "togglefullscreen"}))
            }
            _ => return false,
        };
        self.ask(m, p).is_some()
    }
}
