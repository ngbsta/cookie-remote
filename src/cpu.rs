//! The slow way to a picture, without the graphics card: scaled pixels are compared with the last ones and turned into planes here.
use crate::jpeg::{Planes, Rect};
use crate::tiles::TILE;

#[derive(Default)]
pub struct Shot {
    pub w: usize,
    pub h: usize,
    /// BGRA, rows without gaps.
    pub px: Vec<u8>,
    old: Vec<u8>,
    planes: Vec<u8>,
}

impl Shot {
    /// Makes room for the next picture and keeps the previous one for comparing. True when the size changed.
    pub fn next(&mut self, w: usize, h: usize) -> bool {
        let new = (w, h) != (self.w, self.h);
        if new {
            (self.w, self.h) = (w, h);
            self.px = vec![0; w * h * 4];
            self.old = vec![1; w * h * 4];
        } else {
            std::mem::swap(&mut self.px, &mut self.old);
        }
        new
    }
    pub fn changes(&self) -> Vec<Rect> {
        let mut v = Vec::new();
        let row = self.w * 4;
        for y in (0..self.h).step_by(TILE) {
            let b = (y + TILE).min(self.h);
            if self.px[y * row..b * row] == self.old[y * row..b * row] {
                continue;
            }
            for x in (0..self.w).step_by(TILE) {
                let e = (x + TILE).min(self.w);
                if (y..b).any(|j| self.px[j * row + x * 4..j * row + e * 4] != self.old[j * row + x * 4..j * row + e * 4]) {
                    v.push(Rect { x, y, w: e - x, h: b - y });
                }
            }
        }
        v
    }
    pub fn planes(&mut self, rects: &[Rect], half: bool) -> Planes {
        let (pw, ph) = (self.w.next_multiple_of(16), self.h.next_multiple_of(16));
        let k = if half { 2 } else { 1 };
        let (cw, ch) = (pw / k, ph / k);
        self.planes.resize(pw * ph + 2 * cw * ch, 0);
        let (yp, c) = self.planes.split_at_mut(pw * ph);
        let (up, vp) = c.split_at_mut(cw * ch);
        let src = Source { px: &self.px, w: self.w, h: self.h, k };
        for r in rects {
            let r = Rect { w: (r.x + r.w).next_multiple_of(16) - r.x, h: (r.y + r.h).next_multiple_of(16) - r.y, ..*r };
            // Bands of rows, shared between threads when it is worth it.
            let n = if r.area() > 260_000 { 3 } else { 1 };
            let band = r.h.div_ceil(n).next_multiple_of(16);
            let (y, u, v) = (&mut yp[r.y * pw..(r.y + r.h) * pw], &mut up[r.y / k * cw..(r.y + r.h) / k * cw], &mut vp[r.y / k * cw..(r.y + r.h) / k * cw]);
            let mut jobs = y.chunks_mut(band * pw).zip(u.chunks_mut(band / k * cw)).zip(v.chunks_mut(band / k * cw)).enumerate();
            let first = jobs.next();
            std::thread::scope(|sc| {
                for (i, ((y, u), v)) in jobs {
                    sc.spawn(move || src.split(Rect { y: r.y + i * band, ..r }, y, u, v));
                }
                if let Some((_, ((y, u), v))) = first {
                    src.split(r, y, u, v);
                }
            });
        }
        Planes { y: yp.as_ptr(), u: up.as_ptr(), v: vp.as_ptr(), pitch: pw, pitch_c: cw, half }
    }
}

#[derive(Clone, Copy)]
struct Source<'a> {
    px: &'a [u8],
    w: usize,
    h: usize,
    /// Pixels per colour sample in each direction.
    k: usize,
}

