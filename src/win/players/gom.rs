//! GOM Player: its own menu items by number. There is none that says how far it is, so the times it shows are read, where that is possible.
use super::*;
use crate::media::{Pick, Tracks};
use crate::title;
use crate::plat::talk::press;
use crate::plat::uia::Clock;

pub static CARDS: &[Card] = &[Card { name: "GOM Player", exes: &["gom", "gom64", "gomplayer"], meet: Some(|| Box::new(Gom { clock: Clock::new(), motion: Motion::new(), on: true })), window: |w| w.class.starts_with("GomPlayer"), ..CARD }];

const TOGGLE: usize = 0x800C;
const BACK: usize = 0x8008;
const ON: usize = 0x8009;
const PREV: usize = 0x8099;
const NEXT: usize = 0x809A;
const SUBS: usize = 0x8029;
const FULL: usize = 0x8154;

struct Gom {
    clock: Clock,
    motion: Motion,
    /// Without a time to go by: what it was told last.
    on: bool,
}
impl Talk for Gom {
    fn look(&mut self, w: &Win) -> Look {
        let name = before_name(&w.title);
        if name == w.title || name.is_empty() {
            return Look::Nothing;
        }
        let t = self.clock.read(w.hwnd());
        let playing = t.map_or(self.on, |t| self.motion.plays(t.0, 1000));
        let (pos, dur) = t.unwrap_or((0, 0));
        Look::On(Show { title: title::shown(name), playing, pos, dur, rate: 1.0, can_skip: true, can_next: true, can_prev: true, subs: Tracks::Switch, full: true, ..Default::default() })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        let h = w.hwnd();
        match c {
            Cmd::Toggle => {
                self.on = !self.on;
                let on = !self.motion.on();
                self.motion.told(on);
                press(h, TOGGLE)
            }
            Cmd::Skip(d) => press(h, if *d > 0 { ON } else { BACK }),
            Cmd::Next => press(h, NEXT),
            Cmd::Prev => press(h, PREV),
            Cmd::Subs(Pick::Switch) => press(h, SUBS),
            Cmd::Full => press(h, FULL),
            _ => false,
        }
    }
}
