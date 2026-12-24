//! JPEG straight from brightness and colour planes: no colour conversion, no copy, just the part of the picture that is needed.
use mozjpeg_sys::*;
use std::os::raw::{c_int, c_ulong, c_void};

/// Planes of a whole view. `half`: colour at half resolution in both directions (4:2:0), otherwise full (4:4:4).
/// Every row is readable up to the next multiple of 16 beyond the picture.
#[derive(Clone, Copy)]
pub struct Planes {
    pub y: *const u8,
    pub u: *const u8,
    pub v: *const u8,
    pub pitch: usize,
    pub pitch_c: usize,
    pub half: bool,
}
unsafe impl Send for Planes {}
unsafe impl Sync for Planes {}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Rect {
    pub x: usize,
    pub y: usize,
    pub w: usize,
    pub h: usize,
}
impl Rect {
    pub fn area(&self) -> usize {
        self.w * self.h
    }
}

extern "C-unwind" fn fail(c: &mut jpeg_common_struct) {
    let code = unsafe { (*c.err).msg_code };
    panic!("jpeg {code}");
}
extern "C-unwind" fn silent(_: &mut jpeg_common_struct, _: c_int) {}

pub struct Encoder {
    c: Box<jpeg_compress_struct>,
    _err: Box<jpeg_error_mgr>,
    buf: Vec<u8>,
}
unsafe impl Send for Encoder {}

impl Encoder {
    pub fn new() -> Self {
        unsafe {
            let mut err: Box<jpeg_error_mgr> = Box::new(std::mem::zeroed());
            jpeg_std_error(&mut err);
            err.error_exit = Some(fail);
            err.emit_message = Some(silent);
            let mut c: Box<jpeg_compress_struct> = Box::new(std::mem::zeroed());
            c.common.err = &mut *err;
            jpeg_create_compress(&mut *c);
            Encoder { c, _err: err, buf: vec![0; 256 << 10] }
        }
    }

    /// Appends the picture of `r` to `out`. `r` starts on a multiple of 16.
    pub fn encode(&mut self, p: &Planes, r: Rect, quality: u8, out: &mut Vec<u8>) {
        debug_assert!(r.x % 16 == 0 && r.y % 16 == 0 && r.w > 0 && r.h > 0);
        let need = r.area() * 2 + 4096;
        if self.buf.len() < need {
            self.buf.resize(need, 0);
        }
        unsafe {
            let c = &mut *self.c;
            let (mut ptr, mut len) = (self.buf.as_mut_ptr(), self.buf.len() as c_ulong);
            let own = ptr;
            jpeg_mem_dest(c, &mut ptr, &mut len);
            c.image_width = r.w as u32;
            c.image_height = r.h as u32;
            c.input_components = 3;
            c.in_color_space = J_COLOR_SPACE::JCS_YCbCr;
            jpeg_c_set_int_param(c, J_INT_PARAM::JINT_COMPRESS_PROFILE, JINT_COMPRESS_PROFILE_VALUE::JCP_FASTEST as c_int);
            jpeg_set_defaults(c);
            jpeg_set_colorspace(c, J_COLOR_SPACE::JCS_YCbCr);
            jpeg_set_quality(c, quality as c_int, 1);
            c.dct_method = if quality < 88 { J_DCT_METHOD::JDCT_IFAST } else { J_DCT_METHOD::JDCT_ISLOW };
            c.raw_data_in = 1;
            let k = if p.half { 2 } else { 1 };
            let comp = std::slice::from_raw_parts_mut(c.comp_info, 3);
            (comp[0].h_samp_factor, comp[0].v_samp_factor) = (k, k);
            for x in &mut comp[1..] {
                (x.h_samp_factor, x.v_samp_factor) = (1, 1);
            }
            jpeg_start_compress(c, 1);
            let k = k as usize;
            let rows = 8 * k;
            let last = (r.y + r.h).div_ceil(rows) * rows - 1;
            let mut y = r.y;
            while c.next_scanline < c.image_height {
                let mut a: [JSAMPROW; 16] = [std::ptr::null(); 16];
                let (mut b, mut d): ([JSAMPROW; 8], [JSAMPROW; 8]) = ([std::ptr::null(); 8], [std::ptr::null(); 8]);
                for (i, a) in a.iter_mut().enumerate().take(rows) {
                    *a = p.y.add((y + i).min(last) * p.pitch + r.x);
                }
                for i in 0..8 {
                    let o = (y / k + i) * p.pitch_c + r.x / k;
                    b[i] = p.u.add(o);
                    d[i] = p.v.add(o);
                }
                let img: [JSAMPARRAY; 3] = [a.as_ptr(), b.as_ptr(), d.as_ptr()];
                if jpeg_write_raw_data(c, img.as_ptr(), rows as u32) == 0 {
                    break;
                }
                y += rows;
            }
            jpeg_finish_compress(c);
            out.extend_from_slice(std::slice::from_raw_parts(ptr, len as usize));
            if ptr != own {
                free(ptr as *mut c_void);
            }
        }
    }
}
extern "C" {
    fn free(p: *mut c_void);
}

impl Drop for Encoder {
    fn drop(&mut self) {
        unsafe { jpeg_destroy_compress(&mut self.c) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// Not a check but a measurement: cargo test --release speed -- --ignored --nocapture
    #[test]
    #[ignore]
    fn speed() {
        let Some(px) = std::env::var("COOKIMOTE_DESK").ok().and_then(|p| std::fs::read(p).ok()) else { return };
        for (w, h) in [(1280, 720), (1600, 900), (1920, 1080)] {
            let a = crate::stream::Area { key: 0, x: 0, y: 0, sw: 1920, sh: 1080, w, h };
            let mut s = crate::cpu::Shot::default();
            s.next(w, h);
            let r = Rect { x: 0, y: 0, w, h };
            crate::cpu::scale(&px, 1920, &a, r, &mut s.px);
            let time = |name: &str, f: &mut dyn FnMut()| {
                let t = std::time::Instant::now();
                (0..40).for_each(|_| f());
                println!("{w}x{h} {name}: {:.2} ms", t.elapsed().as_secs_f64() * 1000.0 / 40.0);
            };
            time("scale", &mut || crate::cpu::scale(&px, 1920, &a, r, &mut s.px));
            time("planes", &mut || { s.planes(&[r], true); });
            time("compare", &mut || { s.changes(); });
            let p = s.planes(&[r], true);
            let mut e = Encoder::new();
            for q in [70, 74] {
                let mut o = Vec::new();
                let t = std::time::Instant::now();
                for _ in 0..60 {
                    o.clear();
                    e.encode(&p, r, q, &mut o);
                }
                println!("{w}x{h} q{q}: {:.2} ms, {} KB", t.elapsed().as_secs_f64() * 1000.0 / 60.0, o.len() / 1024);
            }
        }
    }
}
