//! Stremio: on Windows' list. Its keys are those that it shows in its own settings.
use super::*;

pub static CARDS: &[Card] = &[Card { name: "Stremio", exes: &["stremio", "stremio-shell-ng", "stremio-runtime"], listed: &["stremio"], keys: Keys { subs: Key::Tap("", "c"), full: Key::Tap("", "f"), back: Key::Tap("", "left"), on: Key::Tap("", "right"), ..NO_KEYS }, ..CARD }];
