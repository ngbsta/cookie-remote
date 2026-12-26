//! One direct connection to a phone, encrypted from end to end (WebRTC data channels). Nothing in here runs before the letter that asked for it was
//! opened, so nobody else ever hears a word from it. There are three channels: "talk" for what goes back and forth, "screen" for pictures and
//! "asks" for what is a request of its own on the home network.
use super::stun;
use crate::app::app;
use crate::asks::{self, Answer, Ask};
use crate::link::{In, Msg, Out, Road};
use crate::local::is_local;
use crate::log;
use crate::session::{self, Session};
use crate::util::{hex, pairs, random, unix_ms, Lock};
use crate::{pages, plat};
use serde_json::{json, Value};
use std::collections::{HashMap, VecDeque};
use std::io::{self, Read};
use std::net::{IpAddr, Ipv4Addr, Ipv6Addr, SocketAddr, UdpSocket};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::{mpsc, Arc, Mutex};
use std::time::{Duration, Instant};
use str0m::change::SdpOffer;
use str0m::channel::ChannelId;
use str0m::net::{Protocol, Receive, Transmit};
use str0m::{Candidate, Event, IceConnectionState, Input, Output, Rtc, RtcConfig};

/// Messages are cut into pieces of this size: a long one would hold up everything behind it.
const PIECE: usize = 16_000;
/// So long may it take until the first word. After that a phone has given up.
const PATIENCE: Duration = Duration::from_secs(18);
/// What we look like from outside goes after our answer, in one letter if it is known within this time.
const GATHER: Duration = Duration::from_millis(150);
/// A phone in this house has shown within this time that it is. After that somebody has to be asked.
const GRACE: Duration = Duration::from_millis(1200);
/// So long may it take until the last words have arrived.
const LAST_WORDS: Duration = Duration::from_millis(1500);
/// So long the question in the window counts. A browser does not go on trying for much longer.
const QUESTION: Duration = Duration::from_secs(150);

pub enum Do {
    /// Something arrived: at which of our addresses, from where, and what.
    Packet(usize, SocketAddr, Vec<u8>),
    /// Something was put into the line.
    Wake,
    /// Further addresses of the phone.
    Also(Vec<String>),
    /// Somebody at the PC said yes: it is this phone.
    Open(String),
}

pub struct Job {
    pub sdp: String,
    /// Empty as long as it is not decided who it is.
    pub device: String,
    pub slot: String,
    /// It came with an invitation that is only enough within this house. So first it has to be seen where it is.
    pub look: bool,
    /// Says something to the phone as long as there is no direct connection.
    pub reply: Box<dyn Fn(Value) + Send>,
}
/// A connection that is on its way or stands.
pub struct Handle {
    pub slot: String,
    pub line: Arc<Line>,
    tell: mpsc::Sender<Do>,
}
impl Handle {
    pub fn is_way_of(&self, s: &Session) -> bool {
        std::ptr::addr_eq(Arc::as_ptr(&self.line), Arc::as_ptr(&s.out))
    }
    pub fn tell(&self, d: Do) {
        let _ = self.tell.send(d);
    }
}

