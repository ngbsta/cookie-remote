# Working notes for 3.2

For whoever goes on with this. Read README, docs/ and web/themes/README.md first, then this. What is wanted stands in the owner's messages: the first prompt, the approved draft of the theme, and what he wrote later. Where they differ, the latest one counts.
This file belongs on the work branches only. Take it out on `v3.2`, it is not part of a release.

## Where things are
- `work-c`: the two small jobs and C (one code, one icon), on top of 3.1.0, without anything about files. **Go on here.**
- `work-3.2`: the small jobs and A (files from the PC to the phone), half done, at ef0025a. Once C is out as a pre-release, merge `work-c` into it and go on there with A, then B.
- `check-phones`: starts the simulators (`git push -f origin work-c:check-phones`). The same goes for `check-window`, `check-setup`, `check-moving`, `check-pages`, `check-all`, see `.github/workflows/check.yml`.
- `lab-hello`: experiments (`lab.yml`; words in the commit message choose the jobs: `probe` iPhones, `droid` Android, `shell` Windows; leave its job `cloud` alone). Never merged.
- `main`, `v3.1` and everything that was published are untouched. There is no 3.2.0 yet, not even a pre-release.

## Order
1. The two small jobs: done.
2. C: the rest of its tests (below), then version 3.2.0 on a branch `v3.2`: a pre-release with C alone. Setup goes to the owner, and work goes on without waiting for an answer.
3. A.
4. B.
5. The files of the same 3.2.0 are made again (every push to `v3.2` does that), a separate look at the security of A, all tests once with the final code, README and pictures, the report. Then stop until the owner says "Onaylıyorum"; only then `main`.

## Rules that are easily broken
- `main` and `v3.1` stay untouched until 3.2 is approved. No branch whose name begins with "v" before something is meant to be published: release.yml publishes from it.
- Everything in the repository is in English except the translations. No names or addresses of people. Commits as `ngbsta <ngbsta@users.noreply.github.com>`, without lines about who helped.
- The little page (cookimote.github.io) is built from `door/` on `main` every night, for all versions. `signal/` goes online as soon as `main` has it. So everything has to work with both as they are online today, and only that can be tried before the approval.
- Milk, Oven and Pixel: screens that have nothing to do with files or with C stay as they are, to the pixel.

## 1. Small jobs: done
Settings that were taken along (`way.carried`) count once: in the page (web/link.js), and in the little page (door/door.js) for 3.0 and 3.1. Test: `test_remote.py pages`. miniz_oxide 0.9.1, getrandom 0.4.4, wrangler 4.177.0. The windows family stays at 0.62: webview2-com still asks for it.

## 2. C: one code, one icon
How it works and why: docs/remote.md. There is no "remote access" any more: every paired phone may come from anywhere, whoever should not is taken off the list. At home nobody is asked, otherwise the window asks with four digits.

