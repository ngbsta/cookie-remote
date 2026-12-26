//! The way over the internet: a phone reaches this PC from wherever it is, and strangers do not.
//!
//! `hub.rs` holds the line to the introduction service, through which letters come. `post.rs` says what stands on them, `hpke.rs` how they are
//! sealed. Once a letter has proved where it comes from, `peer.rs` opens a direct connection, and from there on it is a phone like any other.
//! At home it is the same way, only that nothing leaves the house then. `code.rs` lets a phone in that has nothing but the six digits.
//! This file decides who may: which phones are let in, from where, how they get there and how they lose it. See docs/remote.md.
mod code;
mod curve;
mod hpke;
mod hub;
mod peer;
mod post;
mod stun;

use crate::app::{app, VERSION};
use crate::devices::{Device, Secret};
use crate::link::{self, too_old, Out, Road};
use crate::log;
use crate::plat;
use crate::session::Session;
use crate::util::{base64url, clip, hex, random, unbase64url, unhex, unix_ms, Lock};
pub use code::show as show_code;
use hpke::{Pair, Public};
use post::{Place, Ticket};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::net::{IpAddr, SocketAddr};
use std::sync::mpsc::Sender;
use std::sync::{Condvar, Mutex, OnceLock};
use std::time::{Duration, Instant};

const DAY: u64 = 24 * 3600 * 1000;
/// So long an invitation can be used.
const INVITE: u64 = 5 * 60 * 1000;
/// A code that has been on the screen for this long gives way to a new one. The old one still counts for whoever has just scanned it.
const FRESH: u64 = 3 * 60 * 1000;
/// The icon on the home screen of an iPhone starts with an invitation of its own, which is used up when it is opened for the first time. Nobody is asked about that one, so it does not
/// live long, only an icon can use it, and the window tells that it was used. The address of the page always carries one, and it is replaced by a new one after half of that time.
const MOVE: u64 = DAY;
/// Whoever comes with one that is used up or too old hears so for this long.
const SPENT: u64 = 30 * DAY;
/// Phones that were taken off the list still hear why, for a while.
const BURIED: u64 = 90 * DAY;
/// An invitation that the six digits have brought. The phone comes with it right away.
const CODE: u64 = 2 * 60 * 1000;
/// So long the window asks whether a phone that was taken off the list may come back.
const BEG: Duration = Duration::from_secs(150);
/// How long it has to wait before it may ask once more, if nobody answered: longer each time, and at most a day.
const BEG_AGAIN: [u64; 6] = [30_000, 2 * 60_000, 10 * 60_000, 3600_000, 6 * 3600_000, DAY];
/// Connections at the same time, in all and for each place on a phone.
const PEERS: usize = 12;
/// Places on one phone.
const PLACES: usize = 6;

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
/// None as long as one of them is missing. Then there is only the address at home, and nothing on the screen speaks of another way.
pub fn places() -> Option<&'static Places> {
    static P: OnceLock<Option<Places>> = OnceLock::new();
    P.get_or_init(|| {
        let text = crate::util::test_switch("COOKIMOTE_PLACES").unwrap_or_else(|| include_str!("../../remote.json").into());
        serde_json::from_str::<Places>(&text).ok().filter(|p| !p.door.is_empty() && !p.signal.is_empty())
    }).as_ref()
}

