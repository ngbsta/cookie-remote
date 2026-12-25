# Working notes for 3.2 (deleted before the pre-release)

Branch `work-3.2`, made from `v3.1`. Whoever goes on here: read README, docs/ and web/themes/README.md first, then this.
Four things make up 3.2.0, and it only goes out when all of them are done:

1. Two small jobs (done).
2. C: one QR code, one icon, at home and away (added later, comes first).
3. A: files from the PC to the phone, with a row in the right-click menu.
4. B: a fourth theme, "Plain", with a layout of its own, drawn after an approved draft.

Order from here: C, then A, then B. Then a separate look at the security of A and C, all tests once, README, pictures, branch `v3.2`, pre-release, report.

## Rules that are easily broken
- `main` and `v3.1` stay untouched until 3.2 is approved. No branch whose name begins with "v" before everything is done: release.yml publishes from it.
- Everything in the repository is in English, but for the translations. No names, no addresses of people. Commits as `ngbsta <ngbsta@users.noreply.github.com>`.
- The little page (cookimote.github.io) is built from `door/` on `main` every night, for all versions. `signal/` goes online as soon as `main` has it. So C has to work with both as they are online now.
- Milk, Oven and Pixel: screens that have nothing to do with files or with C stay as they are, to the pixel.

## 1. Small jobs: done
- [x] Settings that were taken along (`way.carried`) count once: in the page (web/link.js), and in the little page (door/door.js) for 3.0 and 3.1. Test: `test_remote.py pages`.
- [x] miniz_oxide 0.9.1, getrandom 0.4.4, wrangler 4.177.0. The windows family stays at 0.62: webview2-com still asks for it.

## 2. C: one QR code, one icon
- [ ] see docs/remote.md once it is there

## 3. A: where it stands
Done and tested here: `src/send.rs`, `src/local/give.rs`, `src/zip.rs` (`tests/test_files.py`), the window on the PC (row "Files", drawer, choice of the device, drop), `src/win/shell.rs` (type-checked, tried once on Windows).
Half done: the phone. `web/files.js` (notice at the top, waiting files among the shortcuts, fetching piece by piece), `host.keep` in `web/host.js`, texts in all languages. It works in Milk; Oven and Pixel still need their own look for it.
Open:
- [ ] `host.keep.open` and a small page under `/get/…?page=1`: what an icon without https on an iPhone does with a file. Found out so far (simulator, iOS 18.6 and 26.5):
  over https `navigator.share` works from the icon and in Safari, also 1.5 s after the tap, with several files at once. Without https a tab in Safari asks "Do you want to download". From an icon without https every link opens a
  view of Safari inside the app that can be closed (Done, or a cross on 26); an attachment in a new window stays blank there, a file that is shown (inline) is shown and can be saved with the Share button.
- [ ] Android: pieces are put together and saved as a blob; larger files by a link, where Chrome says "can't be downloaded securely", Keep.
- [ ] pictures first, files behind them in `remote/peer.rs`; pacing at home; how much a page may hold; Setup's box; docs/protocol.md; Windows test `tests/windows/menu.py` into check.yml.
- "Open with": only as `Applications\\Cookimote.exe` it appears without a new question from Windows, but only behind "Choose another app". Named for single endings (OpenWithProgids) Windows asks anew for each of them. So it is left out.

## 4. B: not begun

## How to run things here
`. /home/claude/env.sh` sets the paths (`CARGO_TARGET_DIR=/tmp/cookimote-target`, `COOKIMOTE_EXE`). `python3 tests/test_X.py`; pages are read live from `web/`.
Experiments run on the scratch branch `lab-hello` (workflow `lab.yml`, jobs chosen by words in the commit message).
