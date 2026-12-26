//! Files from this PC to a phone. Somebody has chosen them here, for one device, and they wait until it takes them. A phone never sees what else there
//! is on this PC: it hears the names of what was chosen for it, without the folders, and can ask for nothing but that.
//! Nothing of this is written down anywhere, and after a day at the latest nobody can take anything any more.
use crate::app::app;
use crate::asks::{Answer, Ask};
use crate::link::Road;
use crate::plat;
use crate::session::Session;
use crate::util::{random_text, same, Lock};
use crate::zip;
use serde_json::{json, Value};
use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::net::IpAddr;
use std::path::PathBuf;
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};

const DAY: Duration = Duration::from_secs(24 * 3600);
/// So long something can be fetched once more after a browser has fetched it by itself: some ask twice for what they keep once, Safari for one, first for its question and then for the file.
const AFTER: Duration = Duration::from_secs(300);
/// Files at a time, and sendings that are remembered.
const MOST: usize = 2000;
const KEPT: usize = 30;
/// The largest piece a phone gets with one question.
const PIECE: u64 = 1 << 20;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum State {
    /// Still on its way from the cloud to this PC.
    Coming,
    Waiting,
    Going,
    /// Everything has reached the phone. Whether the phone has kept it nobody can say.
    There,
    /// The phone did not want it, or did not come for a day.
    Left,
    /// It cannot be sent any more: the file is "gone", has "changed", or did not come out of the "cloud".
    Bad(&'static str),
}
impl State {
    fn name(self) -> &'static str {
        match self {
            State::Coming => "come",
            State::Waiting => "wait",
            State::Going => "go",
            State::There => "there",
            State::Left => "left",
            State::Bad(why) => why,
        }
    }
}

/// One of the files, as it was when it was chosen.
pub struct Thing {
    path: PathBuf,
    pub name: String,
    pub size: u64,
    /// When it was changed last, in milliseconds.
    stamp: u64,
    crc: OnceLock<u32>,
}
/// What of a file has left. Some browsers fetch several parts of one at the same time, so these are stretches, in order, none of which touches the next one.
#[derive(Clone, Default)]
struct Sent {
    parts: Vec<(u64, u64)>,
    /// Where somebody has begun to fetch, and what the connections had carried that broke without anybody having gone on yet.
    begun: Vec<u64>,
    torn: Vec<(u64, u64)>,
}
impl Sent {
    fn add(&mut self, a: u64, b: u64) {
        if a >= b {
            return;
        }
        let (i, j) = (self.parts.partition_point(|p| p.1 < a), self.parts.partition_point(|p| p.0 <= b));
        let l = &self.parts[i..j];
        let new = (l.first().map_or(a, |p| p.0.min(a)), l.last().map_or(b, |p| p.1.max(b)));
        self.parts.splice(i..j, [new]);
    }
    fn sum(&self) -> u64 {
        self.parts.iter().map(|p| p.1 - p.0).sum()
    }
    /// Somebody fetches from here on. If that lies in what a broken connection had carried, the rest of it has never arrived.
    fn begins(&mut self, from: u64) {
        for (_, at) in self.torn.extract_if(.., |t| (t.0..=t.1).contains(&from)) {
            self.parts = self.parts.iter().flat_map(|&(x, y)| [(x, y.min(from)), (x.max(at), y)]).filter(|(x, y)| x < y).collect();
        }
        if !self.begun.contains(&from) {
            self.begun.push(from);
        }
    }
    /// A connection has ended that carried this. Well, or it broke: if somebody else has begun in between, the browser had what it wanted, and closed it. Otherwise nobody knows
    /// whether the last of it has arrived.
    fn ends(&mut self, from: u64, at: u64, well: bool) {
        if well || self.begun.iter().any(|b| from < *b && *b <= at) {
            self.torn.retain(|t| !(from..=at).contains(&t.1));
        } else {
            self.torn.push((from, at));
        }
    }
    fn all(&self, size: u64) -> bool {
        self.torn.is_empty() && self.sum() >= size
    }
}
struct Now {
    device: String,
    state: State,
    /// What has arrived of every file, and of all of them as one: so much, and out of how much.
    done: Vec<Sent>,
    whole: (Sent, u64),
    /// How many are fetching at this moment, and when something was fetched last.
    busy: usize,
    last: Instant,
    told: Instant,
    end: Option<Instant>,
    /// Where the phone was when it began to fetch: address and network card. A browser goes on with a download long after the page that asked for it was put aside.
    from: Vec<(IpAddr, Option<String>)>,
}
impl Now {
    fn of(&mut self, i: Option<usize>) -> &mut Sent {
        match i {
            Some(i) => &mut self.done[i],
            None => &mut self.whole.0,
        }
    }
}
/// What was chosen at one time, for one device.
pub struct Sending {
    pub id: String,
    /// Stands in the address under which it is fetched at home. Nobody can guess it, and only this device hears of it.
    key: String,
    pub files: Vec<Thing>,
    made: Instant,
    /// Asked for on the phone itself, by way of the clipboard.
    asked: bool,
    now: Mutex<Now>,
}