/// One place on a phone that comes through the page: its browser, or the icon on its home screen. An iPhone keeps the two apart.
#[derive(Clone, Serialize, Deserialize)]
pub struct Far {
    pub slot: String,
    /// The phone's public key.
    pub key: String,
    pub used: u64,
    /// The number of its last letter. An old letter that somebody kept is worth nothing.
    #[serde(default)]
    pub last: u64,
    /// It came with the invitation for an icon and still has to say that it is one.
    #[serde(default)]
    pub untried: bool,
}
/// A place on a phone that was taken off the list. It keeps its name here, as it may ask to come back.
#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
struct Gone {
    slot: String,
    key: String,
    until: u64,
    /// Which phone it was. Empty for those that an older version took off.
    device: String,
    name: String,
    tablet: bool,
    /// Somebody at the PC said no to that. Then it only gets in with a new invitation.
    shut: bool,
    /// The number of the last letter in which it asked, how often nobody answered, and when it may ask again.
    last: u64,
    asked: u32,
    again: u64,
}
impl Gone {
    /// Another place on the same phone, or this one.
    fn is_same(&self, o: &Gone) -> bool {
        self.slot == o.slot || (!self.device.is_empty() && self.device == o.device)
    }
}
/// An invitation from one place on a phone to another one on it.
#[derive(Clone, Serialize, Deserialize)]
struct Move {
    ticket: Secret,
    device: String,
    until: u64,
    /// Not for an icon, but for the same page at another address.
    #[serde(default)]
    page: bool,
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
    /// Until 3.1 this could be switched off. Now every paired phone may come from anywhere, and this only stands here for a way back to an older version.
    on: bool,
    /// And why it was off: "phone" and which one, if somebody did it from a phone.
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
    /// Those that are worth nothing any more.
    spent: Vec<Move>,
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
    /// Keys that only this PC can read are the first thing that this way needs. Without them, and after a move to another PC, all begins anew.
    pub fn repaired(mut self, devices: &mut [Device]) -> Settings {
        if self.pair().is_none() || self.hub().is_none() {
            self = Settings { off: self.off, unsafe_version: self.unsafe_version, ..Default::default() };
            devices.iter_mut().for_each(|d| d.far.clear());
        }
        // Whoever switched it off from a phone did so because another one was lost. That one must not get in again by itself, and nobody knows which it was.
        if !self.on && self.off.first().is_some_and(|w| w == "phone") {
            devices.iter_mut().for_each(|d| {
                let l = std::mem::take(&mut d.far);
                self.bury(Some(d), &l);
            });
            self.uninvite(None);
        }
        self.off.clear();
        self.on = self.equip();
        let now = unix_ms();
        self.gone.retain(|g| g.until > now);
        self.tidy();
        self
    }
    /// The keys of this PC, if it has none yet.
    fn equip(&mut self) -> bool {
        if self.pair().is_none() || self.hub().is_none() {
            let Some(p) = Pair::new() else { return false };
            self.pair = Some(Secret::new(hex(&p.private) + &hex(&p.public)));
            self.hub = Some(Secret::new(base64url(&random::<32>())));
        }
        true
    }
    fn tidy(&mut self) {
        let now = unix_ms();
        self.moves.retain(|m| m.ticket().is_some());
        let old: Vec<Move> = self.moves.extract_if(.., |m| m.until <= now).collect();
        self.bin(old);
        self.spent.retain(|m| m.until + SPENT > now && m.ticket().is_some());
    }
    fn bin(&mut self, l: Vec<Move>) {
        self.spent.extend(l);
        let n = self.spent.len().saturating_sub(40);
        self.spent.drain(..n);
    }
    /// A phone is off the list, or all of them: what it had for an icon is worth nothing any more either.
    pub fn uninvite(&mut self, device: Option<&str>) {
        let l = self.moves.extract_if(.., |m| device.is_none_or(|d| m.device == d)).collect();
        self.bin(l);
    }
    /// One phone turned out to be the same as another.
    pub fn hand_on(&mut self, from: &str, to: &str) {
        self.moves.iter_mut().filter(|m| m.device == from).for_each(|m| m.device = to.into());
    }
    fn take(&mut self, ticket: &Ticket) -> Option<Move> {
        let i = self.moves.iter().position(|m| m.ticket().is_some_and(|t| t == *ticket))?;
        Some(self.moves.remove(i))
    }
    /// A phone is off the list. When it comes once more, it hears so, and may ask to come back. `who`: which one it was. None if it never was one that somebody had let in.
    pub fn bury(&mut self, who: Option<&Device>, l: &[Far]) {
        let of = |f: fn(&Device) -> &String| who.map(f).cloned().unwrap_or_default();
        self.gone.extend(l.iter().map(|f| Gone { slot: f.slot.clone(), key: f.key.clone(), until: unix_ms() + BURIED, device: of(|d| &d.id), name: of(|d| &d.name), tablet: who.is_some_and(|d| d.tablet), shut: who.is_none(), last: f.last, ..Default::default() }));
        let n = self.gone.len().saturating_sub(60);
        self.gone.drain(..n);
    }
}

/// An open invitation, and what it is good for.
struct Invite {
    ticket: Ticket,
    kind: Kind,
    made: u64,
    until: u64,
    asked: Option<Asked>,
}
#[derive(Clone, PartialEq)]
enum Kind {
    /// It stands in the window, as a QR code, and in the copied link. Anybody in the room can read it, and a link can get into other hands: so whoever comes with it has to be in
    /// this house, or somebody at the PC has to say yes.
    Window,
    /// It was handed to this phone over its own connection at home. That is enough.
    Phone(String),
    /// For the icon of this phone.
    Icon(String),
    /// The six digits have brought it. As good as the one in the window, unless somebody has come with wrong ones before: then the window asks in any case.
    Code(bool),
}
#[derive(Clone, Copy, PartialEq)]
enum Stage {
    /// Its connection is being looked at: whether it is in this house.
    Look,
    /// The window asks.
    Ask,
    In,
}
/// Somebody came with it.
struct Asked {
    who: Caller,
    v: Value,
    digits: String,
    /// The slot it gets for itself. The answer to its letter names it already, but it is worth nothing before the phone is let in.
    slot: String,
    stage: Stage,
}
/// Who wrote: under which number the introduction service knows it, through which slot it came, its key, and the number of its letter.
#[derive(Clone)]
struct Caller {
    from: String,
    slot: String,
    key: Public,
    n: u64,
}

/// A phone that was taken off the list, and whose owner has asked for it to come back.
struct Beg {
    who: Caller,
    device: String,
    digits: String,
    name: String,
    tablet: bool,
    until: Instant,
}

pub enum Tell {
    /// From the introduction service. None once the line is dead.
    Heard(Option<String>),
    /// Other phones may come now. Whoever is named here hears when the introduction service knows it.
    Slots(Option<Sender<()>>),
    Say(String),
    Off,
}