Where it is:
- `src/remote/mod.rs`: `link` (the code in the window), `join`, `admit`, `proven`/`unsure`/`allow` (the question), `moving`/`tried` (the invitation for an icon), `shut` (a phone was taken off the list). `Settings::repaired` takes over what 3.1 kept.
- `src/remote/peer.rs`: `Gate` keeps the phone's first words until it is decided whether it may come in; `question`/`proof` ask at the address in the house. `src/nets.rs`: `house`.
- `src/session.rs`: `untried`: what came with the invitation for an icon has to say `agent` with `home` true before anything else counts.
- `web/phone.js`: `carry` (Safari's address always has `#m=`), `on.wide`/`on.invite` (a page at the plain address goes to the page that works everywhere, once, without a word), `on.devs`, `iconSheet`.
- `door/door.js`: what an icon says that has no way to a PC, and that the link for an icon is of no use in a browser. The second works with the page of today as well, because the PC checks it too. The first comes only with the new page.

A separate agent has looked at its security. What it found is fixed in the commit that brought this text; those fixes have hardly been tried yet.

What was tried, and with which code:
- before those fixes (17069e6): `test_remote.py` way, house, taken, fails, breaks passed; `test_language.py` 137, `test_code.py` 13.
- as it is now: `cargo test` 56 and `test_protocol.py` 85 passed; `test_remote.py house` was stopped after 24 good ones.
- not yet: `test_remote.py` pages (its browser was not allowed to ask for a page on this machine; `tests/far.py` has two switches for that now), more (stopped at a helper that has been repaired), six, strangers, everything, screen; `test_window.py`, `test_layout.py`, `test_contrast.py` and the other tests of the pages.
- The code as it is now type-checks for Windows (`cargo check`), but was not built or started there.

Open:
- [ ] The tests above.
- [ ] Simulators. Run 51859214022 on `check-phones` (17069e6, before those fixes): Safari on the iPhone gets in at home without a question, but **no icon has been opened yet**: `testRemote` in `tests/phones/ios/Phones.swift`, which is new, failed at five points. Most likely that is the order of the tests, not proven: `testPhone` runs before it in the same Safari, that page goes over to the new one as soon as the service is there, and so this Safari is paired already. Then the link for an icon leads in, nobody is asked, and no instructions come. To do first: begin `testRemote` with a Safari that knows nothing, then look again at "there is an icon". The test makes the icon with the instructions open, without them, and after Safari got a new invitation, and it opens the link in Safari. It also has to show why the icon of 3.1 did not connect: the address was bare as soon as the instructions were closed.
  The iPad was still going. Android: four of five passed; Android 16 with Brave connected anew once ("the connection was never lost [2, 3]"), not looked into.
- [ ] `check-window`: `tests/windows/remote.py` was written anew for one code and never ran. It uses the real parts on the internet.
- [ ] How many PCs the free service carries, counted again (`tests/measure_service.py`): connections at home go through it now too, and an open window gets a new code every three minutes. The paragraph in docs/remote.md still has the old numbers. Limits a day: 100,000 requests (an incoming message counts a twentieth) and 13,000 GB-s; an idle Durable Object that may hibernate costs no time.
- [ ] Release notes (`.github/release-notes.md`), pictures (`tests/readme.py`), version 3.2.0 in Cargo.toml and Cargo.lock.

Speed at home against the plain way of 3.1, in simulated networks and without the delay of the real service: connecting about 280 ms against 165 ms, touchpad 4.2 ms both, also during a film, a film 44 pictures a second against 43.

For the report:
- An icon made from the plain address before 3.2 cannot be led anywhere else. It goes on working at home, and its settings lead to a new one.
- The question whether a new network can be trusted stays.
- Who had switched remote access off at the PC in 3.1, or never on, has it now. If it was switched off from a phone, because another one was lost, everything that had come from afar has to pair again.
- The link in Safari's address: who pretends to be an icon can use it for a day (docs/remote.md, "What remains").
- The window notes when a phone goes over from the plain address.
- A simulator cannot change its network. From home to mobile data and back is tried in simulated networks with Chromium (`test_remote.py` breaks, house).
- What changes in `door/` goes live only with `main`. wrangler was raised, so `signal/` is put online anew then, with the same code.

## 3. A: files from the PC to the phone (branch `work-3.2`)
Found out (iOS 18.6 and 26.5 in the simulator, Android's emulator, Windows at GitHub):
- iPhone over https, icon and Safari: `navigator.share` offers Save Image, Save 3 Images, Save Video, Save to Files, also 1.5 s after the tap, and the page is still there afterwards. With C that is the main way at home too, http only the fallback.
- iPhone over http: a tab in Safari asks "Do you want to download" and stays. From an icon every link opens a view of Safari inside the app that can be closed (Done, a cross on 26). An attachment opened directly in a new window stays blank for ever. A small page of our own in between that does `location.replace(file)` shows zip, docx, pdf, jpg with the Share button. A film shown that way had no Share button on iOS 18 (as an attachment: untried). `navigator.standalone` is true in both; they differ in height.
- 100 MB fetched in pieces of 1 MB and kept as Blobs: 282 MB in the page's process, sharing worked. Larger ones were not measured.
- Android over http: Chrome 133 and Brave say "can't be downloaded securely", Keep, for pdf and zip, also for blobs, not for jpg; Chrome 109 never does. Over https there is no warning; from the second file on Chrome asks once whether it may load several. A link to http on a page with https does nothing, a page with http in a new tab works.
- "Open with": only as `Applications\Cookimote.exe` it appears without a new question from Windows, and then only behind "Choose another app". Named for single endings, Windows asks anew for each. So it is left out. Shift and right-click shows the old menu at once.

Done: `src/send.rs`, `src/local/give.rs`, `src/zip.rs`, the window (button, row "Files", drawer, choice of the device, drop), `src/win/shell.rs` (HKCU `*\shell\Cookimote`, DropTarget, LocalServer32 `--send`). On the phone `web/files.js`, `host.keep` in `web/host.js`, texts in all languages; it works in Milk. Tests: `tests/test_files.py` 77, `tests/windows/menu.py`.
Messages so far: from the PC `{"t":"files","l":[{"id","s","size","f":[[name,size,kind]],"k","n","asked"}]}` (also in the first message) and `{"t":"sent","id","p"}`; from the phone `{"t":"file","id","do":"got"|"back"|"no"}`; pieces by `GET /get?id=&i=&from=&n=` (1 MB at most, `look=1` in advance), `GET /thumb?id=&i=`; `/clip` answers `f` and the id.

Open:
- [ ] **On Windows the files arrive only about 30 s after the right click** (`menu.py` failed at that). The loop in `asked()` of `src/win/shell.rs` seems to wait for its timer after `Drop`. To try first: `PostQuitMessage(0)` at the end of `Drop`. The log of run 51853728194 on `lab-hello` has a trace that was not read to the end.
- [ ] The merge: `src/devices.rs`, `src/session.rs`, `src/remote/*`, `src/pcui.rs`, `web/pc.*`, `web/phone.*`, the texts and `tests/common.py`, `tests/far.py` changed on both sides. A has a field `at` in `Session` and a `crc` in `zip.rs`, C has one in `util.rs`.
- [ ] Oven and Pixel: a look of their own for the notice and the list. Ideas: a kitchen order ticket; a square box with a stepped border.
- [ ] `host.keep.open` and a page `/get/…?page=1`: the fallback for icons without https.
- [ ] Pictures first, files behind them in `remote/peer.rs`; how fast at home; how much a page may hold, said at the beginning and not in the middle.
- [ ] Setup's box "add to the right-click menu" (ticked, also on an update; stays off for who switched it off since 3.2), nothing left after uninstalling, a portable one that was moved; portable starts with it off.
- [ ] docs/protocol.md, `tests/client.py`, `menu.py` into check.yml.
- [ ] Small faults in files.js: `address()` ignores the little page; what is only there for the browser stays listed; a file that turns bad while being taken should say why; `n.early` shows no progress; it buzzes more than once; `fromClip(id)` ignores its argument.

## 4. B: the theme "Plain" ("Sade"): not begun
- The draft is one page: `?ekran=NAME&en=375&boy=812` shows a single screen, `?ekran=pencere` the window at 720×585. The names are in its lists SCREENS and WIDE.
- With C the window has five rows (devices, language, theme, start with Windows, incoming files), with A the last one goes both ways. No gap where remote access was.
- `web/themes/README.md`, `docs/layers.md` and the head of `web/theme.js` say today that a theme may not add or move buttons. That has to be widened. `tests/test_code.py` knows only the prefixes `ov` and `px`, `tests/test_skins.py` counts with three themes.
- The window has to fit 720×585, 720×540, 720×470 and 660×440 in all languages.

## How to run things
- `cargo build --release --locked`, then `COOKIMOTE_EXE=<the exe> python3 tests/test_X.py`. Pages are read from `web/` as they are, the program is not: build after every change in `src/`. The Linux jobs in check.yml show what has to be installed.
- `test_remote.py [part …]` needs root (networks of its own), iptables, Chromium from Playwright and miniflare (`npm ci` in `signal/`, or `MINIFLARE`). Never two at once: they take each other's networks away.
- `test_window.py tr FOLDER` keeps pictures of every state of the window.
- For Windows without its toolchain: `RUSTC_BOOTSTRAP=1 cargo check --release --locked -Zbuild-std=std,panic_unwind --target x86_64-pc-windows-gnu`.
- Logs: `gh api repos/ngbsta/cookimote/actions/runs/RUN/jobs`, then `…/actions/jobs/JOB/logs`.
