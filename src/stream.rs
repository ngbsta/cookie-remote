//! The live screen: watches a monitor and sends each phone just what changed, as fast as that phone can take it.
use crate::app::app;
use crate::jpeg::{Encoder, Rect};
use crate::link::Road;
use crate::plat;
use crate::session::Session;
use crate::tally::{Seen, Tally};
use crate::thrift::{self, Thrift};
use crate::tiles::Tiles;
use crate::util::Lock;
use serde_json::{json, Value};
use std::collections::{HashSet, VecDeque};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

/// Shortest time between two pictures: phones show 60 a second.
const FRAME: Duration = Duration::from_micros(15_600);
/// How long something has to stand still before it is sent again in fine quality.
const STILL: u32 = 170;

/// Part of a monitor and the size it is wanted in. Also what a capture source needs to know.
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Area {
    pub key: u64,
    pub x: usize,
    pub y: usize,
    pub sw: usize,
    pub sh: usize,
    pub w: usize,
    pub h: usize,
}

struct Wish {
    /// Chosen by the phone, so it knows which of its views a picture belongs to.
    view: u32,
    r: [f64; 4],
    w: usize,
    h: usize,
    tier: usize,
}

struct State {
    wish: Wish,
    /// Counts up when the wish changes.
    asked: u32,
}

pub struct View {
    on: AtomicBool,
    s: Mutex<State>,
    seen: Mutex<VecDeque<(u32, Instant)>>,
}
impl Default for View {
    fn default() -> Self {
        View { on: AtomicBool::new(false), s: Mutex::new(State { wish: Wish { view: 0, r: [0.0, 0.0, 1.0, 1.0], w: 1280, h: 720, tier: 1 }, asked: 0 }), seen: Mutex::default() }
    }
}
impl View {
    pub fn live(&self) -> bool {
        self.on.load(Relaxed)
    }
}

pub fn stop(s: &Session) {
    if s.view.on.swap(false, Relaxed) {
        app().windows_changed();
    }
}
pub fn seen(s: &Session, id: u32) {
    let mut q = s.view.seen.get();
    if q.len() < 200 {
        q.push_back((id, Instant::now()));
    }
}
pub fn refresh(s: &Session) {
    s.view.s.get().asked += 1;
    follow(s);
}
pub fn configure(s: &Session, v: &Value) {
    if v["on"] == false {
        return stop(s);
    }
    {
        let mut st = s.view.s.get();
        let f = |i: usize, d: f64| v["r"][i].as_f64().unwrap_or(d).clamp(0.0, 1.0);
        let mut r = [f(0, 0.0), f(1, 0.0), f(2, 1.0), f(3, 1.0)];
        if r[2] - r[0] < 0.02 || r[3] - r[1] < 0.02 {
            r = [0.0, 0.0, 1.0, 1.0];
        }
        st.wish = Wish { view: v["v"].as_u64().unwrap_or(0) as u32, r, w: v["w"].as_u64().unwrap_or(1280).clamp(64, 4096) as usize, h: v["h"].as_u64().unwrap_or(720).clamp(64, 4096) as usize, tier: v["q"].as_u64().unwrap_or(1).min(2) as usize };
        st.asked += 1;
    }
    if !s.view.on.swap(true, Relaxed) {
        s.view.seen.get().clear();
        app().windows_changed();
    }
    follow(s);
}
/// Every monitor that is looked at has a thread of its own. Starts the one this phone needs now.
pub fn follow(s: &Session) {
    if !s.view.live() {
        return;
    }
    let mon = s.screen();
    let mut run = RUNNING.get();
    if run.get_or_insert_with(HashSet::new).insert(mon) {
        drop(run);
        if crate::util::forever("screen", 1024, move || watch(mon)).is_err() {
            RUNNING.get().get_or_insert_with(HashSet::new).remove(&mon);
        }
    }
}

static RUNNING: Mutex<Option<HashSet<usize>>> = Mutex::new(None);

