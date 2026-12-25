//! Everything on this PC that plays something. There are three ways to one: the player has a way of its own (`players/`),
//! it stands on Windows' own list (`smtc.rs`), or it is only known by the sound it makes, and gets the keys that nearly every player takes.
use super::desk::{self, keys_for, Win, Windows};
use super::players::{self, before_name, main_window, Card, Key, Look, Talk};
use super::smtc::{self, Entry, Smtc};
use super::sound::Sound;
use super::{input, talk};
use crate::keys::tap;
use crate::media::{Cmd, Pick, Program, Seen, Show, Tracks, Volume};
use crate::title;
use std::collections::HashSet;
use std::time::{Duration, Instant};
use windows::core::HSTRING;
use windows::Win32::System::Com::{CoInitializeEx, CoTaskMemFree, COINIT_MULTITHREADED};
use windows::Win32::UI::Shell::{SHAssocEnumHandlers, ASSOC_FILTER_NONE};
use windows::Win32::UI::WindowsAndMessaging::{GetForegroundWindow, GetWindowThreadProcessId, IsHungAppWindow};

/// One that has a way of its own.
struct Open {
    id: String,
    card: &'static Card,
    win: Win,
    talk: Box<dyn Talk>,
    show: Option<Show>,
    /// It did not answer then. It gets a rest before it is asked again, and until then it stays what it was.
    quiet: Option<Instant>,
}
/// One that is only heard.
struct Plain {
    id: String,
    name: String,
    win: Win,
    playing: bool,
}

pub struct Desk {
    list: Smtc,
    sound: Sound,
    windows: Windows,
    wins: Vec<Win>,
    open: Vec<Open>,
    entries: Vec<Entry>,
    plain: Vec<Plain>,
    /// The programs that films and songs can be opened with. Looked up when it is first needed.
    openers: Option<HashSet<String>>,
    /// In which order they appeared, so that the list on the phone does not jump about.
    order: Vec<String>,
    heard: HashSet<String>,
}

/// Programs that Windows offers for films and songs.
fn openers() -> HashSet<String> {
    let mut v = HashSet::new();
    for kind in [".mp4", ".mkv", ".avi", ".mp3", ".flac"] {
        unsafe {
            let Ok(l) = SHAssocEnumHandlers(&HSTRING::from(kind), ASSOC_FILTER_NONE) else { continue };
            loop {
                let mut h = [None];
                let mut n = 0;
                if l.Next(&mut h, Some(&mut n)).is_err() || n == 0 {
                    break;
                }
                if let Some(p) = h[0].take().and_then(|h| h.GetName().ok()) {
                    v.insert(desk::stem(&p.to_string().unwrap_or_default()));
                    CoTaskMemFree(Some(p.0 as *const _));
                }
            }
        }
    }
    v
}

/// The part of a window's title that is about what is on: a file, if there is one in it.
fn on_in(title: &str) -> &str {
    let mut rest = title;
    while let Some(i) = [" - ", " – ", " — ", " | "].iter().filter_map(|s| rest.find(s).map(|i| (i, s.len()))).min() {
        if title::stem(&rest[..i.0]).is_some() {
            return rest[..i.0].trim();
        }
        rest = &rest[i.0 + i.1..];
    }
    if title::stem(rest).is_some() { rest.trim() } else { before_name(title) }
}

fn press(w: &Win, k: Key) -> bool {
    match k {
        Key::None => false,
        Key::Tap(m, n) => keys_for(w.hwnd(), || input::keys(&tap(m, n))),
        Key::Type(t) => keys_for(w.hwnd(), || input::text(t)),
    }
}
/// The key of a player for something that it offers no other way for.
fn key_for(card: &Card, c: &Cmd) -> Key {
    match c {
        Cmd::Subs(Pick::Next) => card.keys.next_subs,
        Cmd::Subs(_) => card.keys.subs,
        Cmd::Lang(_) => card.keys.next_lang,
        Cmd::Full => card.keys.full,
        Cmd::Skip(d) => if *d > 0 { card.keys.on } else { card.keys.back },
        _ => Key::None,
    }
}

/// Whether a window belongs to something on Windows' list.
fn fits(e: &str, w: &Win) -> bool {
    let id = e.to_lowercase();
    w.exe.len() > 2 && (id == w.exe || desk::stem(&id) == w.exe || players::by_listed(e).is_some_and(|c| c.exes.contains(&w.exe.as_str())) || (w.exe.len() > 3 && id.contains(&w.exe)))
}

impl Desk {
    pub fn new() -> Self {
        unsafe {
            let _ = CoInitializeEx(None, COINIT_MULTITHREADED);
        }
        Desk { list: Smtc::new(), sound: Sound::new(), windows: Windows::default(), wins: Vec::new(), open: Vec::new(), entries: Vec::new(), plain: Vec::new(), openers: None, order: Vec::new(), heard: HashSet::new() }
    }

