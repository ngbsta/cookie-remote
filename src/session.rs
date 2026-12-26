//! One connected phone: its messages become input on the PC, whatever way they came.
use crate::app::app;
use crate::config::{clean_favs, Fav};
use crate::geom::Aim;
use crate::link::{self, In, Msg, Out, Road};
use crate::media::{Cmd, Pick};
use crate::touch::touch;
use crate::util::{clip, cover, hex, random, same, Lock};
use crate::{keys, log, plat, power, send, stream};
use serde_json::{json, Value};
use std::io;
use std::net::IpAddr;
use std::sync::atomic::{AtomicU32, AtomicU64, AtomicU8, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

pub struct Session {
    pub id: u64,
    pub out: Arc<dyn Out>,
    /// Its place on the list of devices. Empty for a page of an older version, which still comes with the key that all phones shared.
    pub device: String,
    /// Lets this phone fetch covers and send files over plain HTTP requests. Dies with the connection.
    pub token: String,
    /// Known to both ends and never sent: covers what nobody else on the network may read. Empty where everything is encrypted anyway.
    cover: String,
    road: AtomicU8,
    /// Where it speaks from.
    at: Mutex<Option<IpAddr>>,
    /// When it did something on this PC last.
    used: AtomicU64,
    /// It came with the invitation for an icon and has not said yet that it is one: the slot it came through. Until then nothing it says counts.
    icon: Mutex<Option<String>>,
    pub ms: AtomicU32,
    pub mon: AtomicUsize,
    held: Mutex<Vec<char>>,
    /// The window of an administrator that this phone tried to use last.
    barred: Mutex<Option<u64>>,
    since: Instant,
    /// What it was told last about the lock screen, see `shut`.
    shut: Mutex<&'static str>,
    pub view: stream::View,
}

/// Whose request this is. Who has been put out is nobody any more, however long the end of the connection takes. And a token is only good at the
/// address of the phone that got it: at home it goes over plain HTTP, and somebody else may have heard it.
pub fn by_token(t: &str, ip: IpAddr) -> Option<Arc<Session>> {
    app().sessions.get().iter().find(|s| same(&s.token, t)).filter(|s| !s.out.dead() && s.at() == Some(ip)).cloned()
}

struct Leave(Arc<Session>);
impl Drop for Leave {
    fn drop(&mut self) {
        let s = &self.0;
        s.release();
        stream::stop(s);
        s.out.kill();
        app().sessions.get().retain(|x| x.id != s.id);
        app().media.wake();
        log::line("phone", &format!("{} is gone after {} s, last {} ms there and back", log::who(&s.device), s.since.elapsed().as_secs(), s.ms.load(Ordering::Relaxed)));
        app().event("phone-off", &[&s.name()]);
    }
}

/// From the moment on in which a phone has proved who it is until it is gone. `last` is asked once more, under the lock under which keys
/// are taken back, whether it may still come in; `ok` is what the way it came has to say in the greeting.
pub fn serve(ses: Arc<Session>, r: &mut dyn In, last: impl FnOnce() -> bool, ok: Value) -> io::Result<()> {
    let _leave = Leave(ses.clone());
    if !app().welcome(&ses, last, ok) {
        ses.dismiss("gone");
        return Ok(());
    }
    {
        let mut c = app().cfg.get();
        if !std::mem::replace(&mut c.paired, true) {
            drop(c);
            app().save();
        }
    }
    log::line("phone", &format!("{} is in, {}", log::who(&ses.device), ses.road().name()));
    app().event(if ses.road() == Road::Far { "phone-far" } else { "phone-on" }, &[&ses.name()]);
    app().media.hello();
    ses.shut();
    send::first(&ses.device);
    // The phone speaks every second. Silence means nothing may stay pressed.
    r.patience(Duration::from_millis(3000))?;
    let mut quiet = 0;
    let mut out: Option<Instant> = None;
    loop {
        // Who has been put out has a moment to hear why. It cannot stay by going on talking.
        if ses.out.dead() && out.get_or_insert_with(Instant::now).elapsed() > Duration::from_secs(2) {
            return Ok(());
        }
        match r.next() {
            Ok(Some(Msg::Text(t))) => {
                quiet = 0;
                ses.handle(&t);
            }
            Ok(Some(_)) => quiet = 0,
            Ok(None) => return Ok(()),
            Err(e) if link::quiet(&e) => {
                ses.release();
                quiet += 1;
                if quiet > 7 || ses.out.dead() {
                    return Ok(());
                }
            }
            Err(_) => return Ok(()),
        }
    }
}

fn nums<const N: usize>(s: &str) -> Option<[f64; N]> {
    let mut o = [0.0; N];
    let mut i = s.split(',');
    for x in o.iter_mut() {
        *x = i.next()?.trim().parse::<f64>().ok().filter(|v| v.is_finite())?;
    }
    Some(o)
}

impl Session {
    /// It may no longer be here: it hears why, and then the connection ends.
    pub fn dismiss(&self, why: &str) {
        self.out.json(&json!({"t": "no", "why": why}));
        self.out.close();
    }
    pub fn new(out: Arc<dyn Out>, device: &str, token: String, cover: String) -> Arc<Session> {
        Arc::new(Session { id: app().id(), out, device: device.into(), token, cover, road: AtomicU8::new(0), icon: Mutex::default(), at: Mutex::default(), used: AtomicU64::new(0), ms: AtomicU32::new(0), mon: AtomicUsize::new(0), held: Mutex::default(), barred: Mutex::default(), since: Instant::now(), shut: Mutex::default(), view: Default::default() })
    }
    /// What it is called right now: names can change while it is connected.
    pub fn name(&self) -> String {
        app().device(&self.device).map_or_else(|| "Phone".into(), |d| d.name)
    }
    pub fn road(&self) -> Road {
        [Road::Home, Road::Near, Road::Far][self.road.load(Ordering::Relaxed) as usize]
    }
    pub fn untried(&self, slot: Option<String>) {
        *self.icon.get() = slot;
    }
    pub fn is_untried(&self) -> bool {
        self.icon.get().is_some()
    }
    /// True if that is something new.
    pub fn set_road(&self, r: Road) -> bool {
        self.road.swap(r as u8, Ordering::Relaxed) != r as u8
    }
    /// Taken off the list while something of it was still on its way.
    pub fn removed(&self) -> bool {
        self.out.dead() && app().device(&self.device).is_none()
    }
    pub fn at(&self) -> Option<IpAddr> {
        *self.at.get()
    }
    pub fn set_at(&self, a: Option<IpAddr>) {
        *self.at.get() = a;
    }
    /// Whether it came past the web server, with a page that is not from here.
    pub fn apart(&self) -> bool {
        self.cover.is_empty()
    }
    pub fn used(&self) -> u64 {
        self.used.load(Ordering::Relaxed)
    }
    /// Something only this phone may read, and the number that belongs to it. Where everything is encrypted it goes as it is, without a number.
    pub fn covered(&self, what: &str, about: &str) -> (String, String) {
        if self.cover.is_empty() {
            return (what.into(), String::new());
        }
        let n = hex(&random::<12>());
        (cover(what.as_bytes(), &self.cover, &format!("{about}:{n}")), n)
    }
    /// Hands this phone an invitation to the page that works everywhere: "https://…#i=" and what only it may read.
    pub fn invite(&self, address: &str) {
        let Some((page, text)) = address.split_once("#i=") else { return };
        let (i, n) = self.covered(text, "invite");
        self.out.json(&json!({"t": "invite", "u": page, "n": n, "i": i}));
    }
    /// Number of the monitor this phone looks at and points on: the one it chose, or the main one if that is gone.
    pub fn screen(&self) -> usize {
        Some(self.mon.load(Ordering::Relaxed)).filter(|i| *i < plat::monitors().len()).unwrap_or(0)
    }
    fn monitor(&self) -> Option<plat::Monitor> {
        plat::monitors().get(self.screen()).cloned()
    }
    /// Let go of anything this phone may be holding.
    pub fn release(&self) {
        let held = std::mem::take(&mut *self.held.get());
        for b in held {
            plat::button(b, false);
        }
        touch().release(self.id);
    }
    fn button(&self, b: char, down: bool) {
        let mut h = self.held.get();
        if down == h.contains(&b) {
            return;
        }
        if down {
            h.push(b);
        } else {
            h.retain(|x| *x != b);
        }
        plat::button(b, down);
    }
    fn handle(&self, t: &str) {
        // It has to go: whatever it still says, before it has noticed or because it does not want to, does not count.
        if self.out.dead() {
            return;
        }
        let Some(op) = t.chars().next() else { return };
        if self.is_untried() && !matches!(op, 'p' | '{') {
            return;
        }
        let a = &t[op.len_utf8()..];
        if !matches!(op, 'p' | 'f' | '{') {
            self.used.store(crate::util::unix_ms(), Ordering::Relaxed);
        }
        match op {
            'm' => {
                if let Some([x, y]) = nums(a) {
                    plat::move_by(x.clamp(-4000.0, 4000.0), y.clamp(-4000.0, 4000.0));
                }
            }
            'a' => {
                if let (Some([x, y]), Some(m)) = (nums(a), self.monitor()) {
                    let p = m.at(x, y);
                    plat::move_to(p.0, p.1);
                }
            }
            'w' => {
                if let Some([y, x]) = nums(a) {
                    plat::wheel(y.clamp(-2400.0, 2400.0) as i32, x.clamp(-2400.0, 2400.0) as i32);
                }
            }
            'c' => {
                if let Some(b) = a.chars().next().filter(|b| "lrm".contains(*b)) {
                    self.button(b, false);
                    plat::button(b, true);
                    plat::button(b, false);
                    self.barred(Aim::Pointer);
                }
            }
            'b' => {
                let mut c = a.chars();
                if let (Some(b), Some(d)) = (c.next().filter(|b| "lrm".contains(*b)), c.next()) {
                    self.button(b, d == '1');
                    self.barred(Aim::Pointer);
                }
            }
            'T' => {
                let Some(m) = self.monitor() else { return };
                let ev: Vec<(char, u8, i32, i32)> = a
                    .split(';')
                    .take(10)
                    .filter_map(|e| {
                        let k = e.chars().next()?;
                        let [s, x, y] = nums(&e[k.len_utf8()..])?;
                        let p = m.at(x, y);
                        Some((k, s.clamp(0.0, 9.0) as u8, p.0, p.1))
                    })
                    .collect();
                touch().apply(self.id, &ev);
                if let Some(e) = ev.iter().find(|e| e.0 == 'd') {
                    self.barred(Aim::At(e.2, e.3));
                }
            }
            'k' => {
                // The media keys go to the player the phone shows, not to the one Windows would choose.
                match a.split_once(',') {
                    Some(("", "play")) => app().media.send(Cmd::Toggle),
                    Some(("", "next")) => app().media.send(Cmd::Next),
                    Some(("", "prev")) => app().media.send(Cmd::Prev),
                    Some((m, k)) => {
                        plat::keys(&keys::tap(m, k));
                        self.barred(Aim::Keys);
                    }
                    None => {}
                }
            }
            't' => {
                plat::text(a);
                self.barred(Aim::Keys);
            }
            'r' => {
                // An address bar may have completed what was typed; one more character makes it drop its suggestion first.
                if let Some((n, s)) = a.split_once(',') {
                    let n = n.parse::<usize>().unwrap_or(0).min(2000);
                    if n > 0 {
                        plat::text("x");
                        plat::keys(&[(8, true), (8, false)].repeat(n + 1));
                    }
                    plat::text(s);
                    self.barred(Aim::Keys);
                }
            }
            'p' => {
                self.out.text(t);
                if let Some(ms) = a.split_once(',').and_then(|x| x.1.parse::<u32>().ok()) {
                    self.ms.store(ms, Ordering::Relaxed);
                }
            }
            'f' => stream::seen(self, a.parse().unwrap_or(0)),
            'V' => match a {
                "m" => app().media.send(Cmd::Mute),
                _ => {
                    if let Some([v]) = nums(a) {
                        app().media.send(Cmd::Volume(v.clamp(0.0, 100.0) as u8));
                    }
                }
            },
            'P' => {
                let (c, x) = a.split_once(',').unwrap_or((a, ""));
                let n = x.parse::<f64>().unwrap_or(0.0);
                app().media.send(match c {
                    "play" => Cmd::Toggle,
                    "next" => Cmd::Next,
                    "prev" => Cmd::Prev,
                    "seek" => Cmd::Seek(n.max(0.0) as i64),
                    "skip" => Cmd::Skip(n as i64),
                    "src" => Cmd::Source(x.to_string()),
                    "outs" => Cmd::Outputs,
                    "out" => Cmd::Output(x.to_string()),
                    "mix" => Cmd::Shuffle(x == "1"),
                    "loop" => Cmd::Repeat(n.clamp(0.0, 2.0) as u8),
                    "rate" => Cmd::Rate(n.clamp(0.25, 4.0)),
                    "full" => Cmd::Full,
                    "sub" | "lang" => match Pick::read(x) {
                        Some(p) if c == "sub" => Cmd::Subs(p),
                        Some(p) => Cmd::Lang(p),
                        None => return,
                    },
                    // The volume of one program: how loud, and which.
                    "app" => match x.split_once(',') {
                        Some(("m", id)) => Cmd::ProgramMute(id.into()),
                        Some((v, id)) => Cmd::Program(id.into(), v.parse::<f64>().ok().filter(|v| v.is_finite()).unwrap_or(0.0).clamp(0.0, 100.0) as u8),
                        None => return,
                    },
                    _ => return,
                });
            }
            '{' => {
                if let Ok(v) = serde_json::from_str::<Value>(t) {
                    self.command(&v);
                }
            }
            _ => {}
        }
    }
    /// The open windows, the one in front first.
    fn windows(&self) {
        // The numbers Windows gives them are larger than what JavaScript can count.
        let l: Vec<Value> = plat::windows().into_iter().map(|w| json!({"i": w.id.to_string(), "app": w.app, "title": w.title, "min": w.small, "admin": w.admin, "front": w.front})).collect();
        self.out.json(&json!({"t": "wins", "l": l}));
    }
    /// Windows quietly drops what is meant for a program that runs as administrator. The phone hears of it, once for every such window.
    fn barred(&self, aim: Aim) {
        self.shut();
        let id = plat::barred(aim);
        let old = std::mem::replace(&mut *self.barred.get(), id);
        if id.is_some() && id != old {
            self.out.json(&json!({"t": "barred"}));
        }
    }
    /// While the lock screen or the question for an administrator's permission is there, Windows takes nothing from any program. The phone hears of it once.
    pub fn shut(&self) {
        let now = plat::shut();
        if std::mem::replace(&mut *self.shut.get(), now) != now {
            self.out.json(&json!({"t": "shut", "v": now}));
        }
    }
    fn command(&self, v: &Value) {
        let text = |k: &str| v[k].as_str().unwrap_or("");
        if self.is_untried() {
            if text("t") != "agent" {
                return;
            }
            let slot = self.icon.get().clone().unwrap_or_default();
            if !app().remote.tried(&slot, v["home"] == true) {
                return self.dismiss("gone");
            }
            self.untried(None);
        }
        match text("t") {
            "mon" => {
                self.release();
                self.mon.store(v["i"].as_u64().unwrap_or(0) as usize, Ordering::Relaxed);
                stream::refresh(self);
            }
            "view" => stream::configure(self, v),
            "open" => {
                let f = app().cfg.get().favs.get(v["i"].as_u64().unwrap_or(99) as usize).cloned();
                if let Some(f) = f {
                    let ok = plat::open(&f.url);
                    app().event(if ok { "opened" } else { "open-failed" }, &[&f.name]);
                    self.out.json(&json!({"t": "opened", "ok": ok, "name": f.name}));
                }
            }
            "lang" => app().speak(text("v")),
            "skin" => app().wear(text("v")),
            "name" => app().rename(&self.device, text("v")),
            "favs" => {
                if let Ok(l) = serde_json::from_value::<Vec<Fav>>(v["l"].clone()) {
                    let l = clean_favs(l);
                    app().cfg.get().favs = l.clone();
                    app().save();
                    app().tell_phones(|| json!({"t": "favs", "l": app().cfg.get().favs}));
                }
            }
            "link" => {
                let u = text("u").trim();
                let web = ["http://", "https://"].iter().any(|p| u.len() > p.len() && u.get(..p.len()).is_some_and(|x| x.eq_ignore_ascii_case(p)));
                let ok = web && u.len() < 4000 && plat::open(u);
                app().event(if ok { "link" } else { "open-failed" }, &[clip(u.split('/').nth(2).unwrap_or(u), 60), &self.name()]);
                self.out.json(&json!({"t": "opened", "ok": ok, "name": ""}));
            }
            // The list of paired devices, also on a phone: another one may be lost or stolen.
            "devs" | "remove" if app().device(&self.device).is_some() => {
                if text("t") == "remove" {
                    app().forget(text("id"));
                }
                self.out.json(&json!({"t": "devs", "l": app().device_list(), "me": self.device}));
            }
            // It uses the address in this network, and wants to go on where it works from everywhere.
            "wider" if self.road() == Road::Home => app().remote.hand(self),
            "home" if self.road() != Road::Home => self.out.json(&json!({"t": "home", "k": app().home_key(&self.device)})),
            "move" if self.road() != Road::Home => self.out.json(&json!({"t": "move", "i": app().remote.moving(&self.device, true)})),
            "icon" if self.road() != Road::Home => self.out.json(&json!({"t": "icon", "i": app().remote.moving(&self.device, false)})),
            // What the phone says about itself, and what went wrong on it, also while there was no connection.
            "agent" => log::line("phone", &format!("{} is {}{}", log::who(&self.device), log::browser(text("v")), if v["home"] == true { ", from its home screen" } else { "" })),
            "oops" => {
                for x in v["l"].as_array().into_iter().flatten().take(12) {
                    log::line("phone", &format!("{}, {} s ago: {}", log::who(&self.device), x[0].as_u64().unwrap_or(0), log::harmless(x[1].as_str().unwrap_or(""))));
                }
            }
            // About something the PC has for it: "got", "back" (not now after all) or "no".
            "file" => send::said(self, text("id"), text("do")),
            "power" => power::ask(text("do"), v["min"].as_u64().unwrap_or(60)),
            "wins" => self.windows(),
            "win" => {
                let ok = plat::window(v["i"].as_str().and_then(|i| i.parse().ok()).unwrap_or(0), text("do"));
                if !ok {
                    log::line("window", &format!("{} did not work: Windows said no, or it is gone", log::one_of(text("do"), &["front", "min", "close", "move"])));
                }
                self.out.json(&json!({"t": "win", "ok": ok, "do": text("do")}));
                self.windows();
            }
            _ => {}
        }
    }
}