fn viewers(mon: usize) -> Vec<Arc<Session>> {
    app().phones().into_iter().filter(|s| s.view.live() && s.screen() == mon).collect()
}

/// (quality in motion, lowest quality on a slow network, fine quality, fine quality with full colour)
const TIERS: [(u8, u8, u8, bool); 3] = [(62, 38, 84, false), (74, 42, 91, false), (84, 56, 95, true)];

/// A picture that has gone out and has not been answered yet.
struct Flight {
    id: u32,
    /// When it was taken off the screen, and when it was ready to go.
    begun: Instant,
    sent: Instant,
    size: usize,
    /// None if nothing had moved.
    quality: Option<u8>,
}

/// What the watching thread knows about one phone.
struct Eye {
    /// Whose it is, for the log.
    whose: Arc<Session>,
    tally: Tally,
    /// Only if it is not at home.
    thrift: Option<Thrift>,
    asked: u32,
    view: u32,
    tier: usize,
    area: Area,
    tiles: Tiles,
    id: u32,
    flight: VecDeque<Flight>,
    next: Instant,
    /// Fastest answer seen lately, in ms: how long a picture takes when nothing is in its way.
    quick: f64,
    slow: f64,
    quality: f64,
    good: u32,
    cursor: Option<plat::Cursor>,
    shapes: HashSet<u64>,
}