    // ---- sound ----

    pub fn outputs(&mut self) -> (Vec<(String, String)>, String) {
        self.sound.outputs()
    }
    pub fn programs(&mut self) -> Vec<Program> {
        self.sound.programs()
    }
    pub fn volume(&mut self) -> Option<Volume> {
        self.sound.volume()
    }
    pub fn sound(&mut self, c: &Cmd) -> bool {
        self.sound.command(c)
    }

    // ---- players ----

    /// Everything that plays or is paused, each once.
    pub fn look(&mut self) -> Vec<Seen> {
        self.wins = self.windows.all();
        self.meet();
        self.ask();
        let all = self.list.all();
        let (open, wins, heard) = (&self.open, &self.wins, &mut self.heard);
        self.entries = all.into_iter().filter(|e| {
            if e.playing {
                heard.insert(e.id.clone());
            }
            // Stopped is not paused. But some say so when they mean it, and then they were playing before.
            let on = e.playing || e.paused || (heard.contains(&e.id) && !e.title.is_empty());
            let part = |o: &Open| o.card.inside.contains(&desk::stem(&e.id).as_str()) && !wins.iter().any(|w| main_window(w) && fits(&e.id, w));
            on && !open.iter().any(|o| part(o) || (o.show.is_some() && fits(&e.id, &o.win)))
        }).collect();
        self.listen();

        let depth = |f: &dyn Fn(&Win) -> bool| self.wins.iter().find(|w| w.seen && f(w)).map_or(usize::MAX, |w| w.depth);
        let mut v: Vec<Seen> = Vec::new();
        for o in &self.open {
            if let Some(s) = &o.show {
                v.push(Seen { id: o.id.clone(), app: o.card.name.into(), title: s.title.clone(), playing: s.playing, depth: depth(&|w| w.pid == o.win.pid), first: false });
            }
        }
        for e in &self.entries {
            let card = players::by_listed(&e.id);
            v.push(Seen { app: card.map_or_else(|| smtc::readable(&e.id), |c| c.name.into()), title: titled(card, &e.title), playing: e.playing, depth: depth(&|w| fits(&e.id, w)), first: e.first, id: e.id.clone() });
        }
        for p in &self.plain {
            v.push(Seen { id: p.id.clone(), app: p.name.clone(), title: title::shown(on_in(&p.win.title)), playing: p.playing, depth: depth(&|w| w.id == p.win.id), first: false });
        }
        self.order.retain(|i| v.iter().any(|s| s.id == *i));
        for s in &v {
            if !self.order.contains(&s.id) {
                self.order.push(s.id.clone());
            }
        }
        v.sort_by_key(|s| self.order.iter().position(|i| *i == s.id));
        v
    }

    /// Players with a way of their own that have been opened, and those that are gone.
    fn meet(&mut self) {
        let wins = &self.wins;
        self.open.retain_mut(|o| match wins.iter().find(|w| w.id == o.win.id && w.pid == o.win.pid) {
            Some(w) => {
                o.win = w.clone();
                true
            }
            None => false,
        });
        for w in wins {
            let Some((card, meet)) = players::by_exe(&w.exe).and_then(|c| Some((c, c.meet?))) else { continue };
            if (card.window)(w) && !self.open.iter().any(|o| o.win.pid == w.pid) {
                self.open.push(Open { id: format!("{}:{}", w.exe, w.pid), card, win: w.clone(), talk: meet(), show: None, quiet: None });
            }
        }
    }
    fn ask(&mut self) {
        let voices = if self.open.iter().any(|o| o.card.by_ear) { self.sound.voices() } else { Vec::new() };
        for o in &mut self.open {
            if o.card.by_ear && voices.iter().any(|v| v.pid == o.win.pid) {
                o.talk.heard(voices.iter().any(|v| v.pid == o.win.pid && v.on));
            }
            if o.quiet.is_some_and(|t| t.elapsed() < Duration::from_secs(3)) {
                continue;
            }
            let hung = unsafe { IsHungAppWindow(o.win.hwnd()) }.as_bool();
            let answer = if hung { Look::Quiet } else { o.talk.look(&o.win) };
            o.quiet = matches!(answer, Look::Quiet).then(Instant::now);
            match answer {
                Look::On(s) => o.show = Some(s),
                Look::Nothing => o.show = None,
                Look::Quiet => {}
            }
        }
    }
    /// Players nobody knows: they make a sound, and Windows would open films or songs with them. A game or a chat does not get here.
    fn listen(&mut self) {
        let voices = self.sound.voices();
        let silent = voices.is_empty() && self.sound.volume().is_none();
        let mut found: Vec<Plain> = Vec::new();
        for w in self.wins.iter().filter(|w| main_window(w)) {
            let file = title::stem(on_in(&w.title)).is_some();
            let heard = voices.iter().any(|v| desk::stem(&v.path) == w.exe);
            // A PC without any sound output has no mixer to look at: then the name of a film in the title has to do.
            if !(heard || (silent && file)) || players::by_exe(&w.exe).is_some() || found.iter().any(|p| p.win.exe == w.exe) || self.entries.iter().any(|e| fits(&e.id, w)) {
                continue;
            }
            if !self.openers.get_or_insert_with(openers).contains(&w.exe) && !(file && heard) {
                continue;
            }
            let id = format!("{}:{}", w.exe, w.pid);
            let was = self.plain.iter().find(|p| p.id == id);
            let playing = if heard { voices.iter().any(|v| v.on && desk::stem(&v.path) == w.exe) } else { was.is_none_or(|p| p.playing) };
            found.push(Plain { id, name: desk::about(&w.path), win: w.clone(), playing });
        }
        self.plain = found;
    }

