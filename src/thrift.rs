//! How large and how fine the live screen is for a phone that is not at home. There it costs somebody's mobile data, and a large picture is long on its way.
//! So it starts small. While much of it moves, it gets what the network carries and what the chosen quality allows, and once it stands still for a moment
//! it comes in its whole size, once.
use std::time::{Duration, Instant};

/// How much of the size the phone asked for, step by step.
const SIZES: [f64; 4] = [0.36, 0.5, 0.71, 1.0];
/// Bytes that a picture in motion may take in a second, for each of the three choices of quality. The last one takes what it gets.
const ALLOWED: [f64; 3] = [250_000.0, 600_000.0, f64::MAX];
/// Bytes that a point of a whole picture takes, about. Only to guess how long a larger one would be on its way.
const POINT: f64 = 0.16;
/// Fewer pictures than one in so many milliseconds are no film any more. Then they had better be smaller.
const SLOW: f64 = 90.0;
/// So long nothing has to move until the picture comes in its whole size and in fine quality.
pub const STILL: u32 = 700;

pub struct Thrift {
    size: usize,
    tier: usize,
    /// Bytes in a second that the network carries, as seen on the pictures so far.
    rate: f64,
    /// Pictures in a row that were cheap.
    good: u32,
    moved: Instant,
    /// The next whole picture shows nothing new: it was asked for in another size.
    fresh: bool,
}
impl Thrift {
    pub fn new(tier: usize, now: Instant) -> Thrift {
        Thrift { size: 1, tier, rate: 200_000.0, good: 0, moved: now, fresh: true }
    }
    pub fn scale(&self) -> f64 {
        SIZES[self.size]
    }
    /// The phone looks at something else now, or in another quality.
    pub fn follow(&mut self, tier: usize) {
        (self.tier, self.fresh) = (tier, true);
    }
    /// What may go out in a second.
    pub fn budget(&self) -> f64 {
        (self.rate * 0.85).min(ALLOWED[self.tier]).max(25_000.0)
    }
    /// The phone has shown a picture of so many bytes, this long after it was sent. `quick` is how long a tiny one takes.
    pub fn seen(&mut self, bytes: usize, ms: f64, quick: f64) {
        if bytes > 8_000 || ms > quick * 3.0 + 60.0 {
            let r = bytes as f64 / (ms - quick * 0.9).max(5.0) * 1000.0;
            self.rate += (r.min(20e6) - self.rate) * 0.3;
        }
    }
    /// How long to wait after a picture of so many bytes.
    pub fn rest(&self, bytes: usize) -> Duration {
        Duration::from_secs_f64((bytes as f64 / self.budget()).clamp(0.030, 1.0))
    }
    /// Something moved, and a picture of so many bytes went out for it. Sets the quality of the next one, between the two limits. True if the size changes.
    pub fn paid(&mut self, bytes: usize, quality: &mut f64, (top, low): (f64, f64), now: Instant) -> bool {
        if std::mem::take(&mut self.fresh) {
            return false;
        }
        self.moved = now;
        let ms = bytes as f64 / self.budget() * 1000.0;
        let was = self.size;
        if ms > SLOW {
            self.good = 0;
            // The lowest quality saves two fifths. What is still too much then has to come off the size.
            let left = if *quality > low + 8.0 { ms * 0.6 } else { ms };
            *quality = low;
            while self.size > 0 && left * (SIZES[self.size] / SIZES[was]).powi(2) > SLOW {
                self.size -= 1;
            }
        } else if ms < SLOW / 2.0 {
            self.good += 1;
            if self.good > 20 {
                self.good = 0;
                let next = (self.size + 1).min(3);
                if *quality < top {
                    *quality = (*quality + 4.0).min(top);
                } else if ms * (SIZES[next] / SIZES[was]).powi(2) < SLOW * 0.9 {
                    self.size = next;
                }
            }
        }
        self.fresh = self.size != was;
        self.fresh
    }
    /// Nothing moves. After a moment the picture comes as large as it can within a second and a half. True if the size changes. `points`: how many it has now.
    pub fn still(&mut self, points: usize, now: Instant) -> bool {
        if self.size == 3 || now.duration_since(self.moved) < Duration::from_millis(STILL as u64) {
            return false;
        }
        let was = self.size;
        let whole = points as f64 / SIZES[was].powi(2);
        self.size = (was + 1..4).rev().find(|n| whole * SIZES[*n].powi(2) * POINT / self.budget() < 1.5).unwrap_or(was);
        self.fresh = self.size != was;
        self.fresh
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// A film on a network that carries `rate` bytes a second. Gives pictures a second, the size they have in the end and what went out in a second.
    fn film(t: &mut Thrift, rate: f64, whole: f64, secs: f64) -> (f64, usize, f64) {
        let (mut at, mut quality, mut n, mut sum) = (0.0, 42.0, 0, 0.0);
        let t0 = Instant::now();
        while at < secs {
            let b = whole * t.scale().powi(2) * (quality / 74.0f64).powf(0.9);
            t.seen(b as usize, 60.0 + b / rate * 1000.0, 60.0);
            t.paid(b as usize, &mut quality, (74.0, 42.0), t0 + Duration::from_secs_f64(at));
            at += t.rest(b as usize).as_secs_f64().max(b / rate);
            if at > secs / 2.0 {
                n += 1;
                sum += b;
            }
        }
        (n as f64 / (secs / 2.0), t.size, sum / (secs / 2.0))
    }
    #[test]
    fn a_film_runs_on_every_line() {
        for (tier, rate, whole) in [(1, 5e6, 250e3), (1, 2.5e6, 250e3), (1, 0.5e6, 250e3), (1, 0.25e6, 120e3), (0, 5e6, 250e3), (2, 5e6, 250e3)] {
            let mut t = Thrift::new(tier, Instant::now());
            let (fps, size, bytes) = film(&mut t, rate, whole, 30.0);
            assert!(fps > 7.0, "{tier} {rate} {whole}: {fps} a second");
            assert!(bytes < ALLOWED[tier] * 1.15 && bytes < rate, "{tier} {rate} {whole}: {bytes} bytes a second");
            assert!(tier < 2 || size == 3, "the best quality takes what it gets: {size}");
        }
    }
    #[test]
    fn what_stands_still_comes_whole_and_only_once() {
        let t0 = Instant::now();
        let mut t = Thrift::new(1, t0);
        film(&mut t, 0.6e6, 250e3, 10.0);
        let points = (1760.0 * 990.0 * t.scale() * t.scale()) as usize;
        assert!(!t.still(points, t.moved + Duration::from_millis(300)));
        let later = t.moved + Duration::from_millis(800);
        assert!(t.still(points, later) && t.size == 3);
        // The large picture itself is no reason to make it small again, and nothing goes on.
        let mut q = 42.0;
        assert!(!t.paid(170_000, &mut q, (74.0, 42.0), later) && !t.still(1760 * 990, later + Duration::from_secs(9)) && t.size == 3);
        // Neither is a small thing that moves on it. A film is, at once.
        assert!((0..50).all(|_| !t.paid(3_000, &mut q, (74.0, 42.0), later)) && t.size == 3);
        assert!(t.paid(250_000, &mut q, (74.0, 42.0), later) && t.size < 2);
    }
    #[test]
    fn a_thin_line_never_gets_what_would_take_seconds() {
        let mut t = Thrift::new(1, Instant::now());
        film(&mut t, 40e3, 100e3, 20.0);
        assert!(!t.still((1760.0 * 990.0 * t.scale() * t.scale()) as usize, t.moved + Duration::from_secs(2)) || t.size < 3);
    }
}