impl Eye {
    fn new(whose: Arc<Session>) -> Self {
        Eye {
            whose, tally: Tally::new(Instant::now()),
            thrift: None, asked: 0, view: 0, tier: 1, area: Area { key: 0, x: 0, y: 0, sw: 1, sh: 1, w: 0, h: 0 }, tiles: Tiles::new(1, 1), id: 0, flight: VecDeque::new(), next: Instant::now(),
            quick: 30.0, slow: 0.0, quality: 0.0, good: 0, cursor: None, shapes: HashSet::new(),
        }
    }
    fn follow(&mut self, s: &Session, m: &plat::Monitor) {
        let far = s.road() == Road::Far;
        if far != self.thrift.is_some() {
            (self.thrift, self.quality, self.asked) = (far.then(|| Thrift::new(1, Instant::now())), 0.0, u32::MAX);
        }
        let st = s.view.s.get();
        if st.asked == self.asked {
            return;
        }
        self.asked = st.asked;
        let w = &st.wish;
        let (mw, mh) = (m.w as f64, m.h as f64);
        let (x, y) = ((w.r[0] * mw).floor() as usize, (w.r[1] * mh).floor() as usize);
        let (sw, sh) = (((w.r[2] * mw).ceil() as usize).min(m.w as usize) - x, ((w.r[3] * mh).ceil() as usize).min(m.h as usize) - y);
        let k = (w.w as f64 / sw as f64).min(w.h as f64 / sh as f64).min(1.0) * self.thrift.as_ref().map_or(1.0, Thrift::scale);
        self.area = Area { key: s.id, x, y, sw, sh, w: ((sw as f64 * k).round() as usize).max(16), h: ((sh as f64 * k).round() as usize).max(16) };
        self.view = w.view;
        if self.tier != w.tier || self.quality == 0.0 {
            self.tier = w.tier;
            self.quality = if self.thrift.is_some() { TIERS[w.tier].1 } else { TIERS[w.tier].0 } as f64;
        }
        if let Some(t) = &mut self.thrift {
            t.follow(w.tier);
        }
        self.tiles = Tiles::new(self.area.w, self.area.h);
        self.next = Instant::now();
    }
    fn answers(&mut self, s: &Session) {
        let mut q = s.view.seen.get();
        while let Some((id, t)) = q.pop_front() {
            while let Some(f) = self.flight.pop_front() {
                if f.id.wrapping_sub(id) as i32 > 0 {
                    self.flight.push_front(f);
                    break;
                }
                if f.id == id {
                    let since = |from: Instant| t.duration_since(from).as_secs_f64() * 1000.0;
                    let ms = since(f.sent);
                    self.quick = if ms < self.quick { ms } else { self.quick + (ms - self.quick) * 0.01 };
                    self.slow += (ms - self.slow) * 0.15;
                    if let Some(t) = &mut self.thrift {
                        t.seen(f.size, ms, self.quick);
                    }
                    self.tally.seen(Seen { ms: since(f.begun), bytes: f.size, quality: f.quality }, t);
                }
            }
        }
        drop(q);
        // A phone that stopped answering: forget what was under way and start again with a whole picture.
        if self.flight.front().is_some_and(|f| f.sent.elapsed() > Duration::from_secs(3)) {
            self.flight.clear();
            self.tiles.all();
            s.out.forget_pictures();
        }
    }
    /// Whether another picture may go out: enough of them to fill the time an answer takes, no more, or they would queue up.
    fn room(&self) -> bool {
        let sent: usize = self.flight.iter().map(|f| f.size).sum();
        self.flight.len() < ((self.quick / 16.0).ceil() as usize + 1).clamp(2, 4) && self.thrift.as_ref().is_none_or(|t| self.flight.is_empty() || (sent as f64) < t.budget() * 0.2)
    }
    /// Answers taking much longer than they could means the network is full: smaller pictures, and slowly back up again.
    fn tune(&mut self) {
        let (top, low, ..) = TIERS[self.tier];
        if self.slow > self.quick * 2.0 + 22.0 {
            self.quality = (self.quality - 3.0).max(low as f64);
            self.slow *= 0.8;
            self.good = 0;
        } else if self.slow < self.quick * 1.4 + 9.0 {
            self.good += 1;
            if self.good > 24 {
                self.good = 0;
                self.quality = (self.quality + 2.0).min(top as f64);
            }
        }
    }
    /// What moved has gone out. At home the network decides how fine the next one is, from afar what this one cost.
    fn paid(&mut self) {
        let (top, low, ..) = TIERS[self.tier];
        if let (Some(t), Some(f)) = (&mut self.thrift, self.flight.back()) {
            if t.paid(f.size, &mut self.quality, (top as f64, low as f64), Instant::now()) {
                self.asked = u32::MAX;
            }
        }
    }
    /// Nothing moves. True if the picture is about to come in another size.
    fn still(&mut self) -> bool {
        let points = self.area.w * self.area.h;
        let grows = self.flight.is_empty() && self.thrift.as_mut().is_some_and(|t| t.still(points, Instant::now()));
        if grows {
            self.asked = u32::MAX;
        }
        grows
    }
    /// How long to wait after a picture of this size.
    fn rest(&self, bytes: usize) -> Duration {
        self.thrift.as_ref().map_or(FRAME - Duration::from_millis(3), |t| t.rest(bytes))
    }
}

impl Drop for Eye {
    /// Nobody looks any more.
    fn drop(&mut self) {
        let a = self.area;
        if let Some(l) = self.tally.line(Instant::now(), self.whose.road().name(), (a.w, a.h), self.tier, TIERS[self.tier].0) {
            crate::log::line("screen", &format!("{} looked for {l}", crate::log::who(&self.whose.device)));
        }
    }
}

