//! Remote access: a phone reaches this PC from another network, and strangers do not.
//!
//! `hub.rs` holds the line to the introduction service, through which letters come. `post.rs` says what stands on them, `hpke.rs` how they are
//! sealed. Once a letter has proved where it comes from, `peer.rs` opens a direct connection, and from there on it is a phone like any other.
//! This file decides who may: which phones have the permission, how they get it and how they lose it. See docs/remote.md.
mod hpke;
mod hub;
mod peer;
mod post;
mod stun;

use crate::app::{app, App, VERSION};
use crate::devices::{Device, Secret};
use crate::link::{self, too_old, Out};
use crate::log;
use crate::plat;
use crate::util::{base64url, clip, hex, random, unbase64url, unhex, unix_ms, Lock};
use hpke::{Pair, Public};
use post::{Place, Ticket};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::net::SocketAddr;
use std::sync::mpsc::Sender;
use std::sync::{Condvar, Mutex, OnceLock};
use std::time::{Duration, Instant};

const DAY: u64 = 24 * 3600 * 1000;
/// Without anybody using it, remote access switches itself off after this time.
const IDLE: u64 = 30 * DAY;
/// So long an invitation from the window can be used.
const INVITE: u64 = 5 * 60 * 1000;
/// The icon on the home screen of an iPhone starts with an invitation of its own, which is used up when it is opened for the first time. Nobody at the
/// PC is asked about that one, so it does not live long, and the window tells that it was used.
const MOVE: u64 = DAY;
/// Phones that lost the permission still hear why, for a while.
const BURIED: u64 = 90 * DAY;
/// Connections at the same time, in all and for each place on a phone.
const PEERS: usize = 12;

/// The two small parts on the internet. Both addresses stand in one file at the top of the repository, and nowhere else.
#[derive(Deserialize)]
pub struct Places {
    /// The page a phone opens.
    pub door: String,
    /// The service that introduces it to its PC.
    pub signal: String,
    /// Free public servers that say from which address one is seen. Two of them, because a router that gives every partner another address is one
    /// through which hardly anybody gets.
    pub stun: Vec<String>,
}
/// None as long as one of them is missing. Then there is no remote access, and nothing on the screen speaks of it.
pub fn places() -> Option<&'static Places> {
    static P: OnceLock<Option<Places>> = OnceLock::new();
    P.get_or_init(|| {
        let text = crate::util::test_switch("COOKIMOTE_PLACES").unwrap_or_else(|| include_str!("../../remote.json").into());
        serde_json::from_str::<Places>(&text).ok().filter(|p| !p.door.is_empty() && !p.signal.is_empty())
    }).as_ref()
}

/// The permission of one place on a phone: its browser, or the icon on its home screen. An iPhone keeps the two apart.
#[derive(Clone, Serialize, Deserialize)]
pub struct Far {
    pub slot: String,
    /// The phone's public key.
    pub key: String,
    pub used: u64,
    /// The number of its last letter. An old letter that somebody kept is worth nothing.
    #[serde(default)]
    pub last: u64,
}
#[derive(Clone, Serialize, Deserialize)]
struct Gone {
    slot: String,
    key: String,
    until: u64,
}
#[derive(Clone, Serialize, Deserialize)]
struct Move {
    ticket: Secret,
    device: String,
    until: u64,
}
impl Move {
    fn ticket(&self) -> Option<Ticket> {
        Some(Ticket(unhex(self.ticket.get())?.try_into().ok()?))
    }
    fn slot(&self) -> Option<String> {
        self.ticket().map(|t| t.slot())
    }
}