#[derive(Default)]
pub struct Sends {
    all: Mutex<Vec<Arc<Sending>>>,
    /// Chosen, but nobody has said yet for which device.
    open: Mutex<Vec<PathBuf>>,
    guard: Mutex<bool>,
}

fn stamp(m: &std::fs::Metadata) -> u64 {
    m.modified().ok().and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok()).map_or(0, |d| d.as_millis() as u64)
}

// ---- on the PC ----

/// Files that somebody has chosen on this PC, whichever way.
pub fn these(files: Vec<PathBuf>) {
    let a = app();
    let n = files.len();
    let l: Vec<PathBuf> = files.into_iter().filter(|f| f.is_file()).take(MOST + 1).collect();
    if l.len() > MOST {
        return tell_here("send-many", &[&MOST.to_string()], true);
    }
    if l.is_empty() {
        return tell_here("send-folder", &[], true);
    }
    if l.len() < n {
        tell_here("send-folders", &[], false);
    }
    // Two in the same instant are two sendings. While the first one is on its way through here, its files look like a question that is still open.
    static TURN: Mutex<()> = Mutex::new(());
    let _turn = TURN.get();
    // A question that is still open stays one. What it is about may be meant for somebody who is not here right now.
    let asked = {
        let mut o = a.sends.open.get();
        let was = !o.is_empty();
        o.extend(l);
        was
    };
    match &candidates()[..] {
        [(id, _)] if !asked => choose(Some(id)),
        _ => {
            a.windows_changed();
            plat::show_window(true);
        }
    }
}
/// Who comes into question: whoever is connected, the one that used the PC last first. If nobody is, everybody on the list.
fn candidates() -> Vec<(String, bool)> {
    let a = app();
    let mut l: Vec<(u64, String)> = a.phones().iter().filter(|s| !s.device.is_empty()).map(|s| (s.used(), s.device.clone())).collect();
    let on = !l.is_empty();
    if !on {
        l = a.cfg.get().devices.iter().map(|d| (d.seen, d.id.clone())).collect();
    }
    l.sort_by(|a, b| b.cmp(a));
    let mut o: Vec<(String, bool)> = Vec::new();
    for (_, id) in l {
        if !o.iter().any(|x| x.0 == id) {
            o.push((id, on));
        }
    }
    o
}
/// The answer to the question which device gets what is still open. None: it does not go anywhere.
pub fn choose(device: Option<&str>) {
    let files = std::mem::take(&mut *app().sends.open.get());
    if let (Some(d), false) = (device.filter(|d| app().device(d).is_some()), files.is_empty()) {
        start(d, files, false);
    }
    app().windows_changed();
    plat::show_window(false);
}
/// Somebody has just paired the first device, and something is waiting for one.
pub fn first(device: &str) {
    if !device.is_empty() && !app().sends.open.get().is_empty() && app().cfg.get().devices.len() == 1 {
        choose(Some(device));
    }
}
/// What has to be said on the PC. The window shows it if it is open. Otherwise the icon beside the clock says it, or the window comes up for it.
fn tell_here(id: &str, args: &[&str], loud: bool) {
    app().event(id, args);
    if loud || !plat::window_seen() {
        plat::notify(id, args);
    }
}