#[derive(Default)]
struct Queue {
    small: VecDeque<String>,
    answers: VecDeque<Vec<u8>>,
    /// Those that carry a file. They take what the others leave over.
    files: VecDeque<Vec<u8>>,
    /// Pictures, and how much of the first one is gone already.
    pictures: VecDeque<Vec<u8>>,
    gone: usize,
    /// So many pieces of pictures have gone since something else had its turn.
    turn: u8,
    /// When the last picture came. As long as the live screen is on, a file must not stand in its way.
    shown: Option<Instant>,
    /// Since when it is to end, once the last words have arrived.
    closing: Option<Instant>,
    dead: bool,
}
/// What waits to go out. Small things always go first.
pub struct Line {
    q: Mutex<Queue>,
    tell: Mutex<mpsc::Sender<Do>>,
    told: AtomicBool,
}
impl Line {
    fn put(&self, f: impl FnOnce(&mut Queue)) {
        let mut q = self.q.get();
        if q.dead || q.closing.is_some() || q.small.len() > 4000 {
            return;
        }
        f(&mut q);
        drop(q);
        self.wake();
    }
    fn wake(&self) {
        if !self.told.swap(true, Relaxed) {
            let _ = self.tell.get().send(Do::Wake);
        }
    }
    fn answer(&self, id: u32, kind: u8, b: &[u8]) {
        self.put(|q| q.answers.push_back([&id.to_be_bytes()[..], &[kind], b].concat()));
    }
    fn file(&self, id: u32, kind: u8, b: &[u8]) {
        self.put(|q| q.files.push_back([&id.to_be_bytes()[..], &[kind], b].concat()));
    }
}
impl Out for Line {
    fn text(&self, s: &str) {
        self.put(|q| {
            // The rare long one goes in parts. The first letter says that there is more, or that this was the rest.
            let mut rest = s;
            while rest.len() > PIECE {
                let n = (0..=PIECE).rev().find(|i| rest.is_char_boundary(*i)).unwrap_or(0);
                q.small.push_back(format!("\u{1}{}", &rest[..n]));
                rest = &rest[n..];
            }
            q.small.push_back(if rest.len() == s.len() { rest.into() } else { format!("\u{2}{rest}") });
        });
    }
    fn picture(&self, p: &[u8]) {
        self.put(|q| {
            q.pictures.push_back(p.to_vec());
            q.shown = Some(Instant::now());
        });
    }
    fn forget_pictures(&self) {
        let mut q = self.q.get();
        // The one that has begun has to come to an end, or the phone would mix it up with the next.
        let keep = if q.gone > 0 { 1 } else { 0 };
        q.pictures.truncate(keep);
    }
    fn close(&self) {
        self.q.get().closing.get_or_insert_with(Instant::now);
        self.wake();
    }
    fn kill(&self) {
        self.q.get().dead = true;
        self.wake();
    }
    fn dead(&self) -> bool {
        let q = self.q.get();
        q.dead || q.closing.is_some()
    }
}

/// What comes from the phone, for the session.
struct Ear {
    heard: mpsc::Receiver<Msg>,
    patience: Duration,
}
impl In for Ear {
    fn next(&mut self) -> io::Result<Option<Msg>> {
        match self.heard.recv_timeout(self.patience) {
            Ok(m) => Ok(Some(m)),
            Err(mpsc::RecvTimeoutError::Timeout) => Err(io::ErrorKind::TimedOut.into()),
            Err(mpsc::RecvTimeoutError::Disconnected) => Ok(None),
        }
    }
    fn patience(&mut self, d: Duration) -> io::Result<()> {
        self.patience = d;
        Ok(())
    }
}

/// What a phone hands in with a request, piece by piece as it arrives.
struct Body {
    id: u32,
    line: Arc<Line>,
    parts: mpsc::Receiver<Vec<u8>>,
    now: Vec<u8>,
    at: usize,
    left: u64,
    taken: u64,
    told: u64,
}
impl Read for Body {
    fn read(&mut self, b: &mut [u8]) -> io::Result<usize> {
        while self.at == self.now.len() {
            if self.left == 0 {
                return Ok(0);
            }
            (self.now, self.at) = (self.parts.recv_timeout(Duration::from_secs(30)).map_err(|_| io::Error::from(io::ErrorKind::UnexpectedEof))?, 0);
        }
        let n = b.len().min(self.now.len() - self.at).min(self.left as usize);
        b[..n].copy_from_slice(&self.now[self.at..self.at + n]);
        (self.at, self.left, self.taken) = (self.at + n, self.left - n as u64, self.taken + n as u64);
        // The phone only sends on once this is written down, so nothing piles up here.
        if self.taken - self.told >= PIECE as u64 || self.left == 0 {
            self.told = self.taken;
            self.line.answer(self.id, 3, self.taken.to_string().as_bytes());
        }
        Ok(n)
    }
}

/// How the connection came about, for the journal. No addresses, only what kind they are.
#[derive(Default)]
struct Notes {
    mine: String,
    theirs: String,
    /// Another port for every partner: with such a router hardly anybody gets through.
    strict: bool,
}

