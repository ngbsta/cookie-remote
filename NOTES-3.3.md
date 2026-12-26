# Notes on 3.3 (this file never goes into a release)

The order of work and every rule stand in the instructions of 26 December 2026 (a file that is not in the repository). The design is a page that is not in the repository either.
How the tests are run, and what GitHub's machines are like: `git show origin/work-3.2:NOTES-3.2.md`.

## Where it stands

| Step | |
| --- | --- |
| Before | done: branch, the two commits of work-3.2, access to the repository. 3.2.1 is the latest release, main is at 57a3f4d |
| 1 Core, proof for iOS and Android, notifications, three trials, plan | core split; keyboard trial works; notifications written, being tried on a real Windows; the line in the log is there |
| 2 Main window, pairing, list | not begun |

## 3.2.1, measured once, to compare with at the end

| | |
| --- | --- |
| Setup, silent, on windows-latest | (being measured) |
| In the tray: processor, memory | (being measured) |
| With its window: processor, memory, web view | (being measured) |
| Page of the phone, packed | 264 KB |
| Little page: door.js / packed page | 152,691 bytes / about 79 KB |
| Downloads | Setup 4.8 MB, Portable 3.8 MB |

## The core

- 98f3f8d moves `door/seal.js`, `code.js` and `way.js` and nothing else: the page that `door/build.py` makes was the same, byte for byte.
- 1a13809 and 258c351 split: the state of the connection (`web/core/link.js`) from what the phone writes about it (`web/state.js`), the live picture (`mirror.js`) from fingers and zoom
  (`web/screen.js`), the known PCs (`known.js`) and the way (`far.js`) from `door/door.js`. A platform brings `host`, `store`, `line` and the camera (`web/scan.js`).
- `tests/test_code.py` watches the borders. Each was broken on purpose once, and the test failed each time: the page, a kind of device, a socket, words of the screens. It also finds every name
  that a page or a theme uses and nobody brings (`tests/names.js`): two such faults had slipped through the split.
- Pictures of 440 phone screens before and after: 74 differ, and 117 differ between two runs of 3.2.1 itself (clock, flames, pictures a second). Nothing that is not such a thing.

## Trials

### 1. Keyboard: works
WebView2 158 on windows-latest, keys pressed with SendInput. A page that has gone to the whole screen itself (`requestFullscreen`, the program makes its window borderless on
`ContainsFullScreenElementChanged`) and called `navigator.keyboard.lock()` gets every key, and the window in front stays:

| Key | In a window | On the whole screen, locked |
| --- | --- | --- |
| Alt+Tab, Win, Win+D, Alt+Esc, Ctrl+Esc, Win+R | this PC does it, the page sees only the first key | the page gets all of it, this PC does nothing |
| Esc, Ctrl+W, F5, F11, Ctrl+P, F10, Alt+F4, Alt alone | the page | the page |
| Alt+Space | the page gets Alt only | the page gets Alt, and of Space only that it was let go |
| Volume | the page (and Windows, unless it is stopped) | the same |
| Print Screen | this PC takes it | this PC takes it |

There is no question and no bubble that says how to leave. Holding Esc does not leave either, so that is ours to do. `lock()` in a window is accepted and changes nothing.

### 2. Connection from inside WebView2
(not yet)

### 3. Speed of the picture
Every device that has looked for ten seconds or more leaves one line in the log once it stops (`src/tally.rs`): pictures a second while something moved and in the worst second, how long until a
picture was seen, KB a second, the quality that was chosen and the one it really was, at home or from afar. Measurements on GitHub's machine: (not yet)

## Notifications
- Why a click on the old kind led nowhere: (being tried, `lab/balloon.py`)
- Now they are those of Windows itself (`src/win/toast.rs`): the name stands under `HKCU\Software\Classes\AppUserModelId\ngbsta.Cookimote`, the click comes to a COM class of our own. If the
  program does not run any more, Windows starts a short copy for it. If it runs with other rights than the desktop, the short copy passes the click on.
- Files that a device sends one after the other are one notification (`src/files.rs`, 1.2 s without a new one ends it). A click opens the folder with them selected and never the files.
- GitHub's machines are in their first hour after signing in, in which Windows shows no old notifications and "Do not disturb" is on: the test (`tests/windows/note.py`) presses the bell first.

## Plan

**The way.** A PC that controls another one is to it what a phone is: it calls with `web/core/`, brings screens of its own and says so in its letters (`talk`), and besides `mate: 1`, the number of
the conversation between PCs. Whoever does not say that is older than 3.3. Nothing of the protocol is written a second time in Rust.

**Files**
- `web/window/`: the main window (three tabs, adding a device). `web/remote/`: the remote screen (bar, mouse, keyboard). `web/own/`: what both have in common with their program: the line and
  the store of known PCs.
- `src/mates.rs`: the paired PCs, both directions in one record, in `pcs.json` beside the settings: our pair of keys (locked by Windows), its public key, hub and slot, its addresses at home,
  how it comes to us, how its window was last. In memory a PC stands in the same list as the phones, so names, letters and taking it off are one piece of code.
- `src/remote/line.rs`: the line. The page speaks to its own program (127.0.0.1 with the token, like `/pcws`), and that to the PC's web server at home, or to the introduction service. The same file
  takes letters in from the home network, inside today's web server: at most 12 on a line, 16,000 characters each, few lines at once, no answer to what does not open, shut on a strange network.
- `src/remote/pairing.rs`: the conversation in which two PCs become each other's. `src/desk.rs`: who controls whom, decided in one place by the PC that is to be controlled.
- `src/win/far.rs`: the windows with a remote screen. `src/win/badge.rs`: the small sign on the PC that is controlled.

**New messages**
- In the sealed answer to the six digits, in `join`, `offer` and `ok`: `mate: 1`.
- In the first conversation of two PCs: `mate` with name, public key, hub, slot, addresses; whether this side is sure that both are in one house; `yes`; `keep`; `kept`. The one whose code was typed
  writes last. What is left over when it breaks in between answers "gone" for 90 days, and the other side then takes it off.
- Letters: `gone` (taken off the list, right now) and `look` (a question that is answered with `here` or `gone`).
- Answers to an offer: `no: busy` with who controls it, `no: managing`, `no: same` (both at the same moment: the smaller hub wins). An offer with `take: true` takes over.
- `view` with `rate: 0`: no limit but the network. New ones for keys that are held (`K`), for back and forward, for the keyboard layout.

**Risks**
- WebView2 may slow the timers of a page that nobody sees while it connects. To be measured.
- The free service: a code that is always there costs calls. Only while it can be seen, and not for longer than 15 minutes without a touch.
- Two PCs of one release may be of two builds: `mate` counts up whenever the conversation changes.
