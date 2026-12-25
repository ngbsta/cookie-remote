# Working notes for 3.2 (deleted before the pre-release)

Branch `work-3.2`, made from `v3.1`. Whoever goes on here: read README, docs/ and web/themes/README.md first, then this.
The task has two parts: (A) files from the PC to the phone, (B) a fourth theme "Plain" with a layout of its own.

## Rules that are easily broken
- `main` and `v3.1` stay untouched until 3.2 is approved. No branch whose name begins with "v" before everything is done: release.yml publishes from it.
- Everything in the repository is in English, but for the translations. No names, no addresses of people. Commits as `ngbsta <ngbsta@users.noreply.github.com>`.
- The little page (cookimote.github.io) is built from `door/` on `main` every night, for all versions. `signal/` goes online as soon as `main` has it.
- Milk, Oven and Pixel: screens that have nothing to do with files stay as they are, to the pixel.

## Done
- [x] Settings that were taken along (`way.carried`) count once: in the page (web/link.js), and in the little page (door/door.js) for 3.0 and 3.1. Test: `test_remote.py pages`.
- [x] miniz_oxide 0.9.1, getrandom 0.4.4, wrangler 4.177.0. The windows family stays at 0.62: webview2-com still asks for it.

## Next
- [ ] Experiments: how an iPhone saves a file (http and https, icon and Safari); the right-click menu (DropTarget, "Open with", packages).
- [ ] A
- [ ] B
- [ ] A separate look at the security of A, then all tests once, README, pictures, v3.2, pre-release, report.

## How to run things here
`. /home/claude/env.sh` sets the paths (`CARGO_TARGET_DIR=/tmp/cookimote-target`, `COOKIMOTE_EXE`). `python3 tests/test_X.py`; pages are read live from `web/`.
