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

Rules that keep every theme usable:

- The name of the folder is a class of `<html>`. Every rule starts with `html.<name>` or with something that only this theme puts on the page, so a theme that is not worn changes nothing
  (`tests/test_code.py`).
- A theme never adds, moves or resizes a button. The thumb finds every key without looking, in every theme.
- The code runs in a scope of its own and returns what it wants to hear about: `on`, `off`, `size`, `marks` in both pages; `sheet`, `film`, `vol`, `time`, `fingers`, `tapped`, `held` on the phone; `state` in the window. All of them are optional.
- `off` takes everything away again. With "Reduce Motion", and while nobody looks, nothing moves.
- Text keeps a contrast of at least 4.5 (`tests/test_contrast.py`).

`tests/test_skins.py` checks all of this for every theme.