fn watch(mon: usize) {
    let mut cap: Option<(plat::Monitor, plat::Capture)> = None;
    let mut eyes: Vec<(u64, Eye)> = Vec::new();
    let mut enc: Vec<Encoder> = (0..std::thread::available_parallelism().map(|n| n.get()).unwrap_or(2).clamp(1, 3)).map(|_| Encoder::new()).collect();
    let t0 = Instant::now();
    let mut told = 0;
    loop {
        let vs = viewers(mon);
        if vs.is_empty() {
            // Leave under the lock, so a phone that turns up right now starts a new thread.
            let mut run = RUNNING.get();
            if viewers(mon).is_empty() {
                run.get_or_insert_with(HashSet::new).remove(&mon);
                return;
            }
            continue;
        }
        eyes.retain(|e| vs.iter().any(|s| s.id == e.0));
        let Some(m) = plat::monitors().get(mon).cloned() else {
            std::thread::sleep(Duration::from_millis(200));
            continue;
        };
        if cap.as_ref().is_none_or(|c| c.0 != m) {
            match plat::Capture::new(&m) {
                Ok(c) => {
                    if let Some(why) = c.slow_way() {
                        if told != 1 {
                            told = 1;
                            app().event("screen-gdi", &[&why]);
                        }
                    } else {
                        told = 0;
                    }
                    cap = Some((m.clone(), c));
                    for e in &mut eyes {
                        e.1.asked = u32::MAX;
                    }
                }
                Err(e) => {
                    if told != 2 && !e.is_empty() {
                        told = 2;
                        app().event("screen-failed", &[&e]);
                    }
                    vs.iter().for_each(|s| s.out.json(&json!({"t": "noscreen"})));
                    std::thread::sleep(Duration::from_millis(700));
                    continue;
                }
            }
        }
        let c = &mut cap.as_mut().expect("capture").1;
        for s in &vs {
            if !eyes.iter().any(|e| e.0 == s.id) {
                eyes.push((s.id, Eye::new(s.clone())));
            }
            let e = &mut eyes.iter_mut().find(|e| e.0 == s.id).expect("eye").1;
            e.follow(s, &m);
            e.answers(s);
        }
        // Something is waiting to go out: look again soon. Otherwise the next change wakes this up.
        let now = Instant::now();
        let wait = eyes
            .iter()
            .map(|(_, e)| {
                if e.tiles.stale() {
                    if e.room() { e.next.saturating_duration_since(now) } else { Duration::from_millis(3) }
                } else if e.tiles.rough() || !e.flight.is_empty() {
                    Duration::from_millis(12)
                } else {
                    Duration::from_millis(40)
                }
            })
            .min()
            .unwrap_or(FRAME);
        let news = match c.next(wait) {
            Ok(n) => n,
            Err(_) => {
                cap = None;
                std::thread::sleep(Duration::from_millis(30));
                continue;
            }
        };
        let cur = plat::cursor(&m);
        let ms = t0.elapsed().as_millis() as u32 + 1000;
        for s in &vs {
            let e = &mut eyes.iter_mut().find(|e| e.0 == s.id).expect("eye").1;
            show_cursor(s, e, cur);
            if !matches!(news, plat::News::None) {
                e.tally.changed(Instant::now());
            }
            match &news {
                plat::News::None => {}
                plat::News::Rects(l) => {
                    let a = e.area;
                    let (kx, ky) = (a.w as f64 / a.sw as f64, a.h as f64 / a.sh as f64);
                    for r in l {
                        // One more pixel all around, because scaling mixes neighbours.
                        let (x0, y0) = (r.x.max(a.x) - a.x, r.y.max(a.y) - a.y);
                        let (x1, y1) = ((r.x + r.w).min(a.x + a.sw).saturating_sub(a.x), (r.y + r.h).min(a.y + a.sh).saturating_sub(a.y));
                        if x1 > x0 && y1 > y0 {
                            let (ox, oy) = (((x0 as f64 * kx) as usize).saturating_sub(1), ((y0 as f64 * ky) as usize).saturating_sub(1));
                            e.tiles.mark(Rect { x: ox, y: oy, w: (x1 as f64 * kx).ceil() as usize + 1 - ox, h: (y1 as f64 * ky).ceil() as usize + 1 - oy });
                        }
                    }
                }
                plat::News::Look => {
                    if e.room() && Instant::now() >= e.next {
                        for r in c.compare(&e.area) {
                            e.tiles.mark(r);
                        }
                    }
                }
            }
            if !e.room() || Instant::now() < e.next || !c.ready() {
                continue;
            }
            let (top, _, fine, full) = TIERS[e.tier];
            let moves = e.tiles.stale();
            let (rects, q, half) = if moves {
                if e.thrift.is_none() {
                    e.tune();
                }
                (e.tiles.take(ms), e.quality as u8, true)
            } else if e.still() {
                continue;
            } else if e.tiles.rough() && e.flight.is_empty() {
                // From afar only the best choice gets the very best.
                let (still, fine) = if e.thrift.is_some() { (thrift::STILL, if full { fine } else { top }) } else { (STILL, fine) };
                (e.tiles.polish(ms.saturating_sub(still), 330_000), fine, !full)
            } else {
                continue;
            };
            if rects.is_empty() {
                continue;
            }
            if send(s, e, c, &rects, q, half, &mut enc, moves).is_err() {
                cap = None;
                break;
            }
            if moves {
                e.paid();
            }
        }
    }
}

