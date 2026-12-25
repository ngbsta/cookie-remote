//! The old Windows Media Player: its menu items by number, and the times it shows.
use super::*;
use crate::title;
use crate::plat::talk::press;
use crate::plat::uia::Clock;

pub static CARDS: &[Card] = &[Card { name: "Windows Media Player", exes: &["wmplayer"], meet: Some(|| Box::new(Wmp { clock: Clock::new(), motion: Motion::new() })), window: |w| w.class == "WMPlayerApp", ..CARD }];

const TOGGLE: usize = 18808;
const PREV: usize = 18810;
const NEXT: usize = 18811;
const FULL: usize = 18782;

struct Wmp {
    clock: Clock,
    motion: Motion,
}
impl Talk for Wmp {
    fn look(&mut self, w: &Win) -> Look {
        // Its title is only ever its own name, so the time is the one sign that something is loaded.
        let Some((pos, dur)) = self.clock.read(w.hwnd()) else { return Look::Nothing };
        let name = before_name(&w.title);
        Look::On(Show { title: if name == w.title { String::new() } else { title::shown(name) }, playing: self.motion.plays(pos, 1000), pos, dur, rate: 1.0, can_next: true, can_prev: true, full: true, ..Default::default() })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        press(w.hwnd(), match c {
            Cmd::Toggle => {
                let on = !self.motion.on();
                self.motion.told(on);
                TOGGLE
            }
            Cmd::Next => NEXT,
            Cmd::Prev => PREV,
            Cmd::Full => FULL,
            _ => return false,
        })
    }
}