#[derive(Default)]
struct State {
    /// To the thread that holds the line.
    hub: Option<Sender<Tell>>,
    /// Whether the line stands, and since when somebody tries to get one.
    up: bool,
    trying: Option<Instant>,
    invites: Vec<Invite>,
    /// Those that were used or too old. Whoever comes with one of them hears so.
    worn: Vec<Ticket>,
    begs: Vec<Beg>,
    wrong: code::Wrong,
    /// Places that came with the invitation for an icon and have not shown yet that they are one.
    icons: Vec<(String, Move)>,
    /// Connections, by the number under which the introduction service knows the phone.
    peers: Vec<(String, peer::Handle)>,
    /// Where the servers are that tell us our own address.
    servers: (Option<Instant>, Vec<SocketAddr>),
}
impl State {
    fn tidy(&mut self) {
        let now = unix_ms();
        let old: Vec<Ticket> = self.invites.extract_if(.., |i| i.until <= now && i.asked.as_ref().is_none_or(|a| a.stage != Stage::Ask)).map(|i| i.ticket).collect();
        self.wear(old);
    }
    fn wear(&mut self, l: Vec<Ticket>) {
        self.worn.extend(l);
        let n = self.worn.len().saturating_sub(40);
        self.worn.drain(..n);
    }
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
/// Nobody waits for this: the names are looked up in time, and what is known already has to do until then.
fn servers() -> Vec<SocketAddr> {
    let r = &app().remote;
    let mut s = r.s.get();
    if s.servers.0.is_none_or(|t| t.elapsed() > Duration::from_secs(1800)) {
        s.servers.0 = Some(Instant::now());
        let _ = std::thread::Builder::new().name("names".into()).stack_size(256 << 10).spawn(|| {
            let l = places().map(|p| stun::servers(&p.stun)).unwrap_or_default();
            let mut s = app().remote.s.get();
            if l.is_empty() { s.servers.0 = None } else { s.servers.1 = l }
        });
    }
    s.servers.1.clone()
}
fn save_soon() {
    // Whoever waits for an answer does not wait for the disk as well.
    let _ = std::thread::Builder::new().name("save".into()).stack_size(256 << 10).spawn(|| app().save());
}

impl Remote {
    // ---- the line ----