fn show_cursor(s: &Session, e: &mut Eye, c: Option<plat::Cursor>) {
    if c == e.cursor {
        return;
    }
    if let Some(c) = c {
        if e.shapes.insert(c.shape) {
            if let Some(i) = plat::cursor_image(c.shape) {
                s.out.json(&json!({"t": "shape", "id": c.shape, "w": i.w, "h": i.h, "x": i.x, "y": i.y, "d": crate::util::base64(&i.rgba)}));
            }
        }
        s.out.text(&format!("c{},{},{}", c.x, c.y, c.shape));
    } else {
        s.out.text("c");
    }
    e.cursor = c;
}

/// One message, big-endian: view, id, size of the view, its place on the monitor, then the pieces: x, y, w, h, length, JPEG.
fn send(s: &Session, e: &mut Eye, c: &mut plat::Capture, rects: &[Rect], q: u8, half: bool, enc: &mut [Encoder], moves: bool) -> Result<(), String> {
    let begun = Instant::now();
    // Large pieces are cut so the encoders can share the work.
    let mut parts: Vec<Rect> = Vec::new();
    for r in rects {
        let n = if r.area() > 260_000 { enc.len() } else { 1 };
        let step = r.h.div_ceil(n).next_multiple_of(16);
        let mut y = r.y;
        while y < r.y + r.h {
            let h = step.min(r.y + r.h - y);
            parts.push(Rect { y, h, ..*r });
            y += h;
        }
    }
    let a = e.area;
    let p = c.planes(&a, rects, half)?;
    let mut jpg: Vec<Vec<u8>> = vec![Vec::new(); parts.len()];
    if parts.len() == 1 || enc.len() == 1 {
        for (r, o) in parts.iter().zip(&mut jpg) {
            enc[0].encode(&p, *r, q, o);
        }
    } else {
        let n = enc.len();
        let mut jobs: Vec<Vec<(Rect, &mut Vec<u8>)>> = (0..n).map(|_| Vec::new()).collect();
        for (i, j) in parts.iter().copied().zip(jpg.iter_mut()).enumerate() {
            jobs[i % n].push(j);
        }
        std::thread::scope(|sc| {
            for (en, job) in enc.iter_mut().zip(jobs) {
                sc.spawn(move || job.into_iter().for_each(|(r, o)| en.encode(&p, r, q, o)));
            }
        });
    }
    c.done();
    e.id = e.id.wrapping_add(1);
    let mut b: Vec<u8> = Vec::with_capacity(32 + jpg.iter().map(|j| j.len() + 12).sum::<usize>());
    b.extend(e.view.to_be_bytes());
    b.extend(e.id.to_be_bytes());
    for v in [a.w, a.h, a.x, a.y, a.sw, a.sh, parts.len(), q as usize] {
        b.extend((v as u16).to_be_bytes());
    }
    for (r, j) in parts.iter().zip(&jpg) {
        for v in [r.x, r.y, r.w, r.h] {
            b.extend((v as u16).to_be_bytes());
        }
        b.extend((j.len() as u32).to_be_bytes());
        b.extend(j);
    }
    e.flight.push_back(Flight { id: e.id, begun, sent: Instant::now(), size: b.len(), quality: moves.then_some(q) });
    e.next = Instant::now() + e.rest(b.len());
    s.out.picture(&b);
    Ok(())
}
