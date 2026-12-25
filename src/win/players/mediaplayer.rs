//! The players of Windows 11 itself: both on its list, both with F11 and Alt+Enter for full screen.
use super::*;

pub static CARDS: &[Card] = &[
    Card { name: "Media Player", exes: &["microsoft.media.player"], listed: &["zunemusic"], keys: Keys { full: Key::Tap("", "f11"), ..NO_KEYS }, films: true, ..CARD },
    Card { name: "Films & TV", exes: &["video.ui"], listed: &["zunevideo"], keys: Keys { full: Key::Tap("a", "enter"), ..NO_KEYS }, films: true, ..CARD },
];