impl Source<'_> {
    fn split(self, r: Rect, y: &mut [u8], u: &mut [u8], v: &mut [u8]) {
        #[cfg(target_arch = "x86_64")]
        {
            #[target_feature(enable = "avx2")]
            fn wide(s: Source, r: Rect, y: &mut [u8], u: &mut [u8], v: &mut [u8]) {
                s.rows(r, y, u, v)
            }
            if is_x86_feature_detected!("avx2") {
                return unsafe { wide(self, r, y, u, v) };
            }
        }
        self.rows(r, y, u, v)
    }
    /// Written so that the compiler can do many pixels at once. The planes begin at row `r.y`; `r` may reach past the edge, where the last pixel repeats.
    #[inline(always)]
    fn rows(self, r: Rect, y: &mut [u8], u: &mut [u8], v: &mut [u8]) {
        let n = r.w.min(self.w - r.x);
        let line = |j: usize| &self.px[(j.min(self.h - 1) * self.w + r.x) * 4..][..n * 4];
        let word = |p: &[u8]| u32::from_le_bytes([p[0], p[1], p[2], p[3]]);
        let pitch = self.w.next_multiple_of(16);
        for (i, o) in y.chunks_exact_mut(pitch).enumerate() {
            let o = &mut o[r.x..r.x + r.w];
            for (o, p) in o.iter_mut().zip(line(r.y + i).chunks_exact(4)) {
                let p = word(p);
                *o = ((77 * (p >> 16 & 255) + 150 * (p >> 8 & 255) + 29 * (p & 255) + 128) >> 8) as u8;
            }
            let last = o[n - 1];
            o[n..].fill(last);
        }
        let k = self.k;
        let (x0, w, m) = (r.x / k, r.w / k, n / k);
        let colour = |rb: u32, g: u32, n: i32| {
            let (r, g, b) = ((rb >> 16) as i32, g as i32, (rb & 0xffff) as i32);
            (((-43 * r - 85 * g + 128 * b + 128 * n) / (256 * n) + 128).clamp(0, 255) as u8, ((128 * r - 107 * g - 21 * b + 128 * n) / (256 * n) + 128).clamp(0, 255) as u8)
        };
        for (i, (u, v)) in u.chunks_exact_mut(pitch / k).zip(v.chunks_exact_mut(pitch / k)).enumerate() {
            let (u, v) = (&mut u[x0..x0 + w], &mut v[x0..x0 + w]);
            let a = line(r.y + i * k);
            if k == 1 {
                for ((u, v), p) in u.iter_mut().zip(v.iter_mut()).zip(a.chunks_exact(4)) {
                    let p = word(p);
                    (*u, *v) = colour(p & 0xff00ff, p >> 8 & 255, 1);
                }
            } else {
                let b = line(r.y + i * k + 1);
                for (((u, v), p), q) in u.iter_mut().zip(v.iter_mut()).zip(a.chunks_exact(8)).zip(b.chunks_exact(8)) {
                    let (p0, p1, q0, q1) = (word(p), word(&p[4..]), word(q), word(&q[4..]));
                    let even = (p0 & 0xff00ff) + (p1 & 0xff00ff) + (q0 & 0xff00ff) + (q1 & 0xff00ff);
                    let green = (p0 >> 8 & 255) + (p1 >> 8 & 255) + (q0 >> 8 & 255) + (q1 >> 8 & 255);
                    (*u, *v) = colour(even, green, 4);
                }
            }
            // An odd last column, and what lies past the edge.
            if m < w {
                let (p, q) = (word(&a[(n - 1) * 4..]), word(&line(r.y + i * k + k - 1)[(n - 1) * 4..]));
                let c = colour((p & 0xff00ff) + (q & 0xff00ff), (p >> 8 & 255) + (q >> 8 & 255), 2);
                u[m..].fill(c.0);
                v[m..].fill(c.1);
            }
        }
    }
}