struct Peer {
    rtc: Rtc,
    socks: Vec<(SocketAddr, Arc<UdpSocket>)>,
    line: Arc<Line>,
    job: Job,
    /// Our addresses as seen from outside, by the socket.
    seen: Vec<(usize, SocketAddr)>,
    asked: Vec<stun::Id>,
    /// Those of them the phone has not heard of yet, and since when we ask.
    news: Vec<String>,
    since: Instant,
    /// Closed as long as it is not decided whether this phone may come in: the way to it is looked for, but its first word waits here.
    gate: Option<Gate>,
    channels: [Option<ChannelId>; 3],
    session: Option<Arc<Session>>,
    heard: Option<mpsc::Sender<Msg>>,
    /// Requests that are still being handed something.
    bodies: HashMap<u32, mpsc::Sender<Vec<u8>>>,
    from: Option<SocketAddr>,
    /// Where somebody has knocked who knows our letter, and the word that shows it.
    known: Vec<SocketAddr>,
    word: Vec<u8>,
    /// Packets that nothing could be done with.
    faults: u32,
    flow: Flow,
    notes: Notes,
}

struct Gate {
    /// The names and the password of the way that is being looked for. Only who can read our letters knows them.
    names: String,
    password: String,
    /// What we asked at addresses in this house.
    checks: Vec<(stun::Id, usize, SocketAddr)>,
    /// Since when there is a way.
    way: Option<Instant>,
    /// Since when the window asks.
    asking: Option<Instant>,
    waiting: VecDeque<(usize, SocketAddr, Vec<u8>)>,
}

/// How much may be on its way at once: what the network takes in about a twentieth of a second, so that nothing small ever stands behind a long queue.
struct Flow {
    sent: u64,
    done: u64,
    at: Instant,
    busy: bool,
    /// Bytes in a second.
    rate: f64,
    /// The shortest time there and back so far, in ms.
    quick: f64,
}
impl Flow {
    fn new() -> Flow {
        Flow { sent: 0, done: 0, at: Instant::now(), busy: false, rate: 400_000.0, quick: 60.0 }
    }
    /// `held`: something was kept back on purpose, so that it went slowly does not mean that it cannot go faster.
    fn look(&mut self, waiting: usize, ms: u32, held: bool) {
        if ms > 0 {
            self.quick = self.quick.min(ms as f64);
        }
        let t = self.at.elapsed().as_secs_f64();
        if t < 0.05 {
            self.busy &= waiting > 0;
            return;
        }
        let done = self.sent - waiting as u64;
        // Only time in which there was always something to do says how fast it can go.
        if self.busy && waiting > 0 {
            let r = (done - self.done) as f64 / t;
            if r > self.rate || !held {
                self.rate += (r - self.rate) * if r > self.rate { 0.5 } else { 0.2 };
            }
        }
        (self.done, self.at, self.busy) = (done, Instant::now(), waiting > 0);
    }
    fn room(&self) -> usize {
        (self.rate * (0.055 + self.quick / 1000.0)).clamp(20_000.0, 480_000.0) as usize
    }
    /// The same for what is not to be noticed: the line is full, but nothing stands before it.
    fn tight(&self) -> usize {
        (self.rate * (0.006 + self.quick / 1000.0)).clamp(17_000.0, 480_000.0) as usize
    }
}

pub fn start(job: Job) -> Option<Handle> {
    let (tell, rx) = mpsc::channel();
    let line = Arc::new(Line { q: Mutex::default(), tell: Mutex::new(tell.clone()), told: AtomicBool::new(false) });
    let h = Handle { slot: job.slot.clone(), line: line.clone(), tell: tell.clone() };
    std::thread::Builder::new().name("peer".into()).stack_size(1 << 20).spawn(move || run(job, line, tell, rx)).ok()?;
    Some(h)
}

/// Our addresses: those at home, and the ones that everything else takes when it leaves this PC. Behind a VPN these are not the same.
/// Asking a socket for the way does not send anything.
fn ways_out() -> Vec<IpAddr> {
    let way = |from: IpAddr, to: IpAddr| UdpSocket::bind((from, 0)).and_then(|s| s.connect((to, 9)).and_then(|_| s.local_addr())).ok().map(|a| a.ip()).filter(|a| !a.is_loopback() && !a.is_unspecified());
    let mut v: Vec<IpAddr> = plat::addresses().into_iter().filter(|a| !a.is_link_local()).map(IpAddr::V4).take(4).collect();
    for a in [way(Ipv4Addr::UNSPECIFIED.into(), Ipv4Addr::new(1, 1, 1, 1).into()), way(Ipv6Addr::UNSPECIFIED.into(), Ipv6Addr::new(0x2606, 0x4700, 0x4700, 0, 0, 0, 0, 0x1111).into())].into_iter().flatten() {
        if !v.contains(&a) {
            v.push(a);
        }
    }
    v
}

