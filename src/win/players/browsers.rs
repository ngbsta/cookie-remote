//! Browsers: on Windows' list by themselves. C and F are what YouTube and many others take for subtitles and full screen.
use super::*;

const KEYS: Keys = Keys { subs: Key::Tap("", "c"), full: Key::Tap("", "f"), back: Key::Tap("", "left"), on: Key::Tap("", "right"), ..NO_KEYS };
const B: Card = Card { browser: true, keys: KEYS, ..CARD };
pub static CARDS: &[Card] = &[
    Card { name: "Chrome", exes: &["chrome"], listed: &["chrome"], ..B },
    Card { name: "Edge", exes: &["msedge"], listed: &["msedge", "microsoftedge"], ..B },
    Card { name: "Firefox", exes: &["firefox"], listed: &["firefox", "308046b0af4a39cb"], ..B },
    Card { name: "Brave", exes: &["brave"], listed: &["brave"], ..B },
    Card { name: "Opera", exes: &["opera"], listed: &["opera"], ..B },
    Card { name: "Vivaldi", exes: &["vivaldi"], listed: &["vivaldi"], ..B },
    Card { name: "Arc", exes: &["arc"], listed: &["arc.exe", "thebrowsercompany"], ..B },
    Card { name: "Zen", exes: &["zen"], ..B },
];
