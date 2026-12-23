//! Monitors and the desktop they form.

#[derive(Clone, Debug, PartialEq)]
pub struct Monitor {
    pub x: i32,
    pub y: i32,
    pub w: i32,
    pub h: i32,
    pub name: String,
    pub main: bool,
}

impl Monitor {
    /// Desktop pixel for a place given as 0..1 across this monitor.
    pub fn at(&self, x: f64, y: f64) -> (i32, i32) {
        let f = |v: f64, n: i32| ((v.clamp(0.0, 1.0) * n as f64) as i32).clamp(0, n - 1);
        (self.x + f(x, self.w), self.y + f(y, self.h))
    }
}

/// The pointer on a monitor, in ten-thousandths of its size. `shape` names a picture the phone asks for once.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Cursor {
    pub x: i32,
    pub y: i32,
    pub shape: u64,
}

pub struct CursorImage {
    pub w: usize,
    pub h: usize,
    /// The spot that points.
    pub x: usize,
    pub y: usize,
    pub rgba: Vec<u8>,
}

/// What a capture source found out while waiting.
pub enum News {
    None,
    /// These parts of the monitor changed.
    Rects(Vec<crate::jpeg::Rect>),
    /// Something may have changed; compare to find out.
    Look,
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn stays_inside() {
        let m = Monitor { x: 1920, y: -100, w: 1280, h: 720, name: String::new(), main: false };
        assert_eq!((m.at(0.0, 0.0), m.at(1.0, 1.0), m.at(-3.0, 9.0), m.at(0.5, 0.5)), ((1920, -100), (3199, 619), (1920, 619), (2560, 260)));
    }
}
