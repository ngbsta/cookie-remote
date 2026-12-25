# 3.0: decisions and progress
Working notes for whoever goes on with this. Deleted before the pre-release.

## Order of work
A name, B devices (and the connection layer), C every phone and tablet, D clipboard, E players and the rest, F remote access, G smoothness, then two reviews, all tests, pre-release from a branch v3.0.
Nothing is released before all of that: release.yml only looks at main and v*. A push to a branch check-<what> runs tests on GitHub's machines (check.yml).

## State
- [x] A name: code, setup, tests written. To do: new pictures in the README at the end (docs/window.png still shows the old name in the list of events).
- [ ] B devices: connection layer split (src/link.rs, src/local, src/session.rs, src/devices.rs; web/host.js, way.js, crypto.js, link.js), protocol version 3, a key for every device. The list in the window, names on both sides, tests/test_devices.py. Still to come: DPAPI on a real Windows (check-moving, the themes script), the right for remote access (F).
- [x] Themes: every theme is a folder under web/themes (src/themes.rs, web/theme.js, web/themes/README.md), and one row opens the list of them on the phone and in the window. Tests: test_skins.py, also with a folder more and with twelve.
- [x] Asked for later, belongs to 3.0 too: a language chosen on a phone changes the window and every phone, exactly as a theme does. The PC keeps the choice. Tested in all eight languages, both ways (test_language.py). Still to be looked at on a real Windows: the menu of the tray icon follows.

## Decisions
- The repository was renamed to cookimote before this work began.
- A: the settings are copied, not moved. The old folder stays untouched, so an older version finds its phones again. The new folder counts as complete only once it has a key or devices in it; a file with nothing but the setup's language does not.
- A: old settings that are there but cannot be read (locked) are not replaced by empty ones. Nothing is written until they can be read.
- A: the new program has a second hidden window with the old class name. Older copies and their setup ask that one to leave, so two never run together, whichever is started last.
- A: the old .local address is found and claimed by the same rules as before (with a 2 behind it if another PC at home has it), next to cookimote.local.
- A: setup installs next to the old folder (...\Programs\Cookimote), keeps the AppId, and clears the old exe, shortcuts, start entry and uninstaller only after everything went well. A folder chosen by hand stays.
- A: the firewall state "closed" is new: no rule at all for this exe, which keeps phones out just as well. The window offers the fix after a few seconds.
- Themes: a page comes with the theme that is worn and knows only name, colour and small picture of the others. They are fetched when somebody opens the list or the PC changes, so a theme that is not worn costs nothing.
- Language: a phone that had chosen one of its own before 3.0 passes it on if nobody has chosen one on the PC. If somebody has, that one counts for everybody, as with the theme.
- B: a phone is known by its key. When it pairs anew it is recognised by network card and address together (same kind of device), because some repeaters show one card for several phones; a wrong guess would put two phones on one line, which is worse than a second line.
- B: phones that move over from the shared key are not asked for a name, only phones that pair with a code are.
- B: the row "Screen, touch and sound: ready" made room for the devices. What is wrong with touch or sound is now said once in the list of events.
- B: taking off one device closes the shared key, because nobody can tell whether that device still has it. The window says so before.