/// What is kept in the settings.
#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Settings {
    pub on: bool,
    /// Why it switched itself off: "idle", or "phone" and which one.
    off: Vec<String>,
    /// The version that was told that it is no longer safe.
    unsafe_version: String,
    /// Shows the introduction service that our hub is ours.
    hub: Option<Secret>,
    pair: Option<Secret>,
    /// When it was last used.
    used: u64,
    gone: Vec<Gone>,
    moves: Vec<Move>,
}
fn public(s: &str) -> Option<Public> {
    unbase64url(s)?.try_into().ok()
}
impl Settings {
    fn pair(&self) -> Option<Pair> {
        let b = unhex(self.pair.as_ref()?.get())?;
        let (private, public) = b.split_first_chunk::<32>()?;
        Some(Pair { private: *private, public: public.try_into().ok()? })
    }
    fn hub(&self) -> Option<String> {
        self.hub.as_ref().map(|h| h.get().to_string()).filter(|h| h.len() > 20)
    }
    /// Keys that only this PC can read are the first thing that remote access needs. Without them, and after a move to another PC, all begins anew.
    pub fn repaired(mut self, devices: &mut [Device]) -> Settings {
        if self.pair().is_none() || self.hub().is_none() {
            self = Settings { off: self.off, ..Default::default() };
            devices.iter_mut().for_each(|d| d.far.clear());
        }
        let now = unix_ms();
        self.gone.retain(|g| g.until > now);
        self.moves.retain(|m| m.until > now && m.ticket().is_some());
        self
    }
    /// A phone lost its permission. When it comes once more, it hears so.
    pub fn bury(&mut self, l: &[Far]) {
        self.gone.extend(l.iter().map(|f| Gone { slot: f.slot.clone(), key: f.key.clone(), until: unix_ms() + BURIED }));
        let n = self.gone.len().saturating_sub(60);
        self.gone.drain(..n);
    }
}

/// An open invitation from the window.
struct Invite {
    ticket: Ticket,
    until: u64,
    /// The phone it is meant for, if that is on the list already.
    device: Option<String>,
    /// It was handed to that phone over its own connection. A code on the screen can be read by anybody in the room, so there the window asks.
    sure: bool,
    asked: Option<Asked>,
}
/// Somebody came with it.
struct Asked {
    who: Caller,
    v: Value,
    digits: String,
    let_in: bool,
}
/// Who wrote: under which number the introduction service knows it, through which slot it came, its key, and the number of its letter.
#[derive(Clone)]
struct Caller {
    from: String,
    slot: String,
    key: Public,
    n: u64,
}

pub enum Tell {
    /// From the introduction service. None once the line is dead.
    Heard(Option<String>),
    /// Other phones may come now.
    Slots,
    Say(String),
    Off,
}

#[derive(Default)]
struct State {
    /// To the thread that holds the line.
    hub: Option<Sender<Tell>>,
    /// Whether the line stands.
    up: bool,
    invites: Vec<Invite>,
    /// Connections, by the number under which the introduction service knows the phone.
    peers: Vec<(String, peer::Handle)>,
    /// Where the servers are that tell us our own address.
    servers: (Option<Instant>, Vec<SocketAddr>),
}
#[derive(Default)]
pub struct Remote {
    s: Mutex<State>,
    change: Condvar,
}

/// Whether a phone may (still) come this way. Asked at the last moment, when nothing can be taken back any more without cutting it off.
pub fn may(device: &str, slot: &str) -> bool {
    app().remote.is_on() && app().device(device).is_some_and(|d| d.far.iter().any(|f| f.slot == slot))
}
fn servers() -> Vec<SocketAddr> {
    let r = &app().remote;
    if r.s.get().servers.0.is_none_or(|t| t.elapsed() > Duration::from_secs(1800)) {
        let l = places().map(|p| stun::servers(&p.stun)).unwrap_or_default();
        r.s.get().servers = ((!l.is_empty()).then(Instant::now), l);
    }
    r.s.get().servers.1.clone()
}

impl Remote {
    // ---- the line ----