fn start(device: &str, files: Vec<PathBuf>, asked: bool) -> Option<Arc<Sending>> {
    let files: Vec<Thing> = files
        .into_iter()
        .filter_map(|p| {
            let m = p.metadata().ok()?;
            Some(Thing { name: p.file_name()?.to_string_lossy().into_owned(), size: m.len(), stamp: stamp(&m), crc: OnceLock::new(), path: p })
        })
        .collect();
    let far: Vec<PathBuf> = files.iter().filter(|t| plat::in_cloud(&t.path)).map(|t| t.path.clone()).collect();
    let state = if far.is_empty() { State::Waiting } else { State::Coming };
    let now = Now { device: device.into(), state, done: vec![Sent::default(); files.len()], whole: Default::default(), busy: 0, last: Instant::now(), told: Instant::now(), end: None, from: Vec::new() };
    let s = Arc::new(Sending { id: random_text::<12>(), key: random_text::<32>(), files, made: Instant::now(), asked, now: Mutex::new(now) });
    if s.files.is_empty() {
        return None;
    }
    {
        let mut l = app().sends.all.get();
        l.insert(0, s.clone());
        let mut n = 0;
        // Those that are over make room first.
        l.retain(|s| { n += 1; n <= KEPT || s.alive() });
    }
    if !far.is_empty() {
        let (s, far) = (s.clone(), far);
        let _ = std::thread::Builder::new().name("cloud".into()).spawn(move || {
            let ok = far.iter().all(|p| !s.over() && plat::fetch(p));
            s.set(if ok { State::Waiting } else { State::Bad("cloud") });
        });
    }
    let here = app().phones().iter().any(|p| p.device == device);
    if !here {
        let name = app().device(device).map(|d| d.name).unwrap_or_default();
        tell_here("send-later", &[&name, &s.title()], false);
    }
    tell(device);
    watch();
    Some(s)
}
/// Ends what is over by time. Only there as long as something waits.
fn watch() {
    if std::mem::replace(&mut *app().sends.guard.get(), true) {
        return;
    }
    let _ = std::thread::Builder::new().name("sends".into()).stack_size(256 << 10).spawn(|| loop {
        std::thread::sleep(Duration::from_secs(if cfg!(windows) { 20 } else { 1 }));
        let l = app().sends.all.get().clone();
        for s in l.iter().filter(|s| s.waits()) {
            if s.made.elapsed() > day() {
                s.set(State::Left);
            } else {
                s.rest();
            }
        }
        if !l.iter().any(|s| s.alive()) {
            *app().sends.guard.get() = false;
            return;
        }
    });
}
/// The tests do not wait for a day.
fn day() -> Duration {
    crate::util::test_switch("COOKIMOTE_DAY").and_then(|v| v.parse().ok()).map_or(DAY, Duration::from_millis)
}

fn find(id: &str) -> Option<Arc<Sending>> {
    app().sends.all.get().iter().find(|s| s.id == id).cloned()
}
/// Somebody on the PC has thought better of it, or takes a line off the list.
pub fn cancel(id: &str) {
    let Some(s) = find(id) else { return };
    app().sends.all.get().retain(|x| x.id != id);
    s.now.get().state = State::Left;
    tell(&s.device());
}
/// A device is not on the list any more. Whatever was meant for it is not either.
pub fn forget(gone: impl Fn(&str) -> bool) {
    let l: Vec<_> = app().sends.all.get().extract_if(.., |s| gone(&s.device())).collect();
    l.iter().for_each(|s| s.now.get().state = State::Left);
}
/// One device has turned up under two names.
pub fn merge(from: &str, into: &str) {
    app().sends.all.get().iter().filter(|s| s.device() == from).for_each(|s| s.now.get().device = into.into());
}

