# 3.0: decisions and progress
Working notes for whoever goes on with this. Deleted before the pre-release.

## Order of work
A name, B devices (and the connection layer), C every phone and tablet, D clipboard, E players and the rest, F remote access, G smoothness, then two reviews, all tests, pre-release from a branch v3.0.
Nothing is released before all of that: release.yml only looks at main and v*. A push to a branch check-<what> runs tests on GitHub's machines (check.yml).

## State
- [x] A name: code, setup, tests written. To do: new pictures in the README at the end (docs/window.png still shows the old name in the list of events).

## Decisions
- The repository was renamed to cookimote before this work began.
- A: the settings are copied, not moved. The old folder stays untouched, so an older version finds its phones again. The new folder counts as complete only once it has a key or devices in it; a file with nothing but the setup's language does not.
- A: old settings that are there but cannot be read (locked) are not replaced by empty ones. Nothing is written until they can be read.
- A: the new program has a second hidden window with the old class name. Older copies and their setup ask that one to leave, so two never run together, whichever is started last.
- A: cookie.local is found and claimed by the same rules as before (cookie2.local if another PC at home has it), next to cookimote.local.
- A: setup installs next to the old folder (...\Programs\Cookimote), keeps the AppId, and clears the old exe, shortcuts, start entry and uninstaller only after everything went well. A folder chosen by hand stays.
- A: the firewall state "closed" is new: no rule at all for this exe, which keeps phones out just as well. The window offers the fix after a few seconds.