    pub fn is_on(&self) -> bool {
        let c = app().cfg.get();
        places().is_some() && c.remote.on && c.remote.unsafe_version != VERSION
    }
    fn until_on(&self) {
        while !self.is_on() {
            let s = self.s.get();
            let _ = self.change.wait_timeout(s, Duration::from_secs(3600));
            self.idle();
        }
    }
    /// Waits before the next attempt, unless something changes.
    fn rest(&self, d: Duration) {
        let s = self.s.get();
        let _ = self.change.wait_timeout(s, d);
    }
    fn where_to(&self) -> Option<(&'static Places, String, String)> {
        let key = app().cfg.get().remote.hub()?;
        let hub = post::hub_of(&key);
        Some((places().filter(|_| self.is_on())?, key, hub))
    }
    fn connect(&self, tx: Option<Sender<Tell>>) {
        self.s.get().hub = tx;
        // It may have been switched off while the line was being opened.
        if !self.is_on() {
            self.tell(Tell::Off);
        }
    }
    fn line(&self, up: bool) {
        if std::mem::replace(&mut self.s.get().up, up) != up {
            app().windows_changed();
        }
        self.idle();
        if up {
            servers();
        }
    }
    fn tell(&self, t: Tell) {
        if let Some(h) = &self.s.get().hub {
            let _ = h.send(t);
        }
    }
    fn slots(&self) -> Vec<String> {
        let mut v: Vec<String> = self.s.get().invites.iter().map(|i| i.ticket.slot()).collect();
        let c = app().cfg.get();
        v.extend(c.devices.iter().flat_map(|d| d.far.iter().map(|f| f.slot.clone())));
        v.extend(c.remote.moves.iter().filter_map(Move::slot));
        v.extend(c.remote.gone.iter().map(|g| g.slot.clone()));
        v
    }
    fn say(&self, to: &Caller, v: Value) {
        let (pair, hub) = {
            let c = app().cfg.get();
            (c.remote.pair(), c.remote.hub().map(|k| post::hub_of(&k)))
        };
        let (Some(pair), Some(hub), Value::Object(mut o)) = (pair, hub, v) else { return };
        o.insert("v".into(), json!(post::SPOKEN));
        if let Some(m) = (Place { hub: &hub, slot: &to.slot }).write(&pair, &to.key, to.n, &Value::Object(o)) {
            self.tell(Tell::Say(json!({"t": "letter", "to": to.from, "m": m}).to_string()));
        }
    }

    // ---- letters ----

    /// Somebody wrote. Whoever cannot show a key that we know gets no answer, and nothing else happens either.
    fn letter(&self, from: &str, slot: &str, m: &str) {
        let Some(letter) = unbase64url(m) else { return };
        let (pair, hub, known, gone, moved) = {
            let c = app().cfg.get();
            let known = c.devices.iter().find_map(|d| d.far.iter().find(|f| f.slot == slot).map(|f| (d.id.clone(), f.clone())));
            let gone = c.remote.gone.iter().find(|g| g.slot == slot).cloned();
            let moved = c.remote.moves.iter().find(|m| m.slot().as_deref() == Some(slot)).and_then(|m| Some((m.ticket()?, m.device.clone())));
            (c.remote.pair(), c.remote.hub().map(|k| post::hub_of(&k)), known, gone, moved)
        };
        let (Some(me), Some(hub)) = (pair, hub) else { return };
        let place = Place { hub: &hub, slot };
        let caller = |key: Public, v: &Value| Caller { from: from.into(), slot: slot.into(), key, n: v["n"].as_u64().unwrap_or(0) };
        if let Some((device, far)) = known {
            let Some(key) = public(&far.key) else { return };
            if let Some(v) = place.read("offer", &me, &key, None, &letter) {
                let c = caller(key, &v);
                if c.n > far.last {
                    self.offer(c, slot, &device, &v, json!({}));
                }
            } else if let Some(v) = place.read("more", &me, &key, None, &letter) {
                self.more(from, &v);
            }
        } else if let Some(key) = gone.and_then(|g| public(&g.key)) {
            if let Some(v) = place.read("offer", &me, &key, None, &letter) {
                log::line("remote", "a phone came whose permission was taken away");
                self.say(&caller(key, &v), json!({"no": "gone"}));
            }
        } else {
            // An invitation: the phone brings its key along, and shows that it holds both that and the invitation.
            let ticket = moved.as_ref().map(|m| m.0.clone()).or_else(|| self.s.get().invites.iter().find(|i| i.ticket.slot() == slot).map(|i| i.ticket.clone()));
            let (Some(ticket), Some((key, rest))) = (ticket, letter.split_first_chunk::<65>()) else { return };
            if let Some(v) = place.read("join", &me, key, Some(&ticket), rest) {
                let c = caller(*key, &v);
                match moved {
                    Some((_, device)) => self.move_in(c, &v, &device),
                    None => self.join(c, v, post::digits(&letter)),
                }
            } else if let Some(v) = place.read("more", &me, key, None, rest) {
                self.more(from, &v);
            }
        }
    }
    fn more(&self, from: &str, v: &Value) {
        let l: Vec<String> = v["also"].as_array().into_iter().flatten().filter_map(|c| c.as_str().map(String::from)).take(20).collect();
        if let Some((_, p)) = self.s.get().peers.iter().find(|p| p.0 == from) {
            p.also(l);
        }
    }
    /// Begins a direct connection for the place on a phone that has this slot. `also` goes into the answer.
    fn offer(&self, who: Caller, slot: &str, device: &str, v: &Value, also: Value) {
        let n = |v: &Value, k: &str, or: u64| v[k].as_u64().unwrap_or(or);
        // The letters have a language of their own. The conversation only matters to an app: a page comes from this PC and speaks as it does.
        let talk = &v["talk"];
        if let Some(old) = too_old(n(v, "v", 0), n(v, "min", 0), (post::OLDEST, post::SPOKEN)).or_else(|| too_old(n(talk, "v", link::SPOKEN), n(talk, "min", 0), (link::OLDEST, link::SPOKEN))) {
            log::line("remote", if old == "phone" { "a phone whose page is too old" } else { "a phone that is newer than this version understands" });
            return self.say(&who, json!({"no": "old", "who": old}));
        }
        {
            let mut c = app().cfg.get();
            let now = unix_ms();
            if let Some(f) = c.devices.iter_mut().find(|d| d.id == device).and_then(|d| {
                d.seen = now;
                d.far.iter_mut().find(|f| f.slot == slot)
            }) {
                (f.last, f.used) = (who.n, now);
            }
            c.remote.used = now;
        }
        app().save();
        let from = who.from.clone();
        let reply = Box::new(move |mut v: Value| {
            if let (Some(o), Value::Object(a)) = (v.as_object_mut().filter(|o| o.contains_key("sdp")), also.clone()) {
                o.extend(a);
            }
            app().remote.say(&who, v);
        });
        let job = peer::Job { sdp: v["sdp"].as_str().unwrap_or_default().into(), device: device.into(), slot: slot.into(), reply };
        let mut s = self.s.get();
        s.peers.retain(|p| !p.1.line.dead());
        // The same place on the same phone comes again because its old connection is dead, whether we know that already or not.
        s.peers.retain(|p| {
            if p.1.slot == slot {
                p.1.line.kill();
            }
            p.1.slot != slot
        });
        if s.peers.len() < PEERS {
            s.peers.extend(peer::start(job).map(|h| (from, h)));
        }
    }