impl Sending {
    pub fn device(&self) -> String {
        self.now.get().device.clone()
    }
    pub fn state(&self) -> State {
        self.now.get().state
    }
    fn waits(&self) -> bool {
        matches!(self.state(), State::Coming | State::Waiting | State::Going)
    }
    /// Whether it can still be fetched, or can be again soon.
    pub fn alive(&self) -> bool {
        self.waits() || (self.state() == State::There && self.now.get().end.is_some_and(|t| t.elapsed() < AFTER))
    }
    fn over(&self) -> bool {
        !self.alive()
    }
    pub fn size(&self) -> u64 {
        self.files.iter().map(|t| t.size).sum()
    }
    fn title(&self) -> String {
        let n = self.files.len();
        if n == 1 { self.files[0].name.clone() } else { format!("{} +{}", self.files[0].name, n - 1) }
    }
    fn set(&self, s: State) {
        {
            let mut n = self.now.get();
            if n.state == s || n.state == State::Left {
                return;
            }
            n.state = s;
            n.end = Some(Instant::now());
        }
        if let State::Bad(why) = s {
            app().event("send-bad", &[&self.title(), why]);
        } else if s == State::There {
            app().event("send-there", &[&self.title(), &app().device(&self.device()).map(|d| d.name).unwrap_or_default()]);
        }
        tell(&self.device());
    }
    /// Opens one of the files, if it still is what was chosen. A file that another program holds on to may be free again in a moment, so that changes nothing.
    pub fn open(&self, i: usize) -> Result<File, &'static str> {
        let t = self.files.get(i).ok_or("gone")?;
        let r = plat::open_shared(&t.path).and_then(|f| if self.same(i, &f) { Ok(f) } else { Err("changed") });
        if let Err(why) = &r {
            if *why != "locked" && self.waits() {
                self.set(State::Bad(why));
            }
        }
        r
    }
    /// So much of one file has arrived. The parts may overlap, but nothing in between may be missing.
    pub fn got(&self, i: Option<usize>, from: u64, to: u64) {
        let (p, tell_now) = {
            let mut n = self.now.get();
            let d = match i {
                Some(i) => match n.done.get_mut(i) {
                    Some(d) => d,
                    None => return,
                },
                None => &mut n.whole.0,
            };
            d.add(from, to);
            n.last = Instant::now();
            if n.state == State::Waiting {
                n.state = State::Going;
                n.told = Instant::now().checked_sub(Duration::from_secs(1)).unwrap_or(n.told);
            }
            let p = self.part(&n);
            // Not every piece is worth a word, but the last one is.
            let due = p >= 1.0 || n.told.elapsed() > Duration::from_millis(250);
            if due {
                n.told = Instant::now();
            }
            (p, due)
        };
        if tell_now {
            let (d, m) = (self.device(), json!({"t": "sent", "id": self.id, "p": p}).to_string());
            app().phones().iter().filter(|s| s.device == d).for_each(|s| s.out.text(&m));
            app().windows_text(&json!({"t": "sends", "l": window()}).to_string());
        }
    }
    /// How far it is, from 0 to 1.
    fn part(&self, n: &Now) -> f64 {
        (n.done.iter().map(Sent::sum).sum::<u64>() as f64 / self.size().max(1) as f64).max(n.whole.0.sum() as f64 / n.whole.1.max(1) as f64).min(1.0)
    }
    /// Somebody fetches one of the files, or all as one, from here on.
    pub fn begins(&self, i: Option<usize>, from: u64) {
        let mut n = self.now.get();
        n.busy += 1;
        n.of(i).begins(from);
    }
    /// Whoever did has come to an end with it, well or not, after so much of it. It is over once every file has come through.
    pub fn ends(&self, i: Option<usize>, from: u64, at: u64, well: bool) {
        let mut n = self.now.get();
        n.busy = n.busy.saturating_sub(1);
        n.last = Instant::now();
        n.of(i).ends(from, at, well);
        let all = (n.whole.1 > 0 && n.whole.0.all(n.whole.1)) || self.files.iter().zip(&n.done).all(|(t, d)| d.all(t.size));
        let over = all && (well || n.busy == 0);
        drop(n);
        if over {
            self.set(State::There);
        }
    }
    /// Whether an open file still is what was chosen.
    pub fn same(&self, i: usize, f: &File) -> bool {
        f.metadata().is_ok_and(|m| m.is_file() && (m.len(), stamp(&m)) == (self.files[i].size, self.files[i].stamp))
    }
    /// It was fetched only in part, and nobody goes on with it. So it waits again.
    fn rest(&self) {
        let mut n = self.now.get();
        if n.state == State::Going && n.busy == 0 && n.last.elapsed() > Duration::from_secs(30) {
            n.state = State::Waiting;
            drop(n);
            tell(&self.device());
        }
    }
    /// Everything as one, for browsers that take only one file at a time.
    pub fn as_one(&self) -> Result<Vec<zip::Part>, &'static str> {
        let mut l: Vec<zip::Entry> = Vec::new();
        for (i, t) in self.files.iter().enumerate() {
            let crc = match t.crc.get() {
                Some(c) => *c,
                None => {
                    let (mut f, mut b, mut c) = (self.open(i)?, vec![0u8; 256 << 10], 0);
                    loop {
                        if self.over() {
                            return Err("left");
                        }
                        match f.read(&mut b) {
                            Ok(0) => break,
                            Ok(n) => c = zip::crc(c, &b[..n]),
                            Err(_) => return Err("locked"),
                        }
                    }
                    *t.crc.get_or_init(|| c)
                }
            };
            // Files from different folders may have the same name.
            let (stem, ext) = t.name.rsplit_once('.').map_or((t.name.as_str(), String::new()), |(s, e)| (s, format!(".{e}")));
            let name = (1..).map(|n| if n == 1 { t.name.clone() } else { format!("{stem} ({n}){ext}") }).find(|n| !l.iter().any(|e| e.name.to_lowercase() == n.to_lowercase())).unwrap_or_default();
            l.push(zip::Entry { name, size: t.size, crc, time: t.stamp / 1000 });
        }
        let l = zip::plan(&l);
        self.now.get().whole.1 = l.iter().map(zip::Part::len).sum();
        Ok(l)
    }
}

