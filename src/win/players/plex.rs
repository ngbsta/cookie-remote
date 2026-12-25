//! Plex: on Windows' list. The app for the desktop has a key for full screen, the one for the living room one for subtitles too.
use super::*;

const DESKTOP: Card = Card { name: "Plex", exes: &["plex"], listed: &["plex"], keys: Keys { full: Key::Tap("", "f"), back: Key::Tap("", "left"), on: Key::Tap("", "right"), ..NO_KEYS }, ..CARD };
pub static CARDS: &[Card] = &[Card { name: "Plex HTPC", exes: &["plex htpc"], listed: &["plex htpc", "plexhtpc"], keys: Keys { subs: Key::Tap("", "s"), full: Key::Tap("", "f11"), ..DESKTOP.keys }, ..DESKTOP }, DESKTOP];