    // ---- invitations ----

    /// Opens an invitation and shows it in the window. A phone that is connected right now gets one directly as well.
    pub fn invite(&self, device: &str) {
        let d = app().device(device).map(|d| d.id);
        let new = |sure| Invite { ticket: Ticket::new(), until: unix_ms() + INVITE, device: d.clone(), sure, asked: None };
        let (code, direct) = (new(false), new(true));
        let here = app().phones().into_iter().filter(|s| d.as_deref() == Some(s.device.as_str())).find_map(|s| Some((s.clone(), self.address(&direct.ticket)?)));
        if let Some((s, a)) = here {
            s.invite(&a);
        }
        self.s.get().invites = vec![code, direct];
        self.slots_changed();
    }
    pub fn uninvite(&self) {
        // One that was let in stays for its time: the answer may get lost, and the phone comes once more.
        self.s.get().invites.retain(|i| i.asked.as_ref().is_some_and(|a| a.let_in));
        self.slots_changed();
    }
    fn slots_changed(&self) {
        self.tell(Tell::Slots);
        app().windows_changed();
    }
    fn address(&self, t: &Ticket) -> Option<String> {
        let c = app().cfg.get();
        Some(format!("{}#i={}", places()?.door, t.text(&post::hub_of(&c.remote.hub()?), &c.remote.pair()?.public)))
    }
    fn join(&self, who: Caller, v: Value, digits: String) {
        let mut s = self.s.get();
        let Some(i) = s.invites.iter_mut().find(|i| i.ticket.slot() == who.slot) else { return };
        // Somebody else was faster, or it is too old. The same phone may come again: its page was loaded anew, or our answer got lost.
        if i.asked.as_ref().map_or(i.until < unix_ms(), |a| a.who.key != who.key) {
            drop(s);
            log::line("remote", "a phone came with an invitation that was used or too old");
            return self.say(&who, json!({"no": "used"}));
        }
        let let_in = i.sure || i.asked.as_ref().is_some_and(|a| a.let_in);
        i.asked = Some(Asked { who: who.clone(), v: v.clone(), digits, let_in });
        drop(s);
        if let_in {
            return self.admit(&who.slot);
        }
        self.say(&who, json!({"wait": true}));
        app().windows_changed();
        plat::notify("far-asks", &[&name_in(&v)]);
    }
    /// The answer to "is this your phone?".
    pub fn allow(&self, yes: bool) {
        let slot = {
            let mut s = self.s.get();
            let Some(i) = s.invites.iter_mut().find(|i| i.asked.as_ref().is_some_and(|a| !a.let_in)) else { return };
            let (slot, a) = (i.ticket.slot(), i.asked.as_mut().expect("asked"));
            a.let_in = yes;
            if !yes {
                let who = a.who.clone();
                s.invites.clear();
                drop(s);
                log::line("remote", "somebody at the PC did not let a phone in");
                self.say(&who, json!({"no": "refused"}));
                return self.slots_changed();
            }
            slot
        };
        self.admit(&slot);
    }
    /// Gives the phone its permission and answers its letter.
    fn admit(&self, slot: &str) {
        let Some((who, v, device)) = self.s.get().invites.iter().find(|i| i.ticket.slot() == slot).and_then(|i| i.asked.as_ref().map(|a| (a.who.clone(), a.v.clone(), i.device.clone()))) else { return };
        // One that is not on the list yet gets its place and its name there now.
        let known = self.holder(&who.key);
        let id = known.clone().or(device.filter(|d| app().device(d).is_some()));
        let new = id.is_none();
        let id = id.unwrap_or_else(|| app().add(&name_in(&v), v["tablet"] == true));
        self.settle(who, &v, &id, new);
        if known.is_none() {
            app().event("far-new", &[&app().device(&id).map(|d| d.name).unwrap_or_default()]);
        }
    }
    /// Which phone has this key already.
    fn holder(&self, key: &Public) -> Option<String> {
        let k = base64url(key);
        app().cfg.get().devices.iter().find(|d| d.far.iter().any(|f| f.key == k)).map(|d| d.id.clone())
    }
    /// Keeps the key of a phone, under a slot of its own, and connects it.
    fn settle(&self, who: Caller, v: &Value, device: &str, new: bool) {
        let slot = {
            let key = base64url(&who.key);
            let mut c = app().cfg.get();
            let Some(d) = c.devices.iter_mut().find(|d| d.id == device) else { return };
            match d.far.iter().find(|x| x.key == key) {
                Some(x) => x.slot.clone(),
                None => {
                    let slot = base64url(&random::<16>());
                    d.far.push(Far { slot: slot.clone(), key, used: unix_ms(), last: 0 });
                    // The one that was not used for the longest time gives way.
                    d.far.sort_by_key(|x| std::cmp::Reverse(x.used));
                    d.far.truncate(6);
                    slot
                }
            }
        };
        app().save();
        self.slots_changed();
        self.offer(who, &slot, device, v, json!({"slot": slot, "new": new}));
    }
    /// The icon on the home screen of a phone that is let in already, or the same phone at a new address of the page.
    fn move_in(&self, who: Caller, v: &Value, device: &str) {
        app().cfg.get().remote.moves.retain(|m| m.slot().as_deref() != Some(&who.slot));
        self.settle(who, v, device, false);
        app().event("far-icon", &[&app().device(device).map(|d| d.name).unwrap_or_default()]);
    }
    /// An address that carries the permission of this phone to another place on it, once.
    pub fn moving(&self, device: &str) -> Option<String> {
        let t = Ticket::new();
        {
            let mut c = app().cfg.get();
            let now = unix_ms();
            c.remote.moves.retain(|m| m.until > now);
            // An icon may have been made with an earlier one and not been opened yet. So the last few of each phone count.
            let mut n = c.remote.moves.iter().filter(|m| m.device == device).count();
            c.remote.moves.retain(|m| {
                let old = m.device == device && n > 3;
                n -= old as usize;
                !old
            });
            c.remote.moves.push(Move { ticket: Secret::new(hex(&t.0)), device: device.into(), until: now + MOVE });
        }
        app().save();
        self.tell(Tell::Slots);
        self.address(&t).and_then(|a| a.split_once('#').map(|a| a.1.to_string()))
    }