/// The sending that belongs to an address, if whoever asks is the device it was meant for.
pub fn by_key(key: &str, ip: IpAddr) -> Option<Arc<Sending>> {
    let l = app().sends.all.get().clone();
    let s = l.iter().find(|s| same(&s.key, key))?.clone();
    s.for_whom(ip).then_some(s)
}
impl Sending {
    /// At home a phone is known by its address there. One that came past the web server says nothing of that, but its packets come from the same network card.
    fn for_whom(&self, ip: IpAddr) -> bool {
        let id = self.device();
        let Some(d) = app().device(&id) else { return false };
        let card = plat::card_behind(ip);
        let same = |a: &IpAddr, c: &Option<String>| *a == ip || (c.is_some() && *c == card);
        if self.now.get().from.iter().any(|(a, c)| same(a, c)) {
            return true;
        }
        let ok = d.ip == ip.to_string() || app().phones().iter().filter(|s| s.device == id && s.road() == Road::Near).filter_map(|s| s.at()).any(|a| same(&a, &plat::card_behind(a)));
        if ok {
            self.now.get().from.push((ip, card));
        }
        ok
    }
}

// ---- on the phone ----

/// Every page of this device, and the window on the PC, hear how things are.
fn tell(device: &str) {
    {
        let _turn = app().turn();
        app().phones().iter().filter(|s| s.device == device).for_each(|s| s.out.json(&json!({"t": "files", "l": list(s)})));
    }
    app().windows_changed();
}
/// What there is for the phone, the newest first. Where others can listen, the address is covered.
pub fn list(to: &Session) -> Vec<Value> {
    let (l, at) = (app().sends.all.get().clone(), home(to));
    l.iter()
        .filter(|s| s.device() == to.device && !matches!(s.state(), State::Coming | State::Left) && (s.alive() || matches!(s.state(), State::Bad(_))))
        .map(|s| {
            let (k, n) = to.covered(&s.key, "files");
            let f: Vec<Value> = s.files.iter().map(|t| json!([t.name, t.size, kind(&t.name)])).collect();
            json!({"id": s.id, "s": s.state().name(), "size": s.size(), "f": f, "k": k, "n": n, "asked": s.asked, "at": at})
        })
        .collect()
}
/// Where a page that did not come from this PC finds it at home, for what the browser over there fetches by itself. A number and not a name, as not every phone finds names.
fn home(to: &Session) -> Option<String> {
    if !to.apart() {
        return None;
    }
    let bits = |a: std::net::Ipv4Addr, b: std::net::Ipv4Addr| (u32::from(a) ^ u32::from(b)).leading_zeros();
    // The first one is the real network card. Another one counts if the phone is in the same network as that.
    let l = plat::addresses();
    let near = match to.at() {
        Some(IpAddr::V4(p)) => l.iter().copied().find(|a| bits(*a, p) >= 24),
        _ => None,
    };
    let port = *app().ports.get().first().unwrap_or(&80);
    near.or(l.first().copied()).map(|a| if port == 80 { format!("http://{a}") } else { format!("http://{a}:{port}") })
}
/// What the window on the PC shows: whom it is for, what it is and how it stands.
pub fn window() -> Value {
    let (l, here) = (app().sends.all.get().clone(), app().phones());
    l.iter()
        .map(|s| {
            let id = s.device();
            let d = app().device(&id);
            let p = s.part(&s.now.get());
            json!({"id": s.id, "to": d.as_ref().map(|d| d.name.as_str()), "tablet": d.as_ref().is_some_and(|d| d.tablet), "on": here.iter().any(|x| x.device == id), "n": s.files.len(), "name": s.files[0].name, "size": s.size(), "s": s.state().name(), "p": p})
        })
        .collect()
}
/// The open question for which device something is, or nothing.
pub fn question() -> Value {
    let (n, first) = {
        let o = app().sends.open.get();
        (o.len(), o.first().and_then(|f| f.file_name()).map(|n| n.to_string_lossy().into_owned()))
    };
    let Some(name) = first else { return Value::Null };
    let to: Vec<Value> = candidates().iter().filter_map(|(id, on)| app().device(id).map(|d| json!({"id": id, "name": d.name, "tablet": d.tablet, "on": on, "seen": d.seen}))).collect();
    json!({"n": n, "name": name, "to": to})
}
/// What a phone says about something that is meant for it: it takes it now, has it, puts it off, or does not want it.
pub fn said(from: &Session, id: &str, what: &str) {
    let Some(s) = find(id).filter(|s| s.device() == from.device) else { return };
    match what {
        "got" if s.alive() => {
            s.set(State::There);
            // The phone has it for certain, so no browser is going to ask once more: the address ends here.
            s.now.get().end = None;
        }
        "back" => {
            let mut n = s.now.get();
            if n.state != State::Going {
                return;
            }
            n.state = State::Waiting;
            n.done.iter_mut().for_each(|d| *d = Sent::default());
            drop(n);
            tell(&from.device);
        }
        "no" => {
            // It is not told twice: the list on the phone has just been emptied by hand.
            let was = s.waits();
            s.set(State::Left);
            if !was {
                app().sends.all.get().retain(|x| x.id != id);
            }
        }
        _ => {}
    }
}
/// Copied in the Explorer, and asked for on the phone. This way it needs no choice.
pub fn copied(to: &Session, files: Vec<PathBuf>) -> Option<String> {
    let l: Vec<PathBuf> = files.into_iter().filter(|f| f.is_file()).take(MOST).collect();
    if to.device.is_empty() || l.is_empty() {
        return None;
    }
    start(&to.device, l, true).map(|s| s.id.clone())
}