/// A socket for each of our addresses, and a thread that listens at it.
fn sockets(tell: &mpsc::Sender<Do>, line: &Arc<Line>) -> Vec<(SocketAddr, Arc<UdpSocket>)> {
    let mut v: Vec<(SocketAddr, Arc<UdpSocket>)> = Vec::new();
    for ip in ways_out() {
        let Ok(s) = UdpSocket::bind((ip, 0)) else { continue };
        let Ok(at) = s.local_addr() else { continue };
        let k = socket2::SockRef::from(&s);
        let _ = (k.set_recv_buffer_size(1 << 20), k.set_send_buffer_size(1 << 20), s.set_read_timeout(Some(Duration::from_millis(700))));
        let (s, i, tell, line) = (Arc::new(s), v.len(), tell.clone(), line.clone());
        v.push((at, s.clone()));
        let _ = std::thread::Builder::new().name("udp".into()).stack_size(128 << 10).spawn(move || {
            let mut b = [0u8; 2048];
            while !line.q.get().dead {
                // Windows reports here that somebody else was not at home. That is no reason to stop.
                if let Ok((n, from)) = s.recv_from(&mut b) {
                    if tell.send(Do::Packet(i, from, b[..n].to_vec())).is_err() {
                        break;
                    }
                }
            }
        });
    }
    v
}

fn run(job: Job, line: Arc<Line>, tell: mpsc::Sender<Do>, rx: mpsc::Receiver<Do>) {
    struct Over(Arc<Line>);
    impl Drop for Over {
        fn drop(&mut self) {
            self.0.kill();
        }
    }
    let _over = Over(line.clone());
    // What a phone sends has been through somebody's hands. Whatever is wrong with it ends here.
    let rtc = RtcConfig::new().clear_codecs().set_sctp_max_message_size(65_536).set_sctp_max_buffered_amount(512 << 10).build(Instant::now());
    let socks = sockets(&tell, &line);
    let mut p = Peer { rtc, socks, line, job, seen: Vec::new(), asked: Vec::new(), news: Vec::new(), since: Instant::now(), gate: None, channels: [None; 3], session: None, heard: None, bodies: HashMap::new(), from: None, known: Vec::new(), word: Vec::new(), faults: 0, flow: Flow::new(), notes: Notes::default() };
    if let Err(e) = p.answer() {
        app().event("far-failed", &[&e]);
        return;
    }
    p.live(&rx);
    if p.gate.is_some() {
        app().remote.left(&p.job.slot);
    }
    // Whoever still listens at the other end hears that it is over, instead of waiting for a silence.
    let _ = p.rtc.close();
    for _ in 0..8 {
        match p.rtc.poll_output() {
            Ok(Output::Transmit(t)) => p.send(&t),
            Ok(Output::Event(_)) => {}
            _ => break,
        }
    }
}