    // ---- on and off ----

    pub fn switch(&self, on: bool) {
        {
            let mut c = app().cfg.get();
            let r = &mut c.remote;
            if on && (r.pair().is_none() || r.hub().is_none()) {
                let Some(p) = Pair::new() else { return };
                r.pair = Some(Secret::new(hex(&p.private) + &hex(&p.public)));
                r.hub = Some(Secret::new(base64url(&random::<32>())));
            }
            r.on = on;
            r.off.clear();
            if on {
                r.used = unix_ms();
            }
        }
        app().save();
        if !on {
            self.cut();
        }
        self.change.notify_all();
        app().windows_changed();
    }
    /// Switched off from a phone that has the permission: another one may be lost or stolen.
    pub fn switch_off(&self, by: &str) {
        app().cfg.get().remote.off = vec!["phone".into(), by.into()];
        self.stop("far-off", &[by]);
    }
    fn stop(&self, id: &str, args: &[&str]) {
        app().cfg.get().remote.on = false;
        app().save();
        self.cut();
        app().event(id, args);
    }
    /// Everybody who came this way has to go, and nobody new gets in.
    fn cut(&self) {
        for s in app().phones().iter().filter(|s| s.road() != crate::link::Road::Home) {
            s.out.json(&json!({"t": "no", "why": "faroff"}));
            s.out.close();
        }
        let mut s = self.s.get();
        s.invites.clear();
        s.up = false;
        drop(s);
        self.tell(Tell::Off);
    }
    fn unsafe_now(&self) {
        app().cfg.get().remote.unsafe_version = VERSION.into();
        app().save();
        self.cut();
        app().event("far-unsafe", &[]);
    }
    /// Whether nobody has used it for so long that it switches itself off.
    fn idle(&self) {
        let long = {
            let mut c = app().cfg.get();
            let long = c.remote.on && c.remote.used + IDLE < unix_ms();
            if long {
                c.remote.off = vec!["idle".into()];
            }
            long
        };
        if long {
            self.stop("far-idle", &[]);
        }
    }
    /// Takes the permission from one phone. It stays on the list and works at home as before.
    pub fn take_back(&self, device: &str) {
        {
            let _turn = app().turn();
            let mut c = app().cfg.get();
            let Some(l) = c.devices.iter_mut().find(|d| d.id == device).map(|d| std::mem::take(&mut d.far)) else { return };
            c.remote.bury(&l);
            c.remote.moves.retain(|m| m.device != device);
        }
        app().save();
        for s in app().phones().iter().filter(|s| s.device == device && s.road() != crate::link::Road::Home) {
            s.out.json(&json!({"t": "no", "why": "gone"}));
            s.out.close();
        }
        self.slots_changed();
    }