/// A piece of a file, for a page that puts it together itself: how phones that are not at home get theirs.
pub fn piece(to: &Arc<Session>, a: Ask) -> Answer {
    let Some(s) = find(a.q("id")).filter(|s| s.device() == to.device && s.alive()) else { return Answer::no(410, "left") };
    if s.state() == State::Coming {
        return Answer::no(409, "come");
    }
    let num = |k: &str| a.q(k).parse::<u64>().unwrap_or(0);
    let (i, from, n) = (num("i") as usize, num("from"), num("n").min(PIECE));
    let mut f = match s.open(i) {
        Ok(f) => f,
        Err(why) => return Answer::no(if why == "locked" { 423 } else { 410 }, why),
    };
    let mut body = Vec::with_capacity(n as usize);
    if f.seek(SeekFrom::Start(from)).and_then(|_| f.by_ref().take(n).read_to_end(&mut body)).is_err() || body.len() as u64 != n.min(s.files[i].size.saturating_sub(from)) {
        return Answer::no(423, "locked");
    }
    // Looking at a small picture in advance is not taking it.
    if a.q("look").is_empty() {
        s.got(Some(i), from, from + body.len() as u64);
    }
    Answer { code: 200, kind: "application/octet-stream", body, keep: crate::asks::Keep::Never }
}
/// A small picture of a photo or a film.
pub fn thumb(to: &Arc<Session>, a: Ask) -> Answer {
    let s = find(a.q("id")).filter(|s| s.device() == to.device && s.alive());
    let t = s.as_ref().and_then(|s| s.files.get(a.q("i").parse::<usize>().unwrap_or(0)));
    match t.filter(|t| kind(&t.name).starts_with("image/") || kind(&t.name).starts_with("video/")).and_then(|t| plat::thumb(&t.path)) {
        Some((kind, body)) => Answer { code: 200, kind, body, keep: crate::asks::Keep::Minutes },
        None => Answer::no(404, ""),
    }
}

