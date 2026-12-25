//! MPC-HC and MPC-BE: both can be steered by another program, with texts that go back and forth between two windows.
//! Usually that is agreed on when they are started, but they also take it from a second start, and that is what we pretend to be.
use super::*;
use crate::media::{Pick, Tracks};
use crate::title;
use crate::plat::talk::{ear, forget, hand, press, said, said_text, wide_bytes};
use windows::Win32::Foundation::HWND;

const HC: Card = Card { name: "MPC-HC", exes: &["mpc-hc", "mpc-hc64", "mpc-hc_nvo", "mpc-hc64_nvo"], meet: Some(|| Box::new(Mpc::new(false))), window: |w| w.class == "MediaPlayerClassicW", ..CARD };
pub static CARDS: &[Card] = &[HC, Card { name: "MPC-BE", exes: &["mpc-be", "mpc-be64"], meet: Some(|| Box::new(Mpc::new(true))), window: |w| w.class.starts_with("MPC-BE") || w.class == "MediaPlayerClassicW", ..HC }];

const START: usize = 0x6ABE51;
const HELLO: usize = 0x5000_0000;
const MODE: usize = 0x5000_0002;
const PLAYING: usize = 0x5000_0003;
const SUBS: usize = 0x5000_0004;
const LANGS: usize = 0x5000_0005;
const PLACE: usize = 0x5000_0007;
// Menu items that both know by the same number.
const FULL: usize = 830;
const TOGGLE: usize = 889;
const FILE_BACK: usize = 919;
const FILE_ON: usize = 920;
const LANG_NEXT: usize = 952;
const SUBS_NEXT: usize = 954;
const SUBS_SWITCH: usize = 956;

fn tell(h: HWND, what: usize, text: &str) -> bool {
    hand(h, what, &wide_bytes(text)).is_some()
}

struct Mpc {
    be: bool,
    /// The window it knows us by.
    met: isize,
    motion: Motion,
    rate: f64,
    file: String,
}
impl Mpc {
    fn new(be: bool) -> Self {
        Mpc { be, met: 0, motion: Motion::new(), rate: 1.0, file: String::new() }
    }
    /// "Like a second start that asks for nothing but to be listened to."
    fn meet(&mut self, h: HWND) -> bool {
        let Some(me) = ear().map(|e| e.0 as isize) else { return false };
        if self.met != me || said(h, HELLO).is_none() {
            forget(h, HELLO);
            let mut b = 2u32.to_le_bytes().to_vec();
            b.extend(wide_bytes("/slave"));
            b.extend(wide_bytes(&me.to_string()));
            if hand(h, START, &b).is_none() {
                return false;
            }
            self.met = me;
            for _ in 0..12 {
                if said(h, HELLO).is_some() {
                    return true;
                }
                std::thread::sleep(Duration::from_millis(20));
            }
            return false;
        }
        true
    }
}

/// The parts of a text between bars. One that belongs to a name has a backslash in front.
pub fn parts(s: &str) -> Vec<String> {
    let mut v = vec![String::new()];
    let mut c = s.chars().peekable();
    while let Some(x) = c.next() {
        match x {
            '\\' if c.peek() == Some(&'|') => {
                c.next();
                v.last_mut().expect("one").push('|');
            }
            '|' => v.push(String::new()),
            _ => v.last_mut().expect("one").push(x),
        }
    }
    v
}
/// "S: English [eng]|S: Deutsch [deu]|S: No subtitles|1": the names, and which one is in use.
fn tracks(s: &str, off: bool) -> Tracks {
    let mut p = parts(s);
    let at = p.pop().and_then(|n| n.trim().parse::<usize>().ok());
    // The part that opens the file adds one more to its own: none at all. That is always the last, so the numbers stay right without it.
    if off && p.last().is_some_and(|n| n.ends_with("No subtitles")) {
        p.pop();
    }
    let names: Vec<String> = p.iter().map(|n| n.strip_prefix("S: ").or(n.strip_prefix("A: ")).unwrap_or(n).into()).collect();
    if names.is_empty() || (!off && names.len() < 2) { Tracks::None } else { Tracks::List { at: at.filter(|i| *i < names.len()), names, off } }
}

