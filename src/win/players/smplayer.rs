//! SMPlayer: a second start of it with an instruction passes that on to the one that is open. How far it is stands in its window.
use super::*;
use crate::media::{Pick, Tracks};
use crate::title;
use crate::plat::uia::Clock;
use std::os::windows::process::CommandExt;
use std::process::{Command, Stdio};

pub static CARDS: &[Card] = &[Card { name: "SMPlayer", exes: &["smplayer"], meet: Some(|| Box::new(Smp { clock: Clock::new(), motion: Motion::new(), dur: 0 })), window: |w| main_window(w) && w.class.contains("QWindow"), inside: &["mpv", "mplayer"], ..CARD }];

struct Smp {
    clock: Clock,
    motion: Motion,
    dur: i64,
}
fn tell(w: &Win, what: &str) -> bool {
    const NO_WINDOW: u32 = 0x0800_0000;
    Command::new(&w.path).args(["-send-action", what]).creation_flags(NO_WINDOW).stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null()).spawn().is_ok()
}
impl Talk for Smp {
    fn look(&mut self, w: &Win) -> Look {
        let name = before_name(&w.title);
        if name == w.title {
            return Look::Nothing;
        }
        let t = self.clock.read(w.hwnd());
        let playing = t.map_or(self.motion.on(), |t| self.motion.plays(t.0, 1000));
        let (pos, dur) = t.unwrap_or((0, 0));
        self.dur = dur;
        Look::On(Show {
            title: title::shown(name), playing, pos, dur, rate: 1.0, can_seek: dur > 0, can_skip: true, can_next: true, can_prev: true, subs: Tracks::Step { off: true }, langs: Tracks::Step { off: false }, full: true, ..Default::default()
        })
    }
    fn act(&mut self, w: &Win, c: &Cmd) -> bool {
        if let Cmd::Seek(to) = c {
            return self.dur > 0 && self.clock.put(*to as f64 / self.dur as f64);
        }
        tell(w, match c {
            Cmd::Toggle => {
                let on = !self.motion.on();
                self.motion.told(on);
                "play_or_pause"
            }
            Cmd::Skip(d) if *d > 0 => "forward1",
            Cmd::Skip(_) => "rewind1",
            Cmd::Next => "play_next",
            Cmd::Prev => "play_prev",
            Cmd::Subs(Pick::Next) => "next_subtitle",
            Cmd::Subs(_) => "sub_visibility",
            Cmd::Lang(_) => "next_audio",
            Cmd::Full => "fullscreen",
            _ => return false,
        })
    }
}
