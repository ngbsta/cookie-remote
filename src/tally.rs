//! How the live screen went for somebody, in one line of the log once he does not look any more: nobody else can say how it runs on a PC that stands somewhere in a home.
//! Like everything in the log it says nothing about what was on the screen.
use std::time::{Duration, Instant};

/// Something moves in a second in which the screen changed at least this often. Whoever only types is not kept waiting by few pictures.
const MOVES: u32 = 12;
/// Looking in for a moment is not worth a line.
const SHORT: Duration = Duration::from_secs(10);

/// One picture that has been seen.
pub struct Seen {
    /// From the moment it was taken off the screen until the answer came that it is shown.
    pub ms: f64,
    pub bytes: usize,
    /// Quality of its pieces. None for one that only says better what stood there already.
    pub quality: Option<u8>,
}

#[derive(Default)]
struct Second {
    changes: u32,
    pictures: u32,
    ms: f64,
    bytes: usize,
}

pub struct Tally {
    began: Instant,
    second: Instant,
    now: Second,
    /// Seconds in which something moved, and what came of them.
    busy: u32,
    pictures: u32,
    fewest: u32,
    ms: f64,
    slowest: f64,
    all: u32,
    bytes: u64,
    most: usize,
    quality: (u8, u8, u64),
}
impl Tally {
    pub fn new(t: Instant) -> Tally {
        Tally { began: t, second: t, now: Second::default(), busy: 0, pictures: 0, fewest: u32::MAX, ms: 0.0, slowest: 0.0, all: 0, bytes: 0, most: 0, quality: (u8::MAX, 0, 0) }
    }
    /// Something on the screen is not what it was.
    pub fn changed(&mut self, t: Instant) {
        self.turn(t);
        self.now.changes += 1;
    }
    pub fn seen(&mut self, s: Seen, t: Instant) {
        self.turn(t);
        self.now.bytes += s.bytes;
        self.bytes += s.bytes as u64;
        let Some(q) = s.quality else { return };
        self.now.pictures += 1;
        self.now.ms += s.ms;
        self.all += 1;
        self.quality = (self.quality.0.min(q), self.quality.1.max(q), self.quality.2 + q as u64);
    }
    /// Closes the second if it is over.
    fn turn(&mut self, t: Instant) {
        let gone = t.duration_since(self.second);
        if gone < Duration::from_secs(1) {
            return;
        }
        let s = std::mem::take(&mut self.now);
        self.second = t;
        self.most = self.most.max((s.bytes as f64 / gone.as_secs_f64()) as usize);
        // One that began long ago was a pause, whatever came at its beginning.
        if s.changes < MOVES || gone > Duration::from_millis(1300) {
            return;
        }
        self.busy += 1;
        self.pictures += s.pictures;
        self.fewest = self.fewest.min(s.pictures);
        self.ms += s.ms;
        self.slowest = self.slowest.max(s.ms / s.pictures.max(1) as f64);
    }
    /// What is to be said. `allowed`: the quality in motion that was chosen, and what it stands for.
    pub fn line(&self, t: Instant, road: &str, size: (usize, usize), chosen: usize, allowed: u8) -> Option<String> {
        let on = t.duration_since(self.began);
        if on < SHORT || self.all == 0 {
            return None;
        }
        let motion = match self.busy {
            0 => "nothing moved for long".into(),
            n => format!(
                "{:.0} pictures a second in {n} s of motion, {} in the worst; seen after {:.0} ms, {:.0} in the worst",
                self.pictures as f64 / n as f64, self.fewest, self.ms / self.pictures.max(1) as f64, self.slowest
            ),
        };
        let kb = |n: f64| n / 1024.0;
        let (low, high, sum) = self.quality;
        Some(format!(
            "{} s, {road}, {}x{}: {motion}; {:.0} KB a second, {:.0} at most; quality {chosen} allows {allowed}, it was {low} to {high}, {} on average",
            on.as_secs(), size.0, size.1, kb(self.bytes as f64 / on.as_secs_f64()), kb(self.most as f64), sum / self.all as u64
        ))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn at(t0: Instant, ms: u64) -> Instant {
        t0 + Duration::from_millis(ms)
    }
    fn picture(ms: f64, bytes: usize, q: u8) -> Seen {
        Seen { ms, bytes, quality: Some(q) }
    }

    #[test]
    fn seconds_with_motion() {
        let t0 = Instant::now();
        let mut t = Tally::new(t0);
        // Ten seconds with 40 changes and 40 pictures, then two in which the network only lets 10 through.
        for i in 0..400 {
            t.changed(at(t0, i * 25));
            t.seen(picture(20.0, 10_240, 74), at(t0, i * 25 + 5));
        }
        for i in 0..80 {
            t.changed(at(t0, 10_000 + i * 25));
            if i % 4 == 0 {
                t.seen(picture(90.0, 10_240, 42), at(t0, 10_000 + i * 25 + 5));
            }
        }
        // Then nothing moves for long. A last picture in fine quality is none of them.
        t.seen(Seen { ms: 400.0, bytes: 102_400, quality: None }, at(t0, 13_000));
        t.changed(at(t0, 30_000));
        let l = t.line(at(t0, 40_000), "far", (1920, 1080), 1, 74).unwrap();
        assert!(l.starts_with("40 s, far, 1920x1080: 35 pictures a second in 12 s of motion, 10 in the worst; seen after 23 ms, 90 in the worst;"), "{l}");
        assert!(l.contains("KB a second, 4") && l.ends_with("quality 1 allows 74, it was 42 to 74, 72 on average"), "{l}");
    }
    #[test]
    fn who_only_types_is_not_counted() {
        let t0 = Instant::now();
        let mut t = Tally::new(t0);
        for i in 0..100 {
            t.changed(at(t0, i * 200));
            t.seen(picture(15.0, 3000, 74), at(t0, i * 200 + 10));
        }
        let l = t.line(at(t0, 20_000), "home", (1280, 720), 1, 74).unwrap();
        assert!(l.contains("nothing moved for long") && l.contains("15 KB a second"), "{l}");
    }
    #[test]
    fn a_short_look_says_nothing() {
        let t0 = Instant::now();
        let mut t = Tally::new(t0);
        t.seen(picture(15.0, 3000, 74), at(t0, 10));
        assert!(t.line(at(t0, 5_000), "home", (1280, 720), 1, 74).is_none() && Tally::new(t0).line(at(t0, 90_000), "home", (1280, 720), 1, 74).is_none());
    }
}