impl Peer {
    /// Answers the phone at once with our addresses here. What they are from outside is asked at the same time, and told as soon as it is known: at home nobody has to wait for that.
    fn answer(&mut self) -> Result<(), String> {
        for (at, _) in &self.socks {
            Candidate::host(*at, "udp").ok().map(|c| self.rtc.add_local_candidate(c).is_some());
        }
        let servers = super::servers();
        for (at, s) in &self.socks {
            for to in servers.iter().filter(|t| t.is_ipv4() == at.is_ipv4()) {
                let id = random();
                self.asked.push(id);
                let _ = s.send_to(&stun::question(&id), to);
            }
        }
        let offer = SdpOffer::from_sdp_string(&self.job.sdp).map_err(|e| format!("offer: {e}"))?;
        self.notes.theirs = kinds(self.job.sdp.lines());
        let answer = self.rtc.sdp_api().accept_offer(offer).map_err(|e| format!("answer: {e}"))?.to_sdp_string();
        self.notes.mine = kinds(answer.lines());
        let line = |s: &str, k: &str| s.lines().find_map(|l| l.trim().strip_prefix(k)).unwrap_or_default().to_string();
        let mine = line(&answer, "a=ice-ufrag:");
        self.word = if mine.is_empty() { Vec::new() } else { format!("{mine}:").into_bytes() };
        if self.job.look {
            let names = format!("{}:{mine}", line(&self.job.sdp, "a=ice-ufrag:"));
            self.gate = Some(Gate { names, password: line(&self.job.sdp, "a=ice-pwd:"), checks: Vec::new(), way: None, asking: None, waiting: VecDeque::new() });
        }
        (self.job.reply)(json!({"sdp": answer}));
        log::line("remote", &format!("{} wants in: addresses here {}, there {}", self.who(), self.notes.mine, self.notes.theirs));
        Ok(())
    }
    fn who(&self) -> String {
        if self.gate.is_some() { "a new phone".into() } else { log::who(&self.job.device) }
    }
    /// Whether this was the answer to one of our questions about our address.
    fn outside(&mut self, i: usize, b: &[u8]) -> bool {
        let Some((id, at)) = stun::answer(b) else { return false };
        let Some(k) = self.asked.iter().position(|a| *a == id) else { return false };
        self.asked.swap_remove(k);
        let base = self.socks[i].0;
        self.notes.strict |= self.seen.iter().any(|(j, a)| *j == i && *a != at);
        if at != base && !self.seen.contains(&(i, at)) {
            self.seen.push((i, at));
            if let Some(c) = Candidate::server_reflexive(at, base, "udp").ok().and_then(|c| self.rtc.add_local_candidate(c).map(Candidate::to_sdp_string)) {
                self.notes.mine += &kinds([c.as_str()].into_iter());
                self.news.push(c);
            }
        }
        true
    }
    fn live(&mut self, rx: &mpsc::Receiver<Do>) {
        let t0 = Instant::now();
        let mut found = false;
        loop {
            let Some(until) = self.settle() else { return };
            if !self.news.is_empty() && (self.asked.is_empty() || self.since.elapsed() > GATHER) {
                (self.job.reply)(json!({"also": std::mem::take(&mut self.news)}));
            }
            if !self.watch() {
                return;
            }
            if !found && self.session.is_some() {
                found = true;
                log::line("remote", &format!("{}: the two found each other after {} ms", self.who(), t0.elapsed().as_millis()));
            }
            if self.session.is_none() && t0.elapsed() > PATIENCE && self.gate.as_ref().is_none_or(|g| g.asking.is_none()) {
                // The phone says why on its screen, this is for the PC.
                let name = app().device(&self.job.device).map_or(String::new(), |d| d.name);
                app().event(if self.notes.strict { "far-strict" } else { "far-none" }, &[&name]);
                return;
            }
            match self.pump() {
                Some(true) => continue,
                Some(false) => {}
                None => return,
            }
            let left = until.saturating_duration_since(Instant::now()).min(Duration::from_millis(100));
            let mut next = if left.is_zero() { rx.try_recv().ok() } else { rx.recv_timeout(left).ok() };
            if next.is_none() && self.rtc.handle_input(Input::Timeout(Instant::now())).is_err() {
                return;
            }
            for _ in 0..64 {
                let Some(d) = next else { break };
                self.take(d);
                // What came in has to be worked off before there is room for more.
                if self.settle().is_none() {
                    return;
                }
                next = rx.try_recv().ok();
            }
            if let Some(d) = next {
                self.take(d);
            }
        }
    }
    /// Sends what wants to go out and looks at what has happened, until there is nothing left. Says when it wants to be asked again, or nothing if it is over.
    fn settle(&mut self) -> Option<Instant> {
        loop {
            match self.rtc.poll_output() {
                Ok(Output::Timeout(t)) => return Some(t).filter(|_| self.faults < 100),
                Ok(Output::Transmit(t)) => self.send(&t),
                Ok(Output::Event(e)) => {
                    if !self.event(e) {
                        return None;
                    }
                }
                Err(e) => {
                    app().events.add("far-failed", &[&e.to_string()]);
                    return None;
                }
            }
        }
    }
    fn send(&self, t: &Transmit) {
        if let Some((_, s)) = self.socks.iter().find(|s| s.0 == t.source) {
            let _ = s.send_to(&t.contents, t.destination);
        }
    }
    fn take(&mut self, d: Do) {
        match d {
            Do::Packet(i, from, b) => {
                if self.outside(i, &b) {
                    return;
                }
                if self.proof(i, from, &b) {
                    return;
                }
                if b.is_empty() || (b[0] > 3 && !self.known.contains(&from)) {
                    return;
                }
                if let Some(g) = self.gate.as_mut().filter(|_| b[0] > 3) {
                    // It wants to speak already. What it says is kept, and answered once it is in.
                    if g.waiting.len() > 24 {
                        g.waiting.pop_front();
                    }
                    g.waiting.push_back((i, from, b));
                    return;
                }
                let Ok(contents) = b.as_slice().try_into() else { return };
                if b[0] > 3 {
                    // Everything but the search for a way is only heard from where somebody knew the word that stands in our letter. Whoever else finds this
                    // address cannot even disturb.
                    if self.from != Some(from) {
                        self.from = Some(from);
                        self.moved();
                    }
                } else if self.known.len() < 40 && !self.known.contains(&from) && !self.word.is_empty() && b.windows(self.word.len()).any(|w| w == self.word) {
                    self.known.push(from);
                    self.question(i, from);
                }
                let r = Receive { proto: Protocol::Udp, source: from, destination: self.socks[i].0, contents };
                self.faults += self.rtc.handle_input(Input::Receive(Instant::now(), r)).is_err() as u32;
            }
            Do::Wake => {}
            Do::Open(d) => self.open(d),
            Do::Also(l) => {
                self.notes.theirs += &kinds(l.iter().map(String::as_str));
                l.iter().filter_map(|c| Candidate::from_sdp_string(c).ok()).for_each(|c| self.rtc.add_remote_candidate(c));
            }
        }
    }
    /// Somebody knocked who knows our letter, from what looks like an address in this house. So we ask there, and only who really is there can answer.
    fn question(&mut self, i: usize, at: SocketAddr) {
        let Some(g) = self.gate.as_mut().filter(|_| at.is_ipv4() && is_local(at.ip())) else { return };
        let id: stun::Id = random();
        g.checks.push((id, i, at));
        let _ = self.socks[i].1.send_to(&stun::check(&id, &g.names, &g.password), at);
    }
    /// Whether this was the answer to that.
    fn proof(&mut self, i: usize, from: SocketAddr, b: &[u8]) -> bool {
        let Some(g) = &self.gate else { return false };
        let Some((id, _)) = stun::answer(b) else { return false };
        if !g.checks.contains(&(id, i, from)) || !stun::is_signed(b, &g.password) {
            return false;
        }
        // The network it came through is the one that counts: this PC may be in others as well, a VPN for example.
        if app().nets.house(self.socks[i].0.ip(), from.ip()) {
            if let Some(d) = app().remote.proven(&self.job.slot, from.ip()) {
                log::line("remote", "it is in this house: no question");
                self.open(d);
            }
        }
        true
    }
    /// Looks after the gate. False if nobody has answered the question in time.
    fn watch(&mut self) -> bool {
        let Some(g) = &mut self.gate else { return true };
        if let Some(t) = g.asking {
            if t.elapsed() > QUESTION {
                (self.job.reply)(json!({"no": "used"}));
                return false;
            }
            return true;
        }
        // It wants to speak, so there is a way.
        if g.way.is_none() && !g.waiting.is_empty() {
            g.way = Some(Instant::now());
        }
        if g.way.is_none_or(|t| t.elapsed() <= GRACE) {
            return true;
        }
        g.asking = Some(Instant::now());
        app().remote.unsure(&self.job.slot);
        true
    }
    /// It may come in, as this device: now its words are heard.
    fn open(&mut self, device: String) {
        let Some(g) = self.gate.take() else { return };
        self.job.device = device;
        g.waiting.into_iter().for_each(|(i, from, b)| self.take(Do::Packet(i, from, b)));
    }
    /// Whether the phone is at home: at an address of our own network, or behind the same router as we are.
    fn road(&self) -> Road {
        let Some(from) = self.from.map(|a| a.ip()) else { return Road::Far };
        let same = |a: &IpAddr| match (a, &from) {
            (IpAddr::V6(a), IpAddr::V6(b)) => a.segments()[..4] == b.segments()[..4],
            (a, b) => a == b,
        };
        if is_local(from) || self.seen.iter().map(|s| s.1.ip()).chain(self.socks.iter().map(|s| s.0.ip())).any(|a| same(&a)) { Road::Near } else { Road::Far }
    }
    fn moved(&self) {
        let Some(s) = &self.session else { return };
        s.set_at(self.from.map(|a| a.ip()));
        let r = self.road();
        if s.set_road(r) {
            s.out.json(&json!({"t": "road", "v": r.name()}));
            app().windows_changed();
        }
    }
    /// False if it is over.
    fn event(&mut self, e: Event) -> bool {
        match e {
            Event::IceConnectionStateChange(IceConnectionState::Disconnected) => return false,
            Event::ChannelOpen(id, label) => {
                let Some(i) = ["talk", "screen", "asks"].iter().position(|l| *l == label) else { return true };
                self.channels[i] = Some(id);
                if self.channels.iter().all(Option::is_some) && self.session.is_none() {
                    self.begin();
                }
            }
            Event::ChannelClose(id) => return self.channels[0] != Some(id),
            Event::ChannelData(d) => {
                if Some(d.id) == self.channels[0] {
                    if let (Some(h), Ok(t)) = (&self.heard, String::from_utf8(d.data)) {
                        let _ = h.send(Msg::Text(t));
                    }
                } else if Some(d.id) == self.channels[2] {
                    self.ask(&d.data);
                }
            }
            _ => {}
        }
        true
    }
    /// All channels stand: from here on it is a phone like any other.
    fn begin(&mut self) {
        let (tx, heard) = mpsc::channel();
        let ses = Session::new(self.line.clone(), &self.job.device, hex(&random::<16>()), String::new());
        ses.set_road(self.road());
        ses.set_at(self.from.map(|a| a.ip()));
        ses.untried(app().remote.untried(&self.job.slot).then(|| self.job.slot.clone()));
        (self.session, self.heard) = (Some(ses.clone()), Some(tx));
        let new = app().device(&self.job.device).is_some_and(|d| d.made + 60_000 > unix_ms() && d.keys.is_empty() && d.far.len() < 2);
        let icon = app().remote.untried(&self.job.slot);
        let (device, slot, road) = (self.job.device.clone(), self.job.slot.clone(), self.road().name());
        let _ = std::thread::Builder::new().name("far".into()).stack_size(512 << 10).spawn(move || {
            let last = || super::may(&device, &slot);
            let _ = session::serve(ses, &mut Ear { heard, patience: Duration::from_secs(10) }, last, json!({"road": road, "new": new, "icon": icon, "v": crate::link::SPOKEN, "min": crate::link::OLDEST}));
        });
    }
    /// A request: its number, what this piece of it is, and the piece.
    fn ask(&mut self, b: &[u8]) {
        let (Some(ses), Some((id, rest))) = (self.session.clone().filter(|s| !s.out.dead()), b.split_first_chunk::<4>()) else { return };
        let (id, Some((kind, b))) = (u32::from_be_bytes(*id), rest.split_first()) else { return };
        match kind {
            0 if self.bodies.len() < 24 => {
                let v: Value = serde_json::from_slice(b).unwrap_or_default();
                let (tx, parts) = mpsc::channel();
                let size = v["size"].as_u64();
                self.bodies.retain(|_, t| t.send(Vec::new()).is_ok());
                self.bodies.insert(id, tx);
                let line = self.line.clone();
                let _ = std::thread::Builder::new().name("ask".into()).stack_size(512 << 10).spawn(move || {
                    let mut body = Body { id, line: line.clone(), parts, now: Vec::new(), at: 0, left: size.unwrap_or(0), taken: 0, told: 0 };
                    let path = v["p"].as_str().unwrap_or_default();
                    let a = reply(&ses, path, size, &mut body);
                    let say = |kind, b: &[u8]| if path.starts_with("/get?") { line.file(id, kind, b) } else { line.answer(id, kind, b) };
                    say(0, json!({"code": a.code, "kind": a.kind, "size": a.body.len()}).to_string().as_bytes());
                    a.body.chunks(PIECE).for_each(|c| say(1, c));
                });
            }
            1 => {
                if let Some(t) = self.bodies.get(&id) {
                    let _ = t.send(b.to_vec());
                }
            }
            // The phone does not want it any more.
            _ => drop(self.bodies.remove(&id)),
        }
    }
    /// Puts into the channels what they take without delay. Some(true) if it did anything, None once it is over.
    fn pump(&mut self) -> Option<bool> {
        self.line.told.store(false, Relaxed);
        {
            // The other end may not want to hear that it is over. It does not get to decide that.
            let q = self.line.q.get();
            if q.dead || q.closing.is_some_and(|t| t.elapsed() > LAST_WORDS) {
                return None;
            }
        }
        let [Some(talk), Some(screen), Some(asks)] = self.channels else { return Some(false) };
        let mut did = false;
        loop {
            let waiting: usize = self.channels.iter().flatten().filter_map(|c| self.rtc.channel(*c).map(|mut c| c.buffered_amount())).sum();
            let mut q = self.line.q.get();
            let held = !q.files.is_empty() && q.shown.is_some_and(|t| t.elapsed() < Duration::from_millis(400));
            self.flow.look(waiting, self.session.as_ref().map_or(0, |s| s.ms.load(Relaxed)), held);
            let files = !q.files.is_empty() && waiting <= if held { self.flow.tight() } else { self.flow.room() };
            if q.dead {
                return None;
            }
            let mut put = |id, binary, b: &[u8]| self.rtc.channel(id).is_some_and(|mut c| c.write(binary, b).unwrap_or(false));
            let n = if let Some(s) = q.small.front() {
                let n = s.len();
                if !put(talk, false, s.as_bytes()) {
                    return Some(did);
                }
                q.small.pop_front();
                n
            } else if q.closing.is_some() {
                // The last words have arrived, then it is over.
                return if waiting == 0 { None } else { Some(did) };
            } else if waiting > self.flow.room() || (q.answers.is_empty() && !files && q.pictures.is_empty()) {
                return Some(did);
            } else if q.pictures.is_empty() || (q.turn > 0 && !q.answers.is_empty()) || (q.turn > 7 && files) {
                // A small picture that somebody waits for goes before a file, and the live screen before both, but never so that nothing else moves on.
                let l = if q.answers.is_empty() { &mut q.files } else { &mut q.answers };
                let n = l[0].len();
                if !put(asks, true, &l[0]) {
                    return Some(did);
                }
                l.pop_front();
                q.turn = 0;
                n
            } else {
                let (p, at) = (&q.pictures[0], q.gone);
                let end = (at + PIECE).min(p.len());
                if !put(screen, true, &[&[(end == p.len()) as u8][..], &p[at..end]].concat()) {
                    return Some(did);
                }
                let last = end == p.len();
                q.gone = if last { 0 } else { end };
                if last {
                    q.pictures.pop_front();
                }
                q.turn = q.turn.saturating_add(1);
                end - at
            };
            self.flow.sent += n as u64;
            did = true;
        }
    }
}

