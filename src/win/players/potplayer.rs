//! PotPlayer: numbered messages to its window, from the header its makers have published.
use super::*;
use crate::media::{Pick, Tracks};
use crate::title;
use crate::plat::talk::{ask, ear, forget, number, press, said};
use windows::Win32::UI::WindowsAndMessaging::WM_USER;

pub static CARDS: &[Card] = &[Card { name: "PotPlayer", exes: &["potplayermini64", "potplayermini", "potplayer64", "potplayer"], meet: Some(|| Box::new(Pot { file: Default::default() })), window: |w| w.class.starts_with("PotPlayer"), ..CARD }];

const LENGTH: usize = 0x5002;
const PLACE: usize = 0x5004;
const SEEK: usize = 0x5005;
const STATE: usize = 0x5006;
const PLAY: usize = 0x5007;
const ORDER: usize = 0x5008;
const KEY: usize = 0x5010;
const RATE: usize = 0x5015;
const SET_RATE: usize = 0x5016;
const NAME: usize = 0x6020;
const ALT: isize = 0x0400;
/// Menu items.
const SUBS: usize = 10126;
const FULL: usize = 10013;

struct Pot {
    /// The title of the window, and the name of the file that belongs to it.
    file: (String, String),
}
impl Talk for Pot {
    fn look(&mut self, w: &Win) -> Look {
        let h = w.hwnd();
        let Some(state) = number(h, WM_USER, STATE, 0) else { return Look::Quiet };
        let get = |what| number(h, WM_USER, what, 0).unwrap_or(0);
        let dur = get(LENGTH);
        if state <= 0 && dur <= 0 {
            return Look::Nothing;
        }
        if self.file.0 != w.title {
            forget(h, NAME);
            ask(h, WM_USER, NAME, ear().map_or(0, |e| e.0 as isize));
            let f = said(h, NAME).map(|b| String::from_utf8_lossy(&b).trim_end_matches('\0').to_string()).filter(|f| !f.is_empty());
            self.file = (w.title.clone(), title::shown(f.as_deref().unwrap_or(before_name(&w.title))));
        }
        let rate = get(RATE);
        Look::On(Show {
            title: self.file.1.clone(), playing: state == 2, pos: get(PLACE).max(0), dur: dur.max(0), rate: if (200..=12000).contains(&rate) { rate as f64 / 1000.0 } else { 1.0 },
            can_seek: dur > 0, can_next: true, can_prev: true, can_rate: rate > 0, subs: Tracks::Step { off: true }, langs: Tracks::Step { off: false }, full: true, ..Default::default()
        })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        let h = w.hwnd();
        let tell = |what, n: isize| ask(h, WM_USER, what, n).is_some();
        match c {
            Cmd::Toggle => tell(PLAY, 0),
            Cmd::Next => tell(ORDER, 1),
            Cmd::Prev => tell(ORDER, 0),
            Cmd::Seek(to) => tell(SEEK, *to as isize),
            Cmd::Skip(d) => number(h, WM_USER, PLACE, 0).is_some_and(|p| tell(SEEK, (p + d).max(0) as isize)),
            Cmd::Rate(r) => tell(SET_RATE, (r * 1000.0) as isize),
            Cmd::Subs(Pick::Next) => tell(KEY, 'L' as isize | ALT),
            Cmd::Subs(_) => press(h, SUBS),
            Cmd::Lang(_) => tell(KEY, 'A' as isize),
            Cmd::Full => press(h, FULL),
            _ => false,
        }
    }
}
