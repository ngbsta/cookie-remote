//! Winamp, and players that answer the way it did: one of the oldest ways to steer a player.
use super::*;
use crate::plat::talk::{ask, number, press};
use windows::Win32::UI::WindowsAndMessaging::WM_USER;

pub static CARDS: &[Card] = &[Card { name: "Winamp", exes: &["winamp", "wacup"], meet: Some(|| Box::new(Winamp)), window: |w| w.class == "Winamp v1.x", ..CARD }];

const STATE: isize = 104;
const TIME: isize = 105;
const SEEK: isize = 106;
const PREV: usize = 40044;
const PLAY: usize = 40045;
const TOGGLE: usize = 40046;
const NEXT: usize = 40048;

struct Winamp;
/// "12. Artist - Title - Winamp [Paused]"
fn song(title: &str) -> (String, String) {
    let t = title.rfind(" - Winamp").or_else(|| title.rfind(" - WACUP")).map_or(title, |i| &title[..i]);
    let t = t.split_once(". ").filter(|(n, _)| !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit())).map_or(t, |x| x.1);
    t.split_once(" - ").map_or((String::new(), t.to_string()), |(a, b)| (a.into(), b.into()))
}
impl Talk for Winamp {
    fn look(&mut self, w: &Win) -> Look {
        let h = w.hwnd();
        let Some(state) = number(h, WM_USER, 0, STATE) else { return Look::Quiet };
        if state != 1 && state != 3 {
            return Look::Nothing;
        }
        let pos = number(h, WM_USER, 0, TIME).unwrap_or(0).max(0);
        // -1 while it does not know, as for a station.
        let dur = number(h, WM_USER, 2, TIME).filter(|n| *n > 0).or_else(|| number(h, WM_USER, 1, TIME).map(|s| s * 1000)).unwrap_or(0).max(0);
        let (artist, title) = song(&w.title);
        Look::On(Show { title, artist, playing: state == 1, pos, dur, rate: 1.0, can_seek: dur > 0, can_next: true, can_prev: true, ..Default::default() })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        let h = w.hwnd();
        let to = |ms: i64| ask(h, WM_USER, ms.max(0) as usize, SEEK).is_some();
        match c {
            Cmd::Toggle => press(h, if number(h, WM_USER, 0, STATE) == Some(0) { PLAY } else { TOGGLE }),
            Cmd::Next => press(h, NEXT),
            Cmd::Prev => press(h, PREV),
            Cmd::Seek(ms) => to(*ms),
            Cmd::Skip(d) => number(h, WM_USER, 0, TIME).is_some_and(|p| to(p + d)),
            _ => false,
        }
    }
}
