//! Players that are on Windows' list and need nothing more than a name people know.
use super::*;

pub static CARDS: &[Card] = &[
    Card { name: "Spotify", exes: &["spotify"], listed: &["spotify"], ..CARD },
    Card { name: "Apple Music", exes: &["applemusic"], listed: &["applemusic"], ..CARD },
    Card { name: "Amazon Music", exes: &["amazon music"], listed: &["amazon music", "amazonmusic", "amazonmobilellc"], ..CARD },
    Card { name: "TIDAL", exes: &["tidal"], listed: &["tidal"], ..CARD },
    Card { name: "Deezer", exes: &["deezer"], listed: &["deezer"], ..CARD },
    Card { name: "foobar2000", exes: &["foobar2000"], listed: &["foobar2000"], ..CARD },
    Card { name: "MediaMonkey", exes: &["mediamonkey", "mediamonkeyengine"], listed: &["mediamonkey"], ..CARD },
    Card { name: "Netflix", listed: &["netflix"], keys: Keys { full: Key::Tap("", "f"), ..NO_KEYS }, ..CARD },
    Card { name: "Prime Video", listed: &["primevideo"], keys: Keys { full: Key::Tap("", "f"), ..NO_KEYS }, ..CARD },
    Card { name: "Disney+", listed: &["disney"], keys: Keys { full: Key::Tap("", "f"), ..NO_KEYS }, ..CARD },
    Card { name: "Steam", exes: &["steamwebhelper"], listed: &["steam"], ..CARD },
];
