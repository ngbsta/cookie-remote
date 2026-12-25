//! Jellyfin's app for the desktop: on Windows' list. It has a key for full screen, and none for subtitles.
use super::*;

pub static CARDS: &[Card] = &[Card { name: "Jellyfin", exes: &["jellyfinmediaplayer", "jellyfin-media-player", "jellyfindesktop", "jellyfin desktop"], listed: &["jellyfin"], keys: Keys { full: Key::Tap("", "f"), back: Key::Tap("", "left"), on: Key::Tap("", "right"), ..NO_KEYS }, ..CARD }];
