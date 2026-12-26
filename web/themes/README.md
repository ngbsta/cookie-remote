# Themes

Every folder in this directory is a theme. To add a theme, add a folder: no other changes are required, and the theme appears in the list on the phones and in the window.
Anything a folder does not contain is taken from the page without a theme, which corresponds to the first theme, Milk. A folder that contains only a `theme.json` has the same appearance as Milk under a different name.

| File | Description |
| --- | --- |
| `theme.json` | see below; the only required file |
| `look.webp` | the preview image in the list, 208×136 |
| `both.css`, `phone.css`, `window.css` | styles for both pages, for the phone and for the window on the PC |
| `phone.js`, `window.js` | the scene, see below |
| `pics/*.webp` | images: `url(pics/name.webp)` in styles, `picture('name')` in code |
| `fonts/*.woff2`, `fonts/*.txt` | fonts and their licences |

`theme.json`:

- `name`: the name in the eight languages. The English name is used for any missing language.
- `place`: the position in the list.
- `bar`: the colour around the page in a browser.
- `frame`: the title bar of the window on the PC, its border and its text.
- `letters`: name of a font → file under `fonts`.
- `words`: texts used only by this theme, `{"name": {"en": "%1 baked", …}}`. In code: `say('name', …)`.
- `phone`, `window`: the files for a page and their order, if they differ from the standard files.
- `layout`: `true` if the theme supplies its own layout for the phone, see below.

The following rules ensure the usability of every theme:

- The name of the folder is a class of `<html>`. Every rule starts with `html.<name>` or with an element that only this theme adds to the page, so an inactive theme has no effect
  (`tests/test_code.py`).
- A theme never adds, moves or resizes a button, unless it supplies a complete layout. In all other themes, every key remains in the same position and can be used without looking at the screen.
- The code runs in its own scope and returns handlers for the events it requires: `on`, `off`, `size`, `marks` in both pages; `sheet`, `film`, `vol`, `time`, `fingers`, `tapped`, `held` on the phone; `state` in the window. All of them are optional.
- `off` removes everything that was added. With "Reduce Motion", and while the page is not visible, there are no animations.
- Text maintains a contrast ratio of at least 4.5 (`tests/test_contrast.py`).

## Layouts

Most themes only change the appearance of the existing page. A theme with `"layout": true` in its `theme.json` rearranges the phone page instead; Plain is currently the only such theme. The functionality is not
part of the theme: it moves the existing elements of the page to other positions, and every button retains its existing code, so no functionality is duplicated. Only elements that the page does not contain
are created, which in Plain are a menu, the line with the current media and the list "More".

- `on` moves the elements, `off` returns every element to its original position. Both may be called at any time, during a touch, with the keyboard open or during playback: no key
  may remain pressed, and the connection must not be affected (`tests/test_plain.py turns`).
- In `phone.css` and the other styles of such a theme `html.<name>` takes precedence over every rule of the page (`src/themes.rs`), so the rules of the theme always apply.
- `phone.js` returns a `layout` as well, an object that the page calls where the layout behaves differently. The page refers to it as `LAY`, and all of the following functions are required:

| Name | Purpose |
| --- | --- |
| `go(view)`, `went(old)` | a different view is requested: returns the actual view; called after the change |
| `shows(view)` | whether a view is currently visible |
| `opens(page)`, `fills(box)`, `opened()` | a sheet opens: returns its container element; its content is available; it is displayed. `page` is `{ id, make, ready, gone }` |
| `closed()`, `back()` | the sheet has closed; one step back, also with the Back button on Android |
| `sees(id)` | whether this sheet is currently displayed |
| `settings()`, `power()` | displays the settings and the power options of the PC |
| `favs()`, `timer()`, `waits()`, `devs(message)` | the favourites have changed; the countdown; the waiting files; the list of devices has been received: `true` if only the number was required |
| `placed()` | the position of the picture on the live screen has changed |
| `tapped(box, x, y, fingers)` | a click on the touchpad, to be displayed |
| `step(words)` | the text of the first step for adding the page to the home screen |

- Every function of the page must be accessible by touch alone, and the permanent keys must remain in the same position on every screen: `tests/test_plain.py reach`, `tests/test_layout.py`.

`tests/test_skins.py` verifies the rules that apply to every theme, and that every key has the same position in all themes without a layout.
