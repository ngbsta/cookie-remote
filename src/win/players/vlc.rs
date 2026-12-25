//! VLC 3: takes the messages of media keys, and its own keys when they are left at its window. How far it is it tells nobody,
//! and it cannot be read from its window either, so the phone shows no time for it.
use super::*;
use crate::media::{Pick, Tracks};
use crate::plat::uia::{middle, wheel};
use crate::plat::{desk, input, talk};
use crate::title;
use windows::Win32::Foundation::HWND;
use windows::Win32::UI::WindowsAndMessaging::*;

pub static CARDS: &[Card] = &[Card { name: "VLC", exes: &["vlc"], meet: Some(|| Box::new(Vlc { name: String::new(), on: true })), window: |w| main_window(w) && w.class.contains("QWindow"), by_ear: true, ..CARD }];

struct Vlc {
    /// The title of its window. A film that has just been opened plays.
    name: String,
    on: bool,
}

/// What the media keys of a keyboard say.
const NEXT: isize = 11;
const PREV: isize = 12;
const TOGGLE: isize = 14;

/// Leaves a key at a window that need not be in front. Only for keys that go without Ctrl, Alt and Shift.
fn leave(h: HWND, key: char) -> bool {
    talk::post(h, WM_KEYDOWN, key.to_ascii_uppercase() as usize, 1) && talk::post(h, WM_KEYUP, key.to_ascii_uppercase() as usize, 0xC000_0001u32 as i32 as isize)
}
fn command(h: HWND, what: isize) -> bool {
    talk::ask(h, WM_APPCOMMAND, h.0 as usize, what << 16).is_some()
}

impl Talk for Vlc {
    fn look(&mut self, w: &Win) -> Look {
        // Without a film only its own name stands there.
        let name = before_name(&w.title);
        if name == w.title {
            return Look::Nothing;
        }
        if self.name != w.title {
            (self.name, self.on) = (w.title.clone(), true);
        }
        Look::On(Show {
            title: title::shown(name), playing: self.on, rate: 1.0, can_skip: true, can_next: true, can_prev: true, subs: Tracks::Step { off: true }, langs: Tracks::Step { off: false }, full: true, ..Default::default()
        })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        let h = w.hwnd();
        match c {
            Cmd::Toggle => {
                self.on = !self.on;
                command(h, TOGGLE)
            }
            Cmd::Next => command(h, NEXT),
            Cmd::Prev => command(h, PREV),
            Cmd::Skip(d) => {
                // Ten seconds are a notch of the sideways wheel over the picture.
                let (x, y) = middle(h);
                wheel(h, WM_MOUSEHWHEEL, if *d > 0 { 1 } else { -1 }, x, y)
            }
            Cmd::Subs(Pick::Next) => leave(h, 'v'),
            Cmd::Subs(_) => desk::keys_for(h, || input::keys(&crate::keys::tap("s", "v"))),
            Cmd::Lang(_) => leave(h, 'b'),
            Cmd::Full => leave(h, 'f'),
            _ => false,
        }
    }
    fn heard(&mut self, on: bool) {
        self.on = on;
    }
}
