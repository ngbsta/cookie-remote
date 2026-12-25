# Players

How Cookimote controls whatever is playing on the PC, and how to teach it a new player.

## Three ways, in this order

1. **The player's own way.** Window messages, JSON-RPC, COM, a web page, a command line: whatever the player offers to other programs.
   This is the only way that also reaches subtitles, languages and full screen.
2. **Windows' own list** of what is playing (the one behind the media keys). Most music programs and all browsers are on it.
   It knows title, artist, picture, time and speed. What it does not know, the player's card can add with a key of the player.
3. **The general way**, for everything else. A program counts as a player if Windows' mixer knows a sound of it, and either Windows offers
   it for opening films and music or its title is the name of such a file. A game or a chat program is neither. It gets play, pause and ten
   seconds back and on, by the keys that nearly every player takes.

`src/win/media.rs` looks at them in this order and gives the phone one entry for each program. `src/media.rs` decides which one is chosen.
Nothing is looked at while no phone is connected.

## Rules

- A command goes only to the player that the phone shows. It is never left for Windows to hand to someone else.
- A key is the last resort. It is pressed only while that player is in front; otherwise the player is brought to the front first.
- What a player cannot do is not offered. There is no button that does nothing.
- Nothing is changed in a player's settings and nothing is installed into it. If one setting makes a clear difference, the phone says so once (`hint`).
- Nothing waits for a player that hangs: every question has a limit well under a second.

## A new player

Add one file to `src/win/players/`. The build finds it by itself; no other file changes.

```rust
//! Some Player: is on Windows' list, but shows no subtitles there.
use super::*;

pub static CARDS: &[Card] = &[Card { name: "Some Player", exes: &["someplayer"], films: true, keys: Keys { subs: Key::Type("s"), full: Key::Tap("", "enter"), ..NO_KEYS }, ..CARD }];
```

`CARD` stands for everything that a card does not say:

| Field | Meaning |
| --- | --- |
| `name` | What people call it |
| `exes` | Its programs, in small letters and without `.exe` |
| `listed` | Parts of its name on Windows' list, if that is not the name of its program |
| `films` | Its titles are names of files, so `Die.Hard.1988.1080p.mkv` is shown as `Die Hard (1988)` |
| `browser` | It is a browser: subtitles and full screen are the keys C and F of the page |
| `keys` | Keys for what neither Windows' list nor its own way can do |
| `meet`, `window` | Its own way: begins a conversation, held with the window that `window` picks |
| `by_ear` | It does not say whether it plays, so Windows' mixer is asked |
| `inside` | Programs that it starts to do the work; they are not players of their own |

A player with a way of its own also implements `Talk`: `look` says what is on, `act` does something and says whether it worked.
`talk.rs` has what the conversations have in common: asking a window, pressing a menu item by its number, handing over a piece of memory, all of them
with a limit. `mpc.rs` and `winamp.rs` are good ones to start from.

`look` returns a `Show`. Its fields decide what the phone offers:

| Field | The phone shows |
| --- | --- |
| `dur`, `pos`, `can_seek` | The time and the bar |
| `can_skip` | Ten seconds back and on |
| `can_next`, `can_prev`, `can_rate` | These buttons |
| `subs`, `langs` | `None`: nothing. `Switch`: on and off. `Step`: on, off and the next one. `List`: all of them by name |
| `full` | Full screen |
| `hint` | A tip, once: the name of a text in `web/lang` |

## Trying it

`tests/windows/players.py` installs real players on a Windows machine, plays a film with two languages and two subtitles in them and presses
everything that the phone offers. Add the player to the table at its top and run

```
python tests/windows/pc.py cookimote.exe pictures someplayer
```
