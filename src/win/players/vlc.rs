//! VLC 3: takes the messages of media keys, and its own keys when they are left at its window. It tells nobody how far it is,
//! so that is read from the times it shows, and the bar beside them is moved.
use super::*;
use crate::media::{Pick, Tracks};
use crate::title;
use crate::plat::uia::{middle, wheel, Clock};
use crate::plat::{input, talk};
use windows::Win32::Foundation::HWND;
use windows::Win32::UI::WindowsAndMessaging::*;

pub static CARDS: &[Card] = &[Card { name: "VLC", exes: &["vlc"], meet: Some(|| Box::new(Vlc { clock: Clock::new(), motion: Motion::new(), last: (0, 0) })), window: |w| main_window(w) && w.class.contains("QWindow"), ..CARD }];

struct Vlc {
    clock: Clock,
    motion: Motion,
    last: (i64, i64),
}

/// What the media keys of a keyboard say.
const NEXT: isize = 11;
const PREV: isize = 12;
const TOGGLE: isize = 14;

/// Leaves a key at a window that need not be in front. Only for keys that go without Ctrl, Alt and Shift.
fn leave(h: HWND, key: char) -> bool {
    talk::post(h, WM_KEYDOWN, key.to_ascii_uppercase() as usize, 1) && talk::post(h, WM_KEYUP, key.to_ascii_uppercase() as usize, 0xC000_0001u32 as i32 as isize)
}

impl Vlc {
    fn command(&self, h: HWND, what: isize) -> bool {
        talk::ask(h, WM_APPCOMMAND, h.0 as usize, what << 16).is_some()
    }
    /// Ten seconds: a notch of the sideways wheel over the picture.
    fn step(&self, h: HWND, on: bool) -> bool {
        let (x, y) = middle(h);
        wheel(h, WM_MOUSEHWHEEL, if on { 1 } else { -1 }, x, y)
    }
}

impl Talk for Vlc {
    fn look(&mut self, w: &Win) -> Look {
        // Without a file only its name stands there.
        let name = before_name(&w.title);
        if name == w.title {
            return Look::Nothing;
        }
        let t = self.clock.read(w.hwnd());
        if let Some((pos, dur)) = t {
            self.motion.plays(pos, 1000);
            self.last = (pos, dur);
        }
        let (pos, dur) = t.unwrap_or((0, 0));
        Look::On(Show {
            title: title::shown(name), playing: self.motion.on(), pos, dur, rate: 1.0, can_seek: dur > 0, can_skip: true, can_next: true, can_prev: true,
            subs: Tracks::Step { off: true }, langs: Tracks::Step { off: false }, full: true, ..Default::default()
        })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        let h = w.hwnd();
        match c {
            Cmd::Toggle => {
                let on = !self.motion.on();
                self.motion.told(on);
                self.command(h, TOGGLE)
            }
            Cmd::Next => self.command(h, NEXT),
            Cmd::Prev => self.command(h, PREV),
            Cmd::Skip(d) => self.step(h, *d > 0),
            Cmd::Seek(to) => self.clock.seek(h, *to, self.last.1, 10_000) || self.leap(h, *to),
            Cmd::Subs(Pick::Next) => leave(h, 'v'),
            Cmd::Subs(_) => crate::plat::desk::keys_for(h, || input::keys(&crate::keys::tap("s", "v"))),
            Cmd::Lang(_) => leave(h, 'b'),
            Cmd::Full => leave(h, 'f'),
            _ => false,
        }
    }
}
impl Vlc {
    /// In full screen there is no bar. Its own keys go there in jumps of five minutes, one minute, ten and three seconds.
    fn leap(&self, h: HWND, to: i64) -> bool {
        let Some((pos, _)) = self.clock_now() else { return false };
        let (mut left, on) = ((to - pos).abs() / 1000, to > pos);
        let mut keys = Vec::new();
        for (s, m) in [(300, "ca"), (60, "c"), (10, "a"), (3, "s")] {
            // The last kind may go a little too far rather than not far enough.
            let n = if s == 3 { (left + 1) / s } else { left / s };
            (0..n).for_each(|_| keys.extend(crate::keys::tap(m, if on { "right" } else { "left" })));
            left -= n * s;
        }
        crate::plat::desk::keys_for(h, || input::keys(&keys))
    }
    fn clock_now(&self) -> Option<(i64, i64)> {
        Some(self.last).filter(|l| l.1 > 0)
    }
}
