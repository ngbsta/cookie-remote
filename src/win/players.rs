//! What we know about particular players. Each has a file of its own in `players/`, and the build finds these files by itself:
//! a new player is a new file, and nothing else has to change. `docs/players.md` says what one looks like.
use super::desk::Win;
use crate::media::{Cmd, Show};
use std::time::{Duration, Instant};

/// A key of the player's own, for what it offers no other way for. It is only ever pressed while the player is in front.
#[derive(Clone, Copy, PartialEq)]
pub enum Key {
    None,
    /// Letters for Ctrl, Alt, Shift and Windows, and the name of the key, both as in `keys.rs`.
    Tap(&'static str, &'static str),
    /// A character, wherever it is on the keyboard.
    Type(&'static str),
}

#[derive(Clone, Copy)]
pub struct Keys {
    /// Subtitles on and off, the next ones, and the next language.
    pub subs: Key,
    pub next_subs: Key,
    pub next_lang: Key,
    pub full: Key,
    /// A step back and on, for one that cannot be told a place.
    pub back: Key,
    pub on: Key,
}
pub const NO_KEYS: Keys = Keys { subs: Key::None, next_subs: Key::None, next_lang: Key::None, full: Key::None, back: Key::None, on: Key::None };

pub struct Card {
    /// What people call it.
    pub name: &'static str,
    /// Its programs, in small letters and without ".exe".
    pub exes: &'static [&'static str],
    /// Parts of what it is called on Windows' own list, in small letters, if that is not the name of its program.
    pub listed: &'static [&'static str],
    /// It has a way of its own: begins a conversation with one copy of it.
    pub meet: Option<fn() -> Box<dyn Talk>>,
    /// Which of its windows that is held with.
    pub window: fn(&Win) -> bool,
    /// For what Windows' list cannot do.
    pub keys: Keys,
    /// It does not say whether it plays, so the mixer is asked.
    pub by_ear: bool,
    /// Programs that it starts to do the work. They are not players of their own while it is open.
    pub inside: &'static [&'static str],
    /// Its titles are names of files.
    pub films: bool,
    pub browser: bool,
}
/// Everything a card does not say.
pub const CARD: Card = Card { name: "", exes: &[], listed: &[], meet: None, window: main_window, keys: NO_KEYS, by_ear: false, inside: &[], films: false, browser: false };

pub fn main_window(w: &Win) -> bool {
    w.seen && !w.title.is_empty()
}

pub enum Look {
    /// It has nothing loaded.
    Nothing,
    /// It did not answer just now.
    Quiet,
    On(Show),
}

/// A conversation with one player. Nothing in it may wait for longer than a moment.
pub trait Talk {
    /// What is on. Asked every second, and more often right after a command.
    fn look(&mut self, w: &Win) -> Look;
    /// Does it. False if it cannot or did not answer.
    fn act(&mut self, w: &Win, c: &Cmd) -> bool;
    /// For one that does not say whether it plays: whether Windows' mixer has it making a sound.
    fn heard(&mut self, _on: bool) {}
}

/// Whether it plays, for players that only say how far they are.
pub struct Motion {
    pos: i64,
    since: Instant,
    on: bool,
}
impl Motion {
    pub fn new() -> Self {
        Motion { pos: i64::MIN, since: Instant::now(), on: false }
    }
    /// `grain` is the smallest step in which the player tells its place, in milliseconds.
    pub fn plays(&mut self, pos: i64, grain: i64) -> bool {
        let t = self.since.elapsed();
        if pos != self.pos {
            // A jump says nothing; only time that goes by the way it should does.
            let run = pos - self.pos;
            self.on = if self.pos == i64::MIN { self.on } else { run > 0 && run <= t.as_millis() as i64 * 5 + grain * 2 };
            (self.pos, self.since) = (pos, Instant::now());
        } else if t > Duration::from_millis(grain as u64 + 450) {
            self.on = false;
        }
        self.on
    }
    /// It was told to play or to stop: believe that until it shows something else.
    pub fn told(&mut self, on: bool) {
        (self.on, self.since) = (on, Instant::now());
    }
    pub fn on(&self) -> bool {
        self.on
    }
}

include!(concat!(env!("OUT_DIR"), "/players.rs"));

pub fn all() -> impl Iterator<Item = &'static Card> {
    ALL.iter().flat_map(|c| c.iter())
}
pub fn by_exe(exe: &str) -> Option<&'static Card> {
    all().find(|c| c.exes.contains(&exe))
}
/// For a name on Windows' list, which is that of its program or something that it chose itself.
pub fn by_listed(id: &str) -> Option<&'static Card> {
    let id = id.to_lowercase();
    let own = super::desk::stem(&id);
    all().find(|c| c.exes.contains(&own.as_str()) || c.listed.iter().any(|l| id.contains(l)))
}

/// Takes the name of the player from the end of a title: "Die Hard.mkv - VLC media player".
pub fn before_name(title: &str) -> &str {
    [" - ", " – ", " — ", " | "].iter().filter_map(|s| title.rfind(s)).max().map_or(title, |i| title[..i].trim())
}
