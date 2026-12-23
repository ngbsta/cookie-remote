//! Remembers which parts of the picture on the phone are out of date, and which are only there in motion quality.
use crate::jpeg::Rect;

pub const TILE: usize = 32;

#[derive(Clone, Copy, PartialEq)]
enum Is {
    /// The phone shows exactly this, in fine quality.
    Fine,
    /// The phone shows this, but it was sent in a hurry. Holds the time it last changed.
    Rough(u32),
    /// Changed since it was last sent.
    Stale,
}

pub struct Tiles {
    cols: usize,
    rows: usize,
    w: usize,
    h: usize,
    t: Vec<Is>,
}

impl Tiles {
    pub fn new(w: usize, h: usize) -> Self {
        let (cols, rows) = (w.div_ceil(TILE).max(1), h.div_ceil(TILE).max(1));
        Tiles { cols, rows, w, h, t: vec![Is::Stale; cols * rows] }
    }
    pub fn stale(&self) -> bool {
        self.t.contains(&Is::Stale)
    }
    pub fn all(&mut self) {
        self.t.fill(Is::Stale);
    }
    pub fn mark(&mut self, r: Rect) {
        if r.w == 0 || r.h == 0 || r.x >= self.w || r.y >= self.h {
            return;
        }
        for y in r.y / TILE..=((r.y + r.h - 1) / TILE).min(self.rows - 1) {
            for x in r.x / TILE..=((r.x + r.w - 1) / TILE).min(self.cols - 1) {
                self.t[y * self.cols + x] = Is::Stale;
            }
        }
    }
    fn boxes(&mut self, max: usize, pick: impl Fn(Is) -> bool, becomes: Is) -> Vec<Rect> {
        let mut out: Vec<Rect> = Vec::new();
        let mut area = 0;
        for y in 0..self.rows {
            let mut x = 0;
            while x < self.cols {
                if !pick(self.t[y * self.cols + x]) {
                    x += 1;
                    continue;
                }
                let mut e = x;
                while e < self.cols && pick(self.t[y * self.cols + e]) {
                    e += 1;
                }
                let mut b = y + 1;
                while b < self.rows && (x..e).all(|i| pick(self.t[b * self.cols + i])) && area + (e - x) * (b - y) * TILE * TILE < max {
                    b += 1;
                }
                for j in y..b {
                    self.t[j * self.cols + x..j * self.cols + e].fill(becomes);
                }
                let r = Rect { x: x * TILE, y: y * TILE, w: (e * TILE).min(self.w) - x * TILE, h: (b * TILE).min(self.h) - y * TILE };
                area += r.area();
                out.push(r);
                if area >= max {
                    return merge(out);
                }
                x = e;
            }
        }
        merge(out)
    }
    /// Everything that changed. Afterwards it counts as sent in motion quality.
    pub fn take(&mut self, now: u32) -> Vec<Rect> {
        self.boxes(usize::MAX, |i| i == Is::Stale, Is::Rough(now))
    }
    /// A piece of what has been still for a while but was only sent in motion quality.
    pub fn polish(&mut self, before: u32, max: usize) -> Vec<Rect> {
        self.boxes(max, |i| matches!(i, Is::Rough(t) if t <= before), Is::Fine)
    }
    pub fn rough(&self) -> bool {
        self.t.iter().any(|i| matches!(i, Is::Rough(_)))
    }
}

/// Every piece is a picture of its own, with its own header and decoding cost. Join pieces when that adds little.
fn merge(mut v: Vec<Rect>) -> Vec<Rect> {
    let join = |a: &Rect, b: &Rect| {
        let (x, y) = (a.x.min(b.x), a.y.min(b.y));
        Rect { x, y, w: (a.x + a.w).max(b.x + b.w) - x, h: (a.y + a.h).max(b.y + b.h) - y }
    };
    loop {
        let mut best: Option<(usize, usize, isize)> = None;
        for i in 0..v.len() {
            for j in i + 1..v.len() {
                let extra = join(&v[i], &v[j]).area() as isize - (v[i].area() + v[j].area()) as isize;
                if best.is_none_or(|b| extra < b.2) {
                    best = Some((i, j, extra));
                }
            }
        }
        match best {
            Some((i, j, e)) if e < 24_000 || v.len() > 6 => {
                let b = v.swap_remove(j);
                v[i] = join(&v[i], &b);
            }
            _ => return v,
        }
        if v.len() > 60 {
            let all = v.iter().skip(1).fold(v[0], |a, b| join(&a, b));
            return vec![all];
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn r(x: usize, y: usize, w: usize, h: usize) -> Rect {
        Rect { x, y, w, h }
    }
    #[test]
    fn first_everything_then_only_changes() {
        let mut t = Tiles::new(1600, 900);
        assert_eq!(t.take(1), [r(0, 0, 1600, 900)]);
        assert!(!t.stale() && t.take(2).is_empty());
        t.mark(r(100, 100, 3, 3));
        assert_eq!(t.take(3), [r(96, 96, 32, 32)]);
        t.mark(r(1590, 890, 500, 500));
        assert_eq!(t.take(4), [r(1568, 864, 32, 36 - 0)].map(|q| Rect { h: 900 - 864, ..q }));
        t.mark(r(5000, 0, 5, 5));
        assert!(!t.stale());
    }
    #[test]
    fn far_apart_stays_apart() {
        let mut t = Tiles::new(1600, 900);
        t.take(0);
        t.mark(r(0, 0, 32, 32));
        t.mark(r(1500, 800, 32, 32));
        assert_eq!(t.take(1).len(), 2);
        t.mark(r(0, 0, 32, 32));
        t.mark(r(64, 0, 32, 32));
        assert_eq!(t.take(1), [r(0, 0, 96, 32)]);
    }
    #[test]
    fn polish_comes_in_pieces_and_leaves_moving_parts_alone() {
        let mut t = Tiles::new(1600, 900);
        t.take(1000);
        t.mark(r(0, 0, 320, 320));
        t.take(2000);
        let mut area = 0;
        let mut n = 0;
        while t.rough() {
            let p = t.polish(1500, 300_000);
            if p.is_empty() {
                break;
            }
            n += 1;
            for q in p {
                area += q.area();
                assert!(q.x >= 320 || q.y >= 320 || q.area() > 24_000);
            }
        }
        assert!(n >= 4 && area >= 1600 * 900 - 320 * 320, "{n} {area}");
        assert!(t.rough());
        t.polish(2500, usize::MAX);
        assert!(!t.rough());
    }
}