/// What a browser calls a file with such a name.
pub fn kind(name: &str) -> &'static str {
    const ALL: &[(&str, &str)] = &[
        ("jpg jpeg jpe jfif", "image/jpeg"), ("png", "image/png"), ("gif", "image/gif"), ("webp", "image/webp"), ("heic", "image/heic"), ("heif", "image/heif"), ("avif", "image/avif"), ("bmp", "image/bmp"), ("tif tiff", "image/tiff"),
        ("mp4 m4v", "video/mp4"), ("mov", "video/quicktime"), ("webm", "video/webm"), ("mkv", "video/x-matroska"), ("avi", "video/x-msvideo"), ("wmv", "video/x-ms-wmv"),
        ("mp3", "audio/mpeg"), ("m4a", "audio/mp4"), ("aac", "audio/aac"), ("wav", "audio/wav"), ("flac", "audio/flac"), ("ogg opus", "audio/ogg"),
        ("pdf", "application/pdf"), ("zip", "application/zip"), ("epub", "application/epub+zip"), ("apk", "application/vnd.android.package-archive"), ("json", "application/json"), ("rtf", "application/rtf"),
        ("doc", "application/msword"), ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"), ("xls", "application/vnd.ms-excel"), ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        ("ppt", "application/vnd.ms-powerpoint"), ("pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"), ("txt log md srt", "text/plain"), ("csv", "text/csv"),
    ];
    let ext = name.rsplit_once('.').map(|x| x.1.to_lowercase()).unwrap_or_default();
    ALL.iter().find(|k| k.0.split(' ').any(|e| e == ext)).map_or("application/octet-stream", |k| k.1)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn stretches() {
        let mut s = Sent::default();
        for (a, b) in [(10, 20), (30, 40), (20, 25), (0, 5), (24, 31), (50, 50)] {
            s.add(a, b);
        }
        assert_eq!((s.parts.clone(), s.sum()), (vec![(0, 5), (10, 40)], 35));
        s.add(0, 60);
        assert_eq!(s.parts, [(0, 60)]);
    }
    #[test]
    fn who_has_all_of_it() {
        let run = |l: &[(char, u64, u64)]| {
            let mut s = Sent::default();
            for &(what, a, b) in l {
                match what {
                    'b' => s.begins(a),
                    '+' => s.add(a, b),
                    _ => s.ends(a, b, what == '.'),
                }
            }
            (s.all(90), s.sum())
        };
        assert_eq!(run(&[('b', 0, 0), ('+', 0, 90), ('.', 0, 90)]), (true, 90), "one connection, from the beginning to the end");
        let broke = [('b', 0, 0), ('+', 0, 90), ('x', 0, 90)];
        assert_eq!(run(&broke), (false, 90), "it broke at the very end, so nobody knows");
        assert_eq!(run(&[&broke[..], &[('b', 70, 0)]].concat()), (false, 70), "the browser goes on from what it has");
        assert_eq!(run(&[&broke[..], &[('b', 70, 0), ('+', 70, 90), ('.', 70, 90)]].concat()), (true, 90), "to the end");
        assert_eq!(run(&[&broke[..], &[('b', 0, 0), ('+', 0, 90), ('.', 0, 90)]].concat()), (true, 90), "or begins anew");
        // Three at the same time, as Chrome on Android does it. Each is cut off a little behind the place where the next one has begun.
        let three = [('b', 0, 0), ('b', 30, 0), ('b', 60, 0), ('+', 0, 20), ('+', 30, 50), ('+', 60, 90), ('.', 60, 90)];
        assert_eq!(run(&three), (false, 70), "the last one is done, the others are not");
        assert_eq!(run(&[&three[..], &[('+', 20, 34), ('x', 0, 34)]].concat()), (false, 80), "the first one as well");
        assert_eq!(run(&[&three[..], &[('+', 20, 34), ('x', 0, 34), ('+', 50, 63), ('x', 30, 63)]].concat()), (true, 90), "and the second");
        // All three break for good, and each is taken up again, without a word on where it is to end.
        let torn = [('b', 0, 0), ('b', 30, 0), ('b', 60, 0), ('+', 0, 20), ('+', 30, 50), ('+', 60, 80), ('x', 0, 20), ('x', 30, 50), ('x', 60, 80), ('b', 15, 0), ('b', 48, 0), ('b', 79, 0)];
        assert_eq!(run(&torn), (false, 15 + 18 + 19), "what was lost on the way does not count");
        assert_eq!(run(&[&torn[..], &[('+', 15, 31), ('x', 15, 31), ('+', 48, 60), ('x', 48, 60)]].concat()), (false, 79), "nearly");
        assert_eq!(run(&[&torn[..], &[('+', 15, 31), ('x', 15, 31), ('+', 48, 60), ('x', 48, 60), ('+', 79, 90), ('.', 79, 90)]].concat()), (true, 90), "all of it");
        assert_eq!(run(&[('b', 0, 0), ('.', 0, 0)]).1, 0);
        assert!(Sent::default().all(0), "an empty file");
    }
    #[test]
    fn kinds() {
        for (n, k) in [("a.JPG", "image/jpeg"), ("b.tar.gz", "application/octet-stream"), ("jpg", "application/octet-stream"), ("page.html", "application/octet-stream"), ("x.svg", "application/octet-stream"), ("ü.pdf", "application/pdf")] {
            assert_eq!(kind(n), k, "{n}");
        }
    }
}
