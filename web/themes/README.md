# Themes

Every folder here is a theme. A new folder is a new theme: nothing else has to be changed, and it appears in the list on the phones and in the window.
Whatever a folder does not have is taken from the page as it is without a theme, which is the first one, Milk. A folder with nothing but a `theme.json` looks like Milk under another name.

| File | What it is |
| --- | --- |
| `theme.json` | see below; the only file that has to be there |
| `look.webp` | the small picture in the list, 208×136 |
| `both.css`, `phone.css`, `window.css` | styles for both pages, for the phone, for the window on the PC |
| `phone.js`, `window.js` | the scene, see below |
| `pics/*.webp` | pictures: `url(pics/name.webp)` in styles, `picture('name')` in code |
| `fonts/*.woff2`, `fonts/*.txt` | letters and their licences |

`theme.json`:

- `name`: in the eight languages. The English one stands in for any that are missing.
- `place`: where it stands in the list.
- `bar`: the colour around the page in a browser.
- `frame`: the title bar of the window on the PC, the line around it, and the letters in it.
- `letters`: name of a font → file under `fonts`.
- `words`: what only this theme says, `{"name": {"en": "%1 baked", …}}`. In code: `say('name', …)`.
- `phone`, `window`: the files for a page and their order, if there are more than the usual ones.
- `layout`: `true` if the theme brings a layout of its own for the phone, see below.

Rules that keep every theme usable:

- The name of the folder is a class of `<html>`. Every rule starts with `html.<name>` or with something that only this theme puts on the page, so a theme that is not worn changes nothing
  (`tests/test_code.py`).
- A theme never adds, moves or resizes a button, unless it brings a whole layout of its own. The thumb finds every key without looking, in all of the others.
- The code runs in a scope of its own and returns what it wants to hear about: `on`, `off`, `size`, `marks` in both pages; `sheet`, `film`, `vol`, `time`, `fingers`, `tapped`, `held` on the phone; `state` in the window. All of them are optional.
- `off` takes everything away again. With "Reduce Motion", and while nobody looks, nothing moves.
- Text keeps a contrast of at least 4.5 (`tests/test_contrast.py`).

## Layouts

Most themes are a coat over the page as it is. A theme with `"layout": true` in its `theme.json` arranges the phone page anew instead: Plain is the only one so far. What it does not bring is
the work itself. It takes the page's own elements and puts them somewhere else, and every button keeps the code it has anyway, so nothing is done in two places. Only what the page does not have
yet is made new, in Plain a menu, the line with the film and the list "More".

- `on` moves the elements, `off` puts every one of them back where it was. Both may come at any moment, with a finger on the glass, with the keyboard open, in the middle of a film: nothing
  may stay pressed, and the connection never notices (`tests/test_plain.py turns`).
- In `phone.css` and the other styles of such a theme `html.<name>` counts for more than any rule of the page (`src/themes.rs`), so a rule of its own always wins, whatever the page says.
- `phone.js` returns a `layout` as well, an object the page asks where the other layout does something else. The page knows it as `LAY`, and all of these have to be there:

| Name | When the page asks |
| --- | --- |
| `go(view)`, `went(old)` | another view is wanted: gives the one it really is; afterwards |
| `shows(view)` | whether a view can be seen right now |
| `opens(page)`, `fills(box)`, `opened()` | a sheet comes: gives the element it stands in; its content is there; it is up. `page` is `{ id, make, ready, gone }` |
| `closed()`, `back()` | the sheet has gone; one step back, also by the Back button of Android |
| `sees(id)` | whether somebody is looking at this sheet |
| `settings()`, `power()` | shows the settings, and what can be done with the PC |
| `favs()`, `timer()`, `waits()`, `devs(message)` | the favourites have changed; the countdown; the files that wait; the list of devices has come: `true` if that was only for a number |
| `placed()` | the picture on the live screen lies somewhere else |
| `tapped(box, x, y, fingers)` | a click on the touchpad, to show it |
| `step(words)` | how the first step to the home screen is written |

- Every function of the page can be reached, with nothing but a finger, and the keys that are always there stay where they are on every screen: `tests/test_plain.py reach`, `tests/test_layout.py`.

`tests/test_skins.py` checks what holds for every theme, and that every key has the same place in all of those without a layout.