impl Talk for Mpc {
    fn look(&mut self, w: &Win) -> Look {
        let h = w.hwnd();
        let ask = || hand(h, 0xA000_3002, &wide_bytes(""));
        if !self.meet(h) {
            return Look::Quiet;
        }
        forget(h, PLAYING);
        match ask() {
            None => return Look::Quiet,
            // It forgets who listens with every film that is opened from outside. Then it does not take the question either.
            Some(0) => {
                self.met = 0;
                if !self.meet(h) || ask().unwrap_or(0) == 0 {
                    return Look::Quiet;
                }
            }
            Some(_) => {}
        }
        // Silence means that nothing is loaded.
        let Some(on) = said_text(h, PLAYING).map(|t| parts(&t)).filter(|p| p.len() > 4) else { return Look::Nothing };
        let secs = |s: &str| (s.trim().parse::<f64>().unwrap_or(0.0) * 1000.0) as i64;
        let place = || tell(h, 0xA000_3004, "").then(|| said_text(h, PLACE)).flatten().map(|t| secs(&t));
        let Some(mut pos) = place() else { return Look::Quiet };
        if self.file != on[3] {
            // Another film. It starts at its own speed, and what was heard about playing may be about the last one.
            (self.file, self.rate) = (on[3].clone(), 1.0);
            if said(h, MODE).is_none() {
                self.motion.plays(pos, 1);
                std::thread::sleep(Duration::from_millis(130));
                pos = place().unwrap_or(pos);
            }
        }
        let seen = self.motion.plays(pos, 100);
        let playing = said_text(h, MODE).map_or(seen, |m| m.trim() == "0");
        let name = Some(&on[0]).filter(|t| !t.is_empty() && !on[3].contains(t.as_str())).cloned();
        let subs = said_text(h, SUBS).map(|t| tracks(&t, true)).unwrap_or_default();
        Look::On(Show {
            title: name.unwrap_or_else(|| title::shown(&on[3])), playing, pos, dur: secs(&on[4]), rate: self.rate, can_seek: secs(&on[4]) > 0, can_next: true, can_prev: true, can_rate: true,
            // MPC-BE strings the names of subtitles that are inside a file together, so they cannot be told apart.
            subs: if self.be && subs != Tracks::None { Tracks::Step { off: true } } else { subs },
            langs: said_text(h, LANGS).map(|t| tracks(&t, false)).unwrap_or_default(), full: true, ..Default::default()
        })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        let h = w.hwnd();
        match c {
            Cmd::Toggle => press(h, TOGGLE),
            Cmd::Next => press(h, FILE_ON),
            Cmd::Prev => press(h, FILE_BACK),
            Cmd::Seek(to) => tell(h, 0xA000_2000, &format!("{:.3}", *to as f64 / 1000.0)),
            Cmd::Skip(d) => tell(h, 0xA000_3005, &(d / 1000).to_string()),
            Cmd::Rate(r) => {
                self.rate = *r;
                tell(h, 0xA000_4008, &r.to_string())
            }
            Cmd::Subs(Pick::Switch) => press(h, SUBS_SWITCH),
            Cmd::Subs(Pick::Next) => press(h, SUBS_NEXT),
            Cmd::Subs(Pick::Off) => tell(h, 0xA000_2005, "-1"),
            Cmd::Subs(Pick::At(i)) => tell(h, 0xA000_2005, &i.to_string()),
            Cmd::Lang(Pick::At(i)) => tell(h, 0xA000_2004, &i.to_string()),
            Cmd::Lang(_) => press(h, LANG_NEXT),
            Cmd::Full => press(h, FULL),
            _ => false,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn lists() {
        assert_eq!(parts("a\\|b|c||7"), ["a|b", "c", "", "7"]);
        let l = |t: Tracks| match t { Tracks::List { names, at, off } => (names.join(","), at, off), _ => Default::default() };
        assert_eq!(l(tracks("S: English [eng]|S: Turkish [tur]|S: No subtitles|1", true)), ("English [eng],Turkish [tur]".into(), Some(1), true));
        assert_eq!(l(tracks("S: English|S: No subtitles|1", true)), ("English".into(), None, true));
        assert_eq!(l(tracks("English|-1", true)), ("English".into(), None, true));
        assert_eq!((tracks("-1", true), tracks("A: only one|0", false)), (Tracks::None, Tracks::None));
    }
}
