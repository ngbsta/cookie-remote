//! GOM Player: its own menu items by number. There is none that says how far it is.
use super::*;
use crate::media::{Pick, Tracks};
use crate::plat::talk::press;
use crate::title;

pub static CARDS: &[Card] = &[Card { name: "GOM Player", exes: &["gom", "gom64", "gomplayer"], meet: Some(|| Box::new(Gom { name: String::new(), on: true })), window: |w| w.class.starts_with("GomPlayer"), by_ear: true, ..CARD }];

const TOGGLE: usize = 0x800C;
const BACK: usize = 0x8008;
const ON: usize = 0x8009;
const PREV: usize = 0x8099;
const NEXT: usize = 0x809A;
const SUBS: usize = 0x8029;
const FULL: usize = 0x8154;

struct Gom {
    /// The title of its window. A film that has just been opened plays.
    name: String,
    on: bool,
}
impl Talk for Gom {
    fn look(&mut self, w: &Win) -> Look {
        let name = before_name(&w.title);
        if name == w.title || name.is_empty() {
            return Look::Nothing;
        }
        if self.name != w.title {
            (self.name, self.on) = (w.title.clone(), true);
        }
        Look::On(Show { title: title::shown(name), playing: self.on, rate: 1.0, can_skip: true, can_next: true, can_prev: true, subs: Tracks::Switch, full: true, ..Default::default() })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        press(w.hwnd(), match c {
            Cmd::Toggle => {
                self.on = !self.on;
                TOGGLE
            }
            Cmd::Skip(d) => if *d > 0 { ON } else { BACK },
            Cmd::Next => NEXT,
            Cmd::Prev => PREV,
            Cmd::Subs(Pick::Switch) => SUBS,
            Cmd::Full => FULL,
            _ => return false,
        })
    }
    fn heard(&mut self, on: bool) {
        self.on = on;
    }
}