    pub fn is_on(&self) -> bool {
        places().is_some() && app().cfg.get().remote.unsafe_version != VERSION
    }
    fn until_on(&self) {
        while !self.is_on() {
            let s = self.s.get();
            let _ = self.change.wait_timeout(s, Duration::from_secs(3600));
        }
        self.s.get().trying.get_or_insert_with(Instant::now);
    }
    /// Waits before the next attempt, unless the network changes. While somebody looks at the window it does not take long.
    fn rest(&self, d: Duration) {
        let (t, net) = (Instant::now(), plat::addresses());
        while t.elapsed() < if app().windows.get().is_empty() { d } else { d.min(Duration::from_secs(12)) } {
            let s = self.s.get();
            let left = d.saturating_sub(t.elapsed()).clamp(Duration::from_millis(50), Duration::from_secs(3));
            let _ = self.change.wait_timeout(s, left);
            if plat::addresses() != net {
                break;
            }
        }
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
        let changed = {
            let mut s = self.s.get();
            if !up {
                s.trying.get_or_insert_with(Instant::now);
            } else {
                s.trying = None;
            }
            std::mem::replace(&mut s.up, up) != up
        };
        if up {
            servers();
        }
        if changed {
            app().windows_changed();
            app().phones_json(&json!({"t": "wide", "v": up}));
        }
    }
    fn tell(&self, t: Tell) {
        if let Some(h) = &self.s.get().hub {
            let _ = h.send(t);
        }
    }
    fn slots(&self) -> Vec<String> {
        let now = unix_ms();
        let (mut v, worn): (Vec<String>, Vec<String>) = {
            let s = self.s.get();
            (s.invites.iter().filter(|i| i.until > now || i.asked.is_some()).map(|i| i.ticket.slot()).collect(), s.worn.iter().map(Ticket::slot).collect())
        };
        let c = app().cfg.get();
        v.extend(c.devices.iter().flat_map(|d| d.far.iter().map(|f| f.slot.clone())));
        v.extend(c.remote.moves.iter().chain(&c.remote.spent).filter_map(Move::slot));
        v.extend(c.remote.gone.iter().map(|g| g.slot.clone()));
        // The service only takes so many. These would be missed the least.
        v.extend(worn);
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
        let (pair, hub, known, gone, moved, spent) = {
            let c = app().cfg.get();
            let known = c.devices.iter().find_map(|d| d.far.iter().find(|f| f.slot == slot).map(|f| (d.id.clone(), f.clone())));
            let gone = c.remote.gone.iter().find(|g| g.slot == slot).cloned();
            let of = |l: &[Move]| l.iter().find(|m| m.slot().as_deref() == Some(slot)).cloned();
            let (moved, spent) = (of(&c.remote.moves), of(&c.remote.spent));
            (c.remote.pair(), c.remote.hub().map(|k| post::hub_of(&k)), known, gone, moved, spent)
        };
        let (Some(me), Some(hub)) = (pair, hub) else { return };
        let place = Place { hub: &hub, slot };
        let caller = |key: Public, v: &Value| Caller { from: from.into(), slot: slot.into(), key, n: v["n"].as_u64().unwrap_or(0) };
        if let Some((device, far)) = known {
            let Some(key) = public(&far.key) else { return };
            if let Some(v) = place.read("offer", &me, &key, None, &letter) {
                let c = caller(key, &v);
                // It asks to come back, and is back already: somebody said yes while it was not listening.
                if v["beg"] == true {
                    self.say(&c, json!({"yes": true}));
                } else if c.n > far.last {
                    self.offer(c, slot, &device, &v, json!({}), false);
                }
            } else if let Some(v) = place.read("more", &me, &key, None, &letter) {
                self.more(from, &v);
            }
        } else if let Some(key) = gone.and_then(|g| public(&g.key)) {
            if let Some(v) = place.read("offer", &me, &key, None, &letter) {
                if v["beg"] == true {
                    return self.beg(caller(key, &v), post::digits(&letter));
                }
                log::line("remote", "a phone came whose permission was taken away");
                self.say(&caller(key, &v), json!({"no": "gone"}));
            } else if place.read("more", &me, &key, None, &letter).is_some_and(|v| v["stop"] == true) {
                self.unanswered(slot, false);
            }
        } else {
            // An invitation: the phone brings its key along, and shows that it holds both that and the invitation.
            let ticket = {
                let s = self.s.get();
                s.invites.iter().map(|i| &i.ticket).chain(&s.worn).find(|t| t.slot() == slot).cloned().or_else(|| moved.as_ref().or(spent.as_ref())?.ticket())
            };
            let (Some(ticket), Some((key, rest))) = (ticket, letter.split_first_chunk::<65>()) else { return };
            if let Some(v) = place.read("join", &me, key, Some(&ticket), rest) {
                let mut s = self.s.get();
                if !s.invites.iter().any(|i| i.ticket == ticket) {
                    let Some(m) = moved.filter(|m| m.until > unix_ms()) else {
                        drop(s);
                        log::line("remote", "somebody came with an invitation that was used or too old");
                        return self.say(&caller(*key, &v), json!({"no": "used"}));
                    };
                    let kind = if m.page { Kind::Phone(m.device) } else { Kind::Icon(m.device) };
                    s.invites.push(Invite { ticket, kind, made: unix_ms(), until: m.until, asked: None });
                }
                drop(s);
                self.join(caller(*key, &v), v, post::digits(&letter));
            } else if let Some(v) = place.read("more", &me, key, None, rest) {
                self.more(from, &v);
            }
        }
    }
    fn more(&self, from: &str, v: &Value) {
        let l: Vec<String> = v["also"].as_array().into_iter().flatten().filter_map(|c| c.as_str().map(String::from)).take(20).collect();
        if let Some((_, p)) = self.s.get().peers.iter().find(|p| p.0 == from) {
            p.tell(peer::Do::Also(l));
        }
    }
    /// Begins a direct connection for the place on a phone that has this slot. `also` goes into the answer. `look`: first it has to be seen whether it is in this house.
    fn offer(&self, who: Caller, slot: &str, device: &str, v: &Value, also: Value, look: bool) {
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
        let from = who.from.clone();
        let reply = Box::new(move |mut v: Value| {
            if let (Some(o), Value::Object(a)) = (v.as_object_mut().filter(|o| o.contains_key("sdp")), also.clone()) {
                o.extend(a);
            }
            app().remote.say(&who, v);
        });
        let job = peer::Job { sdp: v["sdp"].as_str().unwrap_or_default().into(), device: device.into(), slot: slot.into(), look, reply };
        {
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
        save_soon();
    }

    // ---- invitations ----

    /// What the QR code in the window and the copied link lead to: the little page, which finds this PC from anywhere. None if there is no way over the internet right now: then
    /// the address in this network has to do. `new`: one that has not been shown for long.
    pub fn link(&self, new: bool) -> Option<String> {
        if !self.is_on() || !self.s.get().up {
            return None;
        }
        let (ticket, made) = {
            let (mut s, now) = (self.s.get(), unix_ms());
            s.tidy();
            match s.invites.iter().rfind(|i| i.kind == Kind::Window && i.asked.is_none() && i.made + if new { FRESH / 6 } else { FRESH } > now) {
                Some(i) => (i.ticket.clone(), false),
                None => {
                    let t = Ticket::new();
                    s.invites.push(Invite { ticket: t.clone(), kind: Kind::Window, made: now, until: now + INVITE, asked: None });
                    (t, true)
                }
            }
        };
        if made {
            self.tell(Tell::Slots(None));
        }
        self.address(&ticket)
    }
    /// The invitation for whoever has typed the digits. `known` hears when the introduction service knows of it.
    fn for_code(&self, sure: bool, known: Sender<()>) -> Option<String> {
        let t = Ticket::new();
        {
            let (mut s, now) = (self.s.get(), unix_ms());
            s.tidy();
            s.invites.push(Invite { ticket: t.clone(), kind: Kind::Code(sure), made: now, until: now + CODE, asked: None });
        }
        self.tell(Tell::Slots(Some(known)));
        self.address(&t).and_then(|a| a.split_once("#i=").map(|a| a.1.to_string()))
    }
    /// Whether the code on the screen has had its time. None while there is no such code.
    pub fn stale(&self) -> Option<bool> {
        let (s, now) = (self.s.get(), unix_ms());
        s.up.then(|| !s.invites.iter().any(|i| i.kind == Kind::Window && i.asked.is_none() && i.made + FRESH > now))
    }
    pub fn up(&self) -> bool {
        self.s.get().up && self.is_on()
    }
    /// Whether a line is still being looked for that was there a moment ago, or never yet: no reason to show another code.
    pub fn soon(&self) -> bool {
        self.is_on() && self.s.get().trying.is_some_and(|t| t.elapsed() < Duration::from_secs(6))
    }
    /// Hands a phone that is connected at home by its address there the way to the page that works everywhere, over its own connection.
    pub fn hand(&self, to: &Session) {
        if to.device.is_empty() || !self.is_on() || !self.s.get().up {
            return;
        }
        let t = Ticket::new();
        {
            let (mut s, now) = (self.s.get(), unix_ms());
            let kind = Kind::Phone(to.device.clone());
            s.invites.retain(|i| i.kind != kind || i.asked.is_some());
            s.invites.push(Invite { ticket: t.clone(), kind, made: now, until: now + INVITE, asked: None });
        }
        self.tell(Tell::Slots(None));
        if let Some(a) = self.address(&t) {
            to.invite(&a);
        }
    }
    fn slots_changed(&self) {
        self.tell(Tell::Slots(None));
        app().windows_changed();
    }
    fn address(&self, t: &Ticket) -> Option<String> {
        let c = app().cfg.get();
        Some(format!("{}#i={}", places()?.door, t.text(&post::hub_of(&c.remote.hub()?), &c.remote.pair()?.public)))
    }
    /// Somebody came with an invitation. If that is not enough by itself, the connection begins all the same, but only as far as it takes to see where the phone is.
    fn join(&self, who: Caller, v: Value, digits: String) {
        // It has a place here already, and only scanned the code once more.
        let known = self.holder(&who.key);
        let seen = known.as_ref().map_or(0, |k| k.2);
        let (slot, enough) = {
            let mut s = self.s.get();
            let Some(i) = s.invites.iter_mut().find(|i| i.ticket.slot() == who.slot) else { return };
            // Somebody else was faster, or it is too old. The same phone may come again: its page was loaded anew, or our answer got lost.
            // The same letter once more is nobody's: somebody has kept it.
            if who.n <= i.asked.as_ref().filter(|a| a.who.key == who.key).map_or(seen, |a| a.who.n.max(seen)) {
                return;
            }
            if i.until < unix_ms() || i.asked.as_ref().is_some_and(|a| a.who.key != who.key) {
                drop(s);
                log::line("remote", "a phone came with an invitation that was used or too old");
                return self.say(&who, json!({"no": "used"}));
            }
            let old = i.asked.take();
            let slot = known.as_ref().map(|k| k.1.clone()).or(old.as_ref().map(|a| a.slot.clone())).unwrap_or_else(|| base64url(&random::<16>()));
            let enough = known.is_some() || matches!(i.kind, Kind::Phone(_) | Kind::Icon(_)) || old.is_some_and(|a| a.stage == Stage::In);
            i.asked = Some(Asked { who: who.clone(), v: v.clone(), digits, slot: slot.clone(), stage: Stage::Look });
            (slot, enough)
        };
        let also = json!({"slot": slot, "new": true});
        if enough {
            if let Some(device) = self.admit(&slot, None) {
                self.offer(who, &slot, &device, &v, also, false);
            } else {
                self.say(&who, json!({"no": "used"}));
            }
        } else {
            // The code in the window belongs to this one now. The next phone needs another.
            self.offer(who, &slot, "", &v, also, true);
            self.slots_changed();
        }
    }
    /// A connection that is being looked at, by its slot, shows that the phone is in this house. Gives the device it is.
    pub fn proven(&self, slot: &str, at: IpAddr) -> Option<String> {
        let guessed = self.s.get().invites.iter().any(|i| i.kind == Kind::Code(false) && i.asked.as_ref().is_some_and(|a| a.slot == slot));
        if guessed { None } else { self.admit(slot, Some(at)) }
    }
    /// It does not, so the window has to ask.
    pub fn unsure(&self, slot: &str) {
        let (who, name) = {
            let mut s = self.s.get();
            let Some(a) = s.invites.iter_mut().filter_map(|i| i.asked.as_mut()).find(|a| a.slot == slot) else { return };
            a.stage = Stage::Ask;
            (a.who.clone(), name_in(&a.v))
        };
        self.say(&who, json!({"wait": true}));
        app().windows_changed();
        plat::notify("far-asks", &[&name]);
    }
    /// Its connection has come to an end before that was settled.
    pub fn left(&self, slot: &str) {
        let asked = {
            let mut s = self.s.get();
            let Some(a) = s.invites.iter_mut().filter_map(|i| i.asked.as_mut()).find(|a| a.slot == slot && a.stage == Stage::Ask) else { return };
            a.stage = Stage::Look;
            true
        };
        if asked {
            app().windows_changed();
        }
    }
    /// A phone is off the list, or all of them: what it came with or was handed is worth nothing any more, and no connection that is still on its way gets there.
    pub fn shut(&self, who: Option<(&str, &[Far])>) {
        let gone = |slot: &str| who.is_none_or(|w| w.1.iter().any(|f| f.slot == slot));
        let mut s = self.s.get();
        s.invites.retain(|i| {
            let its = matches!((&i.kind, who), (Kind::Phone(d) | Kind::Icon(d), Some(w)) if d == w.0);
            who.is_some() && !its && !i.asked.as_ref().is_some_and(|a| gone(&a.slot))
        });
        s.icons.retain(|i| !gone(&i.0) && who.is_some_and(|w| i.1.device != w.0));
        let here = app().phones();
        for p in s.peers.iter().filter(|p| gone(&p.1.slot)) {
            // Whoever is in already hears why first, see `dismiss`.
            if !here.iter().any(|x| p.1.is_way_of(x)) {
                p.1.line.kill();
            }
        }
        drop(s);
        self.tell(Tell::Slots(None));
    }
    /// The answer to "is this your phone?", for the one with these digits: another one may have come meanwhile.
    pub fn allow(&self, yes: bool, digits: Option<&str>) {
        let (who, slot, ticket) = {
            let s = self.s.get();
            let Some((i, a)) = s.invites.iter().find_map(|i| i.asked.as_ref().filter(|a| a.stage == Stage::Ask && digits.is_none_or(|d| d == a.digits)).map(|a| (i, a))) else {
                drop(s);
                return self.back(yes, digits);
            };
            (a.who.clone(), a.slot.clone(), i.ticket.clone())
        };
        let device = if yes { self.admit(&slot, None) } else { None };
        let mut s = self.s.get();
        if let Some(d) = device {
            if let Some(p) = s.peers.iter().find(|p| p.1.slot == slot) {
                p.1.tell(peer::Do::Open(d));
            }
            return;
        }
        // One that was turned away does not get another try with it.
        s.invites.retain(|i| i.ticket != ticket);
        s.wear(vec![ticket]);
        drop(s);
        log::line("remote", "somebody at the PC did not let a phone in");
        self.say(&who, json!({"no": "refused"}));
        self.s.get().peers.iter().filter(|p| p.1.slot == slot).for_each(|p| p.1.line.kill());
        self.slots_changed();
    }

    // ---- phones that were taken off the list and ask to come back ----

    /// Only the one that has the old key can ask, once somebody there has pressed the button for it, and not again and again: the window must not be kept busy with it.
    fn beg(&self, who: Caller, digits: String) {
        let now = unix_ms();
        let (gone, wait) = {
            let mut c = app().cfg.get();
            // The same letter once more is nobody's: somebody has kept it.
            let Some(g) = c.remote.gone.iter_mut().find(|g| g.slot == who.slot && who.n > g.last) else { return };
            g.last = who.n;
            let g = g.clone();
            (g.clone(), c.remote.gone.iter().filter(|o| o.is_same(&g)).map(|o| o.again).max().unwrap_or(0).saturating_sub(now))
        };
        save_soon();
        if gone.shut {
            log::line("remote", "a phone asked to come back, and had been turned away before");
            return self.say(&who, json!({"no": "refused"}));
        }
        let name = if gone.name.is_empty() { "Phone".into() } else { gone.name };
        let new = {
            let mut s = self.s.get();
            if let Some(b) = s.begs.iter_mut().find(|b| b.who.slot == who.slot) {
                // It asks once more while the question is still there: its page was loaded anew. The time goes on as before.
                (b.who, b.digits) = (who.clone(), digits);
                false
            } else if wait > 0 || s.begs.len() >= 3 || s.begs.iter().any(|b| !b.device.is_empty() && b.device == gone.device) {
                // The window has enough to ask already, or it asks about another place on this same phone.
                drop(s);
                return self.say(&who, json!({"no": "late", "ms": if wait > 0 { wait } else { 60_000 }}));
            } else {
                s.begs.push(Beg { who: who.clone(), device: gone.device.clone(), digits, name: name.clone(), tablet: gone.tablet, until: Instant::now() + BEG });
                true
            }
        };
        self.say(&who, json!({"wait": true}));
        app().windows_changed();
        if new {
            log::line("remote", "a phone that was taken off the list asks to come back");
            plat::notify("far-asks", &[&name]);
            let slot = who.slot;
            let _ = std::thread::Builder::new().name("beg".into()).stack_size(256 << 10).spawn(move || {
                std::thread::sleep(BEG);
                app().remote.unanswered(&slot, true);
            });
        }
    }
    /// Nobody has answered in time, or the phone took its question back.
    fn unanswered(&self, slot: &str, late: bool) {
        let who = {
            let mut s = self.s.get();
            let Some(i) = s.begs.iter().position(|b| b.who.slot == slot && (!late || b.until <= Instant::now())) else { return };
            s.begs.remove(i).who
        };
        let mut wait = 0;
        {
            let mut c = app().cfg.get();
            if let Some(g) = c.remote.gone.iter_mut().find(|g| g.slot == slot) {
                wait = BEG_AGAIN[(g.asked as usize).min(BEG_AGAIN.len() - 1)];
                g.asked += 1;
                g.again = unix_ms() + wait;
            }
        }
        save_soon();
        if late {
            self.say(&who, json!({"no": "late", "ms": wait}));
        }
        app().windows_changed();
    }
    /// The answer of the window. With a yes the phone is on the list again under its old name, with a no it cannot ask any more, from whichever place on it.
    fn back(&self, yes: bool, digits: Option<&str>) {
        let b = {
            let mut s = self.s.get();
            let Some(i) = s.begs.iter().position(|b| digits.is_none_or(|d| d == b.digits)) else { return };
            s.begs.remove(i)
        };
        let gone = {
            let mut c = app().cfg.get();
            let Some(i) = c.remote.gone.iter().position(|g| g.slot == b.who.slot) else { return };
            if yes {
                c.remote.gone.remove(i)
            } else {
                let g = c.remote.gone[i].clone();
                c.remote.gone.iter_mut().filter(|o| o.is_same(&g)).for_each(|o| o.shut = true);
                g
            }
        };
        if yes {
            let name = app().restore(&gone.device, &gone.name, gone.tablet, Far { slot: gone.slot, key: gone.key, used: unix_ms(), last: b.who.n, untried: false });
            app().event("far-back", &[&name]);
        } else {
            log::line("remote", "somebody at the PC did not let a phone come back");
        }
        save_soon();
        self.slots_changed();
        self.say(&b.who, if yes { json!({"yes": true}) } else { json!({"no": "refused"}) });
    }

    /// Lets the phone in whose connection has this slot: it gets its place and its name on the list. `here`: where it is in this house. Gives the device it is.
    fn admit(&self, slot: &str, here: Option<IpAddr>) -> Option<String> {
        // One after the other: somebody may say yes at the very moment in which it shows that it is at home.
        static TURN: Mutex<()> = Mutex::new(());
        let _turn = TURN.get();
        let (who, v, kind, ticket, first) = {
            let mut s = self.s.get();
            let i = s.invites.iter_mut().find(|i| i.asked.as_ref().is_some_and(|a| a.slot == slot))?;
            let a = i.asked.as_mut()?;
            let first = std::mem::replace(&mut a.stage, Stage::In) != Stage::In;
            (a.who.clone(), a.v.clone(), i.kind.clone(), i.ticket.clone(), first)
        };
        let meant = match &kind {
            Kind::Window | Kind::Code(_) => None,
            // It was taken off the list in the meantime: then this is worth nothing either.
            Kind::Phone(d) | Kind::Icon(d) => Some(app().device(d)?.id),
        };
        let id = self.holder(&who.key).map(|h| h.0).or(meant).unwrap_or_else(|| app().add(&name_in(&v), v["tablet"] == true, here).0);
        {
            let key = base64url(&who.key);
            let mut c = app().cfg.get();
            let now = unix_ms();
            let l = &mut c.devices.iter_mut().find(|d| d.id == id)?.far;
            if !l.iter().any(|x| x.key == key) {
                l.push(Far { slot: slot.into(), key, used: now, last: who.n, untried: matches!(kind, Kind::Icon(_)) });
                // The one that was not used for the longest time gives way.
                l.sort_by_key(|x| std::cmp::Reverse(x.used));
                l.truncate(PLACES);
            }
            // It has come anew, so what it had before it was taken off the list is of no use any more.
            let key = base64url(&who.key);
            c.remote.gone.retain(|g| g.key != key);
            if let Some(m) = c.remote.take(&ticket) {
                if m.page {
                    c.remote.bin(vec![m]);
                } else {
                    drop(c);
                    self.s.get().icons.push((slot.into(), m));
                }
            }
        }
        save_soon();
        self.slots_changed();
        if let Kind::Code(_) = kind {
            self.code_worked();
        }
        if first {
            let name = app().device(&id).map(|d| d.name).unwrap_or_default();
            match kind {
                Kind::Window | Kind::Code(_) if here.is_none() => app().event("far-new", &[&name]),
                // Its key came over the home network, where somebody could have been listening. So it does not happen without a trace.
                Kind::Phone(_) => app().event("far-wide", &[&name]),
                _ => {}
            }
        }
        Some(id)
    }
    /// Which phone has this key already, and in which slot, and the number of its last letter.
    fn holder(&self, key: &Public) -> Option<(String, String, u64)> {
        let k = base64url(key);
        app().cfg.get().devices.iter().find_map(|d| d.far.iter().find(|f| f.key == k).map(|f| (d.id.clone(), f.slot.clone(), f.last)))
    }
    /// Whether the place in this slot still has to show that it is an icon.
    pub fn untried(&self, slot: &str) -> bool {
        app().cfg.get().devices.iter().flat_map(|d| &d.far).any(|f| f.slot == slot && f.untried)
    }
    /// It says what it is. If it is not an icon, somebody has opened the link in a browser: then all is as if that had not happened, and the invitation still waits for its icon. False then.
    pub fn tried(&self, slot: &str, icon: bool) -> bool {
        let m = {
            let mut s = self.s.get();
            // None if the PC was started anew in between. Then the invitation is lost, and nothing else.
            let m = s.icons.iter().position(|i| i.0 == slot).map(|i| s.icons.remove(i).1);
            if let Some(t) = m.as_ref().filter(|_| !icon).and_then(Move::ticket) {
                s.invites.retain(|i| i.ticket != t);
            }
            m
        };
        let id = {
            let mut c = app().cfg.get();
            let Some(d) = c.devices.iter_mut().find(|d| d.far.iter().any(|f| f.slot == slot)) else { return false };
            let id = d.id.clone();
            if icon {
                d.far.iter_mut().filter(|f| f.slot == slot).for_each(|f| f.untried = false);
                c.remote.bin(m.into_iter().collect());
            } else {
                let l: Vec<Far> = d.far.extract_if(.., |f| f.slot == slot).collect();
                c.remote.bury(None, &l);
                c.remote.moves.extend(m);
                c.remote.tidy();
            }
            id
        };
        save_soon();
        self.slots_changed();
        if icon {
            let name = app().device(&id).map(|d| d.name).unwrap_or_default();
            app().event("far-icon", &[&name]);
            // The page it came from needs another one in its address now.
            app().phones().iter().filter(|s| s.device == id).for_each(|s| s.out.json(&json!({"t": "iconed"})));
        } else {
            log::line("remote", "the link for an icon was opened in a browser: not let in");
        }
        icon
    }
    /// An address that takes this phone along to another place on it, once: to an icon, or with `page` to the same page somewhere else. An icon may have been made with an earlier one and
    /// not been opened yet, so those stay. The same one is handed out for half a day, so there are never more than a few.
    pub fn moving(&self, device: &str, page: bool) -> Option<String> {
        let (t, new) = {
            let mut c = app().cfg.get();
            c.remote.tidy();
            let now = unix_ms();
            match c.remote.moves.iter().rfind(|m| m.device == device && m.page == page && m.until > now + MOVE / 2).and_then(Move::ticket) {
                Some(t) => (t, false),
                None => {
                    let t = Ticket::new();
                    c.remote.moves.push(Move { ticket: Secret::new(hex(&t.0)), device: device.into(), until: now + MOVE, page });
                    (t, true)
                }
            }
        };
        if new {
            save_soon();
            self.tell(Tell::Slots(None));
        }
        self.address(&t).and_then(|a| a.split_once('#').map(|a| a.1.to_string()))
    }

    #[cfg(not(windows))]
    pub fn age(&self, hours: u64) {
        app().cfg.get().remote.moves.iter_mut().for_each(|m| m.until -= hours * 3600 * 1000);
    }
    /// This version turned out not to be safe: everybody who came this way has to go, and nobody new gets in. The network at home is not touched.
    fn unsafe_now(&self) {
        app().cfg.get().remote.unsafe_version = VERSION.into();
        app().save();
        app().phones().iter().filter(|s| s.road() != Road::Home).for_each(|s| s.dismiss("faroff"));
        {
            let mut s = self.s.get();
            s.invites.clear();
            (s.up, s.trying) = (false, None);
        }
        self.tell(Tell::Off);
        app().event("far-unsafe", &[]);
    }

    // ---- what the window shows ----

    pub fn state(&self) -> Value {
        if places().is_none() {
            return Value::Null;
        }
        let old = app().cfg.get().remote.unsafe_version == VERSION;
        let soon = self.soon();
        let s = self.s.get();
        let ask = s.invites.iter().filter_map(|i| i.asked.as_ref()).find(|a| a.stage == Stage::Ask).map(|a| json!({"name": name_in(&a.v), "tablet": a.v["tablet"] == true, "n": a.digits}))
            .or_else(|| s.begs.first().map(|b| json!({"name": b.name, "tablet": b.tablet, "n": b.digits, "back": true})));
        json!({"up": s.up, "soon": soon, "old": old, "ask": ask})
    }
}

/// What a phone calls itself.
fn name_in(v: &Value) -> String {
    clip(v["name"].as_str().unwrap_or("").trim(), crate::devices::MAX_NAME).to_string()
}

/// Starts the thread that holds the line.
pub fn start() -> std::io::Result<()> {
    if places().is_none() {
        return Ok(());
    }
    str0m::crypto::from_feature_flags().install_process_default();
    crate::util::forever("hub", 512, hub::run)
}