    // ---- what the window shows ----

    /// What stands in the QR code of the open invitation.
    #[cfg(not(windows))]
    pub fn code(&self) -> Option<String> {
        let t = self.s.get().invites.iter().find(|i| !i.sure).map(|i| i.ticket.clone())?;
        self.address(&t)
    }

    pub fn state(&self) -> Value {
        if places().is_none() {
            return Value::Null;
        }
        let (on, off, old) = {
            let c = app().cfg.get();
            (c.remote.on, c.remote.off.clone(), c.remote.unsafe_version == VERSION)
        };
        let s = self.s.get();
        let now = unix_ms();
        let open = s.invites.iter().find(|i| !i.sure && i.asked.is_none() && i.until > now).map(|i| (i.ticket.clone(), i.device.clone(), i.until - now));
        let sent = s.invites.iter().any(|i| i.sure && i.device.is_some());
        let ask = s.invites.iter().filter_map(|i| i.asked.as_ref()).find(|a| !a.let_in).map(|a| json!({"name": name_in(&a.v), "tablet": a.v["tablet"] == true, "n": a.digits}));
        let up = s.up;
        drop(s);
        let invite = open.and_then(|(t, d, left)| Some(json!({"qr": crate::pcui::qr(&self.address(&t)?), "id": d, "left": left / 1000, "sent": sent})));
        json!({"on": on && !old, "up": up, "off": off, "old": old, "invite": invite, "ask": ask})
    }
}

/// What a phone calls itself.
fn name_in(v: &Value) -> String {
    clip(v["name"].as_str().unwrap_or("").trim(), crate::devices::MAX_NAME).to_string()
}

impl App {
    /// The phones with the permission, as one of them sees them.
    pub fn far_list(&self, me: &str) -> Value {
        let here = self.phones();
        self.cfg.get().devices.iter().filter(|d| !d.far.is_empty()).map(|d| json!({"id": d.id, "name": d.name, "tablet": d.tablet, "me": d.id == me, "on": here.iter().any(|s| s.device == d.id), "seen": d.seen})).collect()
    }
}

/// Starts the thread that holds the line. It sleeps until remote access is switched on.
pub fn start() -> std::io::Result<()> {
    if places().is_none() {
        return Ok(());
    }
    str0m::crypto::from_feature_flags().install_process_default();
    crate::util::forever("hub", 512, hub::run)
}