/// Bilinear scaling of the area `a` of a BGRA picture, but only the piece `r` of the result. Stands in for the graphics card in tests.
#[cfg_attr(windows, allow(dead_code))]
pub fn scale(src: &[u8], width: usize, a: &crate::stream::Area, r: Rect, out: &mut [u8]) {
    let xs: Vec<(usize, usize, u32)> = (r.x..r.x + r.w)
        .map(|x| {
            let f = ((x as f32 + 0.5) * a.sw as f32 / a.w as f32 - 0.5).max(0.0);
            let i = f as usize;
            ((a.x + i) * 4, (a.x + (i + 1).min(a.sw - 1)) * 4, ((f - i as f32) * 256.0) as u32)
        })
        .collect();
    for (y, o) in out.chunks_exact_mut(a.w * 4).enumerate().skip(r.y).take(r.h) {
        let f = ((y as f32 + 0.5) * a.sh as f32 / a.h as f32 - 0.5).max(0.0);
        let i = f as usize;
        let v = ((f - i as f32) * 256.0) as u32;
        let (r0, r1) = ((a.y + i) * width * 4, (a.y + (i + 1).min(a.sh - 1)) * width * 4);
        for (o, &(x0, x1, u)) in o[r.x * 4..].chunks_exact_mut(4).zip(&xs) {
            for c in 0..4 {
                let t = src[r0 + x0 + c] as u32 * (256 - u) + src[r0 + x1 + c] as u32 * u;
                let b = src[r1 + x0 + c] as u32 * (256 - u) + src[r1 + x1 + c] as u32 * u;
                o[c] = ((t * (256 - v) + b * v + 32768) >> 16) as u8;
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::jpeg::Encoder;
    /// Against the plain formula, pixel by pixel, with odd sizes and pieces that reach the edge.
    #[test]
    fn planes_are_right() {
        for (w, h) in [(101, 67), (640, 360), (1177, 601)] {
            let mut s = Shot::default();
            s.next(w, h);
            let mut z = 7u32;
            s.px.iter_mut().for_each(|p| {
                z = z.wrapping_mul(1664525).wrapping_add(1013904223);
                *p = (z >> 24) as u8;
            });
            let px = s.px.clone();
            let at = |x: usize, y: usize| { let i = (y.min(h - 1) * w + x.min(w - 1)) * 4; [px[i + 2] as f64, px[i + 1] as f64, px[i] as f64] };
            for half in [true, false] {
                for r in [Rect { x: 0, y: 0, w, h }, Rect { x: 64, y: 32, w: 32, h: h - 32 }] {
                    let p = s.planes(&[r], half);
                    let k = if half { 2 } else { 1 };
                    for y in (r.y..(r.y + r.h).next_multiple_of(16)).step_by(k) {
                        for x in (r.x..(r.x + r.w).next_multiple_of(16)).step_by(k) {
                            let mut c = [0.0; 3];
                            for j in 0..k * k {
                                let q = at(x + j % k, y + j / k);
                                (0..3).for_each(|i| c[i] += q[i] / (k * k) as f64);
                            }
                            let q = at(x, y);
                            let want = [0.299 * q[0] + 0.587 * q[1] + 0.114 * q[2], 128.0 - 0.1687 * c[0] - 0.3313 * c[1] + 0.5 * c[2], 128.0 + 0.5 * c[0] - 0.4187 * c[1] - 0.0813 * c[2]];
                            let i = y / k * p.pitch_c + x / k;
                            let got = unsafe { [*p.y.add(y * p.pitch + x), *p.u.add(i), *p.v.add(i)] };
                            (0..3).for_each(|i| assert!((want[i] - got[i] as f64).abs() < 2.1, "{w}x{h} {half} {x},{y} {i}: {want:?} {got:?}"));
                        }
                    }
                }
            }
        }
    }
    #[test]
    fn finds_changes_and_makes_a_picture() {
        let mut s = Shot::default();
        assert!(s.next(100, 70));
        for (i, p) in s.px.chunks_mut(4).enumerate() {
            p.copy_from_slice(&[200, (i % 100) as u8, 30, 255]);
        }
        assert_eq!(s.changes().len(), 4 * 3);
        let old = s.px.clone();
        assert!(!s.next(100, 70));
        s.px.copy_from_slice(&old);
        assert!(s.changes().is_empty());
        s.px[(40 * 100 + 50) * 4] = 0;
        assert_eq!(s.changes(), [Rect { x: 32, y: 32, w: 32, h: 32 }]);
        let mut e = Encoder::new();
        for half in [true, false] {
            for r in [Rect { x: 0, y: 0, w: 100, h: 70 }, Rect { x: 96, y: 64, w: 4, h: 6 }, Rect { x: 32, y: 32, w: 32, h: 32 }] {
                let p = s.planes(&[r], half);
                let mut o = Vec::new();
                e.encode(&p, r, 80, &mut o);
                assert!(o.starts_with(&[0xff, 0xd8]) && o.ends_with(&[0xff, 0xd9]), "{r:?}");
            }
        }
    }
}