    pub fn show(&mut self, id: &str) -> Option<Show> {
        if let Some(o) = self.open.iter().find(|o| o.id == id) {
            return o.show.clone();
        }
        if let Some(e) = self.entries.iter().find(|e| e.id == id) {
            let mut s = self.list.show(e)?;
            let card = players::by_listed(id);
            s.title = titled(card, &s.title);
            if let Some(k) = card.map(|c| c.keys) {
                let has = |k: Key| k != Key::None;
                s.subs = if has(k.next_subs) { Tracks::Step { off: has(k.subs) } } else if has(k.subs) { Tracks::Switch } else { Tracks::None };
                s.langs = if has(k.next_lang) { Tracks::Step { off: false } } else { Tracks::None };
                s.full = has(k.full);
                s.can_skip = !s.can_seek && has(k.back);
            }
            return Some(s);
        }
        let p = self.plain.iter().find(|p| p.id == id)?;
        Some(Show { title: title::shown(on_in(&p.win.title)), playing: p.playing, rate: 1.0, can_skip: true, ..Default::default() })
    }

    /// Which player it is, if it is one that everybody knows. For the log.
    pub fn called(&self, id: &str) -> &'static str {
        self.open.iter().find(|o| o.id == id).map(|o| o.card).or_else(|| players::by_listed(id)).map_or("a player without a card", |c| c.name)
    }
    pub fn act(&mut self, id: &str, c: &Cmd) -> bool {
        if let Some(o) = self.open.iter_mut().find(|o| o.id == id) {
            // One that hangs would make every touch wait. One that was only busy for a moment listens again.
            if o.quiet.is_some() && unsafe { IsHungAppWindow(o.win.hwnd()) }.as_bool() {
                return false;
            }
            let ok = o.talk.act(&o.win, c);
            if ok {
                o.quiet = None;
            }
            return ok;
        }
        if let Some(e) = self.entries.iter().find(|e| e.id == id) {
            if self.list.act(e, c) {
                return true;
            }
            // Its own key instead, in the window that shows it: a browser can have several.
            let Some(k) = players::by_listed(id).map(|card| key_for(card, c)).filter(|k| *k != Key::None) else { return false };
            let mine = || self.wins.iter().filter(|w| main_window(w) && fits(id, w));
            return match mine().find(|w| !e.title.is_empty() && w.title.contains(&e.title)).or_else(|| mine().next()) {
                Some(w) => press(w, k),
                None => false,
            };
        }
        let Some(p) = self.plain.iter_mut().find(|p| p.id == id) else { return false };
        let k = match c {
            Cmd::Toggle => "space",
            Cmd::Skip(d) if *d > 0 => "right",
            Cmd::Skip(_) => "left",
            _ => return false,
        };
        let ok = press(&p.win, Key::Tap("", k));
        if ok && *c == Cmd::Toggle {
            p.playing = !p.playing;
        }
        ok
    }

    /// Whether a browser is in front: its keys work even for what is on no list.
    pub fn web(&mut self) -> bool {
        self.browser().is_some()
    }
    fn browser(&self) -> Option<(Win, &'static Card)> {
        let h = unsafe { GetForegroundWindow() };
        let mut pid = 0;
        unsafe { GetWindowThreadProcessId(h, Some(&mut pid)) };
        let exe = desk::stem(&desk::path_of(pid));
        let card = players::by_exe(&exe).filter(|c| c.browser)?;
        Some((Win { id: h.0 as isize, pid, exe, ..Default::default() }, card))
    }
    pub fn web_key(&mut self, c: &Cmd) {
        if let Some((w, card)) = self.browser() {
            press(&w, key_for(card, c));
        }
    }
}
impl Drop for Desk {
    fn drop(&mut self) {
        talk::deaf();
    }
}

/// Film players put the name of the file on the list. Of a page or a song nothing is changed.
fn titled(card: Option<&Card>, t: &str) -> String {
    if card.map_or(title::stem(t).is_some(), |c| c.films) { title::shown(t) } else { t.into() }
}