/// What kinds of addresses there are in a letter: at home, seen from outside, of the long kind.
fn kinds<'a>(l: impl Iterator<Item = &'a str>) -> String {
    let mut o = String::new();
    for c in l.filter_map(|l| l.split_once("candidate:")).map(|c| c.1.split(' ').collect::<Vec<_>>()).filter(|c| c.len() > 7) {
        o.push(if c[7] == "host" { 'h' } else { 's' });
        o.push(if c[4].contains(':') { '6' } else { '4' });
    }
    if o.is_empty() { "-".into() } else { o }
}

fn reply(from: &Arc<Session>, path: &str, size: Option<u64>, body: &mut Body) -> Answer {
    let (path, query) = path.split_once('?').unwrap_or((path, ""));
    let query = pairs(query);
    // The word that it is an icon comes through another channel and may be a moment behind.
    let end = Instant::now() + Duration::from_secs(3);
    while path != "/" && from.is_untried() && Instant::now() < end {
        std::thread::sleep(Duration::from_millis(15));
    }
    if path != "/" && from.is_untried() {
        return Answer::no(404, "");
    }
    if path == "/" {
        // The page itself, for the little one that stands on the internet.
        let p = pages::phone_alone();
        return Answer { code: 200, kind: "text/html", body: if query.contains_key("plain") { p.html() } else { p.gz.clone() }, keep: asks::Keep::Never };
    }
    asks::answer(Ask { from: Some(from.clone()), post: size.is_some(), size, body, path, query: &query }).unwrap_or_else(|| Answer::no(404, ""))
}
