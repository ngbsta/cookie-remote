# Players

This document describes how Cookimote controls media playback on the PC and how support for a new player is added.

## Control methods, in order of priority

1. **The interface of the player.** Window messages, JSON-RPC, COM, a web page or a command line, depending on what the player provides to other programs.
   This is the only method that also covers subtitles, languages and full screen.
2. **The Windows list** of active media (also used by the media keys). It includes most music programs and all browsers.
   It provides title, artist, picture, time and speed. Functions it does not cover can be added in the player's card with a key of the player.
3. **The generic method**, for all other programs. A program is treated as a player if it appears in the Windows volume mixer and either Windows offers
   it for opening videos and music or its title is the name of such a file. Games and chat programs meet neither condition. The generic method provides play, pause and ten
   seconds back and forward, using the keys that nearly every player supports.

`src/win/media.rs` checks these methods in this order and provides the phone with one entry for each program. `src/media.rs` determines which entry is active.
No checks take place while no phone is connected.

## Rules

- A command is sent only to the player displayed on the phone. It is never left to Windows to select a recipient.
- Simulated key presses are the last resort. A key is pressed only while the player is in the foreground; otherwise, the player is brought to the foreground first.
- Functions that a player does not support are not offered. There are no buttons without a function.
- The settings of a player are not modified, and nothing is installed into it. If a setting makes a significant difference, the phone displays a hint once (`hint`).
- Unresponsive players do not block the program: every query has a time limit well below one second.

## Adding a player

Add one file to `src/win/players/`. The build detects it automatically; no other file has to be changed.

```rust
//! Some Player: is on Windows' list, but shows no subtitles there.
use super::*;

pub static CARDS: &[Card] = &[Card { name: "Some Player", exes: &["someplayer"], films: true, keys: Keys { subs: Key::Type("s"), full: Key::Tap("", "enter"), ..NO_KEYS }, ..CARD }];
```

`CARD` supplies the default values for all fields that a card does not specify:

| Field | Meaning |
| --- | --- |
| `name` | The common name of the player |
| `exes` | Its programs, in lowercase letters and without `.exe` |
| `listed` | Parts of its name in the Windows list, if it differs from the name of the program |
| `films` | Its titles are file names, so `Die.Hard.1988.1080p.mkv` is shown as `Die Hard (1988)` |
| `browser` | The program is a browser: subtitles and full screen are controlled with the keys C and F of the page |
| `keys` | Keys for functions covered by neither the Windows list nor the interface of the player |
| `meet`, `window` | The interface of the player: starts a conversation with the window selected by `window` |
| `by_ear` | The player does not report its playback state, so the Windows volume mixer is queried |
| `inside` | Auxiliary programs started by the player; they are not treated as separate players |

A player with its own interface also implements `Talk`: `look` returns the current state, `act` executes a command and reports whether it succeeded.
`talk.rs` contains the functions shared by these conversations: querying a window, selecting a menu item by its number, transferring a block of memory, all of them
with a time limit. `mpc.rs` and `winamp.rs` are suitable starting points.

`look` returns a `Show`. Its fields determine which functions the phone offers:

| Field | Displayed on the phone |
| --- | --- |
| `dur`, `pos`, `can_seek` | The time and the time bar |
| `can_skip` | Ten seconds back and forward |
| `can_next`, `can_prev`, `can_rate` | The corresponding buttons |
| `subs`, `langs` | `None`: nothing. `Switch`: on and off. `Step`: on, off and next. `List`: all entries by name |
| `full` | Full screen |
| `hint` | A hint, displayed once: the name of a text in `web/lang` |

## Testing

`tests/windows/players.py` installs actual players on a Windows machine, plays a video with two languages and two subtitle tracks in them and tests
every function offered on the phone. Add the player to the table at the top of the file and run

```
python tests/windows/pc.py cookimote.exe pictures someplayer
```
