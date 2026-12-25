//! mpv, and the players that are mpv inside: on Windows' list since version 0.39. The rest are its own keys.
use super::*;

const KEYS: Keys = Keys { subs: Key::Type("v"), next_subs: Key::Type("j"), next_lang: Key::Type("#"), full: Key::Type("f"), back: Key::Tap("", "left"), on: Key::Tap("", "right") };
pub static CARDS: &[Card] = &[Card { name: "mpv", exes: &["mpv", "mpvnet"], listed: &["mpv"], keys: KEYS, films: true, ..CARD }];
