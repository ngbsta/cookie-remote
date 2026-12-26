# Working notes for 3.2

For whoever goes on with this. Read README, docs/ and web/themes/README.md first, then this. What is wanted stands in the owner's messages: the first prompt, the approved draft of the theme, and what he wrote later. Where they differ, the latest one counts.
This file belongs on the work branches only. Take it out on `v3.2`, it is not part of a release.

## Where things are
- `work-c`: the two small jobs and C (one code, one icon), on top of 3.1.0, without anything about files. Finished. Nothing goes on here.
- `work-3.2`: all of that and A (files from the PC to the phone), then B. **Go on here.**
- `check-phones`: starts the simulators (`git push -f origin work-c:check-phones`). The same goes for `check-window`, `check-setup`, `check-moving`, `check-pages`, `check-all`, see `.github/workflows/check.yml`.
- `lab-hello`: experiments (`lab.yml`; words in the commit message choose the jobs: `probe` iPhones, `droid` Android, `shell` Windows; leave its job `cloud` alone). Never merged.
- `v3.2`: what is published, as the pre-release 3.2.0. It is `work-3.2` without this file, one commit on top for each time; every push builds the files of the same 3.2.0 again.
- `main`, `v3.1` and everything that was published before are untouched.

## Order
1. The two small jobs: done.
2. C, and version 3.2.0 on the branch `v3.2`: done, the owner has its setup.
3. A: done. 4. B: done, the owner has the picture with the draft and the app side by side.
5. Security of A: done. README, pictures (`tests/readme.py`) and release notes: done. The owner has had the files since 26 December, 09:59, and tried them on his iPhone (see "What the owner found").
6. **Here now:** all tests once with the final code (`check-all` 51939104450; what failed there were tests, repaired and run again), then `v3.2` = this branch without this file, both files and the report to the owner. Then stop until the owner says "Onaylıyorum"; only then `main`.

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

A separate agent has looked at its security. What it found is fixed in 89eddc3.

What was tried, and with which code (all with those fixes, 70aba93 to 194d25e and the commit after it):
- `test_remote.py`: every part, 425 good ones at GitHub (run 51868701653), IPv6 too. With the little page as it is online today (`COOKIMOTE_DOOR` = the folder `door` of 3.1.0): everything but its old words, and that a new link in a tab that is already open does nothing before the new page is online. New part `older` (`COOKIMOTE_OLDER` = a folder with the programs of 3.0.0 and 3.1.0): paired there, in here without a code, back there, and here again: 36.
- `test_window.py` (all languages, four sizes), contrast, language, layout of every theme but the ones in "Open", webkit, moving, trouble: run 51868701653.
- Simulators: `testPhone` and `testRemote` each begin with a phone that knows nothing. iPad (run 51868247175 on lab-hello): the link for an icon lets nobody in when it is opened in Safari; the question in a network that is not trusted; in without a question at home; the icon gets in without a question, as the same phone, on the whole screen; closed and opened again too.
- `check-window`: built and started; `pc.py` good, `remote.py` had one bad one. GitHub's network card is one of Hyper-V, and those do not count as home (`adapters()` in src/win/sys.rs), so the window asks there. The test expects that now.
- The free service: counted again, docs/remote.md has the new numbers.

Speed at home against the plain way of 3.1, in simulated networks and without the delay of the real service: connecting about 280 ms against 165 ms, touchpad 4.2 ms both, also during a film, a film 44 pictures a second against 43.

For the report:
- An icon made from the plain address before 3.2 cannot be led anywhere else. It goes on working at home, and its settings lead to a new one.
- The question whether a new network can be trusted stays.
- Who had switched remote access off at the PC in 3.1, or never on, has it now. If it was switched off from a phone, because another one was lost, everything that had come from afar has to pair again.
- The link in Safari's address: who pretends to be an icon can use it for a day (docs/remote.md, "What remains").
- The window notes when a phone goes over from the plain address.
- A simulator cannot change its network. From home to mobile data and back is tried in simulated networks with Chromium (`test_remote.py` breaks, house).
- What changes in `door/` goes live only with `main`. wrangler was raised, so `signal/` is put online anew then, with the same code.

## 3. A: files from the PC to the phone: done
Found out (iOS 18.6 and 26.5 in the simulator, Android's emulator, Windows at GitHub):
- iPhone over https, icon and Safari: `navigator.share` offers Save Image, Save 3 Images, Save Video, Save to Files, also 1.5 s after the tap, and the page is still there afterwards. With C that is the main way at home too, http only the fallback.
- iPhone over http: a tab in Safari asks "Do you want to download" and stays. From an icon every link opens a view of Safari inside the app that can be closed (Done, a cross on 26). An attachment opened directly in a new window stays blank for ever. A small page of our own in between that does `location.replace(file)` shows zip, docx, pdf, jpg with the Share button. A film shown that way had no Share button on iOS 18 (as an attachment: untried). `navigator.standalone` is true in both; they differ in height.
- 100 MB fetched in pieces of 1 MB and kept as Blobs: 282 MB in the page's process, sharing worked. Larger ones were not measured.
- Android over http: Chrome 133 and Brave say "can't be downloaded securely", Keep, for pdf and zip, also for blobs, not for jpg; Chrome 109 never does. Over https there is no warning; from the second file on Chrome asks once whether it may load several. A link to http on a page with https does nothing, a page with http in a new tab works.
- "Open with": only as `Applications\Cookimote.exe` it appears without a new question from Windows, and then only behind "Choose another app". Named for single endings, Windows asks anew for each. So it is left out. Shift and right-click shows the old menu at once.

Since then: the row in the right-click menu came 30 s late because the COM objects of the `windows` crate are "agile" by default, so Windows called `Drop` on another thread (seen in a trace). `Agile = false` in `src/win/shell.rs`; 0.2 s for one file, 1.7 s for 300. On the real Windows 11 25H2 of GitHub (26200.10251) the short menu with "Show more options" is still there, the new one with "Customize menu" is not. Shift and a right-click shows the row at once, on Windows 11 and on Server 2025.

Done, on the PC: `src/send.rs`, `src/local/give.rs` (with a short queue on the line, see QUEUE), `src/zip.rs`, the window (button, row "Files", drawer, choice of the device, drop), `src/win/shell.rs` (HKCU `*\shell\Cookimote`, DropTarget, LocalServer32 `--send`), the box in the setup. On the phone: `web/files.js`, `host.keep` in `web/host.js`, the small page `web/get.html`, looks of their own in all three themes. Messages: docs/protocol.md, "Files from the PC".

How a file gets into the phone (`waysIn` in files.js): its own menu ("hand", iPhone with https), among the downloads ("put", Android), a photo that is shown ("show", iPhone without https), fetched by the browser from the PC's address at home ("open", with the small page in between), or too much for a page that is not at home ("far"). More than a page may hold at once comes in parts.

How much a page may hold, `host.keep.most`: 200 MB on Apple's, 500 MB elsewhere. What 190 MB take in the simulator is in the log of testFiles ("memory at most").

Delay of the touchpad, there and back, median and 95 of 100, `tests/measure.py files`: at home alone 0.7 / 1.5 ms, beside a file as fast as this machine can (2 GB a second) 0.8 / 3.6 ms; by the page on the internet 1.0 / 1.4 and 1.4 / 2.8 ms. On a line of 60 million bits a second a file filled the router's queue: 180 to 300 ms. With `Pace` in give.rs it is 27 ms, and the line is as full as before.

Tests: `tests/test_files.py` (also a file of 5 GB), part `files` of `tests/test_remote.py`, `tests/windows/menu.py` (in check-window), `wizard.ps1`, `moving.ps1`, `updating.py` for the row, `testFiles`, `testHome` and `testLater` in the simulators.

Safari on a page without https (tried with every kind of file, iOS 18 and 26, iPhone and iPad): a PDF is shown in the place of the page, also as an attachment and with `download`; everything else is asked about, with "View" beside "Download", and "View" takes the place of the page too. As `application/octet-stream` it is only asked about, whatever it is. So the page adds `?keep=1`.

On an iPad the share menu is a bubble. When it closes before the photo is kept, the page hears "called off", so the notice stays although the photo is there. The page cannot know better.

Android: Chrome opens a PDF by itself after loading it, Back leads back. Several files: the page waits while the browser asks something (`put` in host.js), Brave gets one with each tap, because it asks for every file and does not take the focus away.

The separate look at security (26 December, at dbc42db): the six rules of the owner hold. Found and repaired:
- A device that was taken off the list could keep its connection for a while by not reading and going on talking, and with it the clipboard and files over plain HTTP. Now a session that has been put out answers nothing any more (`by_token`), its connection ends after two seconds at the latest, and a file that is still coming in from it is dropped. Test: the end of `test_security.py`.
- The token of a connection (`s=`) was good from any address in the network. Now only from that of its phone.
- The address of a file ended five minutes after the file had arrived. That is still so when a browser has fetched it by itself, because Safari asks twice; when the page says that it has it, the address ends at once.
Left as it is: a paired device can hold 30 of the 90 seats of the web server with slow downloads; a program of the same Windows user with fewer rights can hand in a path, and the file then goes to the owner's own phone.

An old icon by the plain address at home: iOS 26 opens every other port of its own host in the place of the page, without anything around it, but not its own port and no other name. So a window of its own gets another name of the PC (`around` in way.js), and without one its own; the small page has a way back if there is nothing around it (`bare` in get.html). No simulator shows the menu of a long press on a picture, on the plainest page either, so "Save to Files" stands below a shown photo.

Android without https: Chrome asks about every document and loses one if the next begins meanwhile, so there it is one with each tap (`single`). Its questions also end the whole screen, which then comes back with the next touch (`full`).

What the owner found (26 December, his iPhone with iOS 27.2.1):
- "No connection from outside": his mobile data had been used up. From another network (eduroam of a university) the icon connects, he has tried it. The connection is as it was, he does not want it touched.
- "A film cannot be saved, it stays at 100 %, and the next file does not come either": the film was VP9 in an mp4, which Photos refuses without a word, and then `navigator.share` never answers. WebKit opens no second menu for a window whose first one has not answered. Now the files count as being here once the menu had its time to open ("Done", "Save"), each menu gets a window that is free (`menu` in host.js), and such a film is named (`odd` in host.js, `filmOdd`).
- Photos, films in H.264 and documents are saved from the icon on iOS 27.2 in the simulator, with the version he had, too (run 51935077692).
- The film in VP9 (`tests/phones/vp9.mp4`): "Save Video" is there, nothing is kept and nothing is said, on iOS 18, 26, 27 and on the iPad alike. With the change: runs 51947940324 (iOS 18, 26, iPad) and 51939104450 (iOS 27).
- On iOS 27 an icon by the plain address opens its own origin in the place of the page (iOS 26 does not); the way back in get.html is there for that.
- GitHub has iOS 27: `runs-on: xcode-27`, runtimes 27.0 to 27.2.

## 4. B: the theme "Plain" ("Sade"): done
- The draft is one page: `?ekran=NAME&en=375&boy=812` shows a single screen, `?ekran=pencere` the window at 720x585. The names are in its lists SCREENS and WIDE.
- How it is made is in `web/themes/README.md` ("Layouts") and `docs/layers.md`: a theme with `"layout": true` has a `phone.js` that gives back a `layout` (object of functions, called `LAY` by the page). It moves the page's own elements and puts them back when it goes. Its rules get more weight than all rules of the page (`src/themes.rs`, `ABOVE`).
- New pieces: the menu, the line with the film, the list "More" (`#p-list`), the key with the cookie, the cookie on the live screen. The panel is the page's `#sheet`, behind the four keys of `#deck`.
- Tests: `test_plain.py` (reach: every function with a finger; behaves: section 9.3 one by one; turns: in and out while something is held, typed, played, shown), `test_layout.py plain` (all sizes and languages, and the four keys never move), `COOKIMOTE_SKIN=plain test_window.py`, `test_contrast.py plain`, `tests/phones/old.py` (oldest browsers).
- Milk, Oven and Pixel against 3.1.0, 24 screens in 5 sizes, point by point: only what C changed differs (the row "Paired devices", the words when the PC cannot be reached), and the flames of Oven, which flicker.
- What it costs (`tests/measure.py themes`; milk, oven, pixel, plain): page 226/292/280/242 KB, connected after 231/257/257/166 ms, memory 93/105/103/87 MB, processor at rest 10/12/8/2.4 %, with a film 96/38/11/11 %, memory with the live screen 125/160/133/118 MB.
- A wide font of the phone: GitHub's machines have one, `FONTCONFIG_FILE` with DejaVu Sans in the place of system-ui shows the same here.

## 5. The screen while there is no connection (asked for on 26 December, 14:26, belongs to 3.2, before the approval)
What is wanted: the owner's third text ("TELEFONUN BAĞLANTI EKRANI", nine sections) and his draft `telefon-ekrani.html`. Order if time runs out: the fault with the records, the screen and the list, the code, asking for access, disconnecting.
What was published of 3.2.0 before it: `v3.2` = 9573f9e, the owner has both files.

Decided:
- One screen, one piece of code: `web/off.js` and `web/off.css`. The page from the PC and the little page (`door/build.py` packs them in) both draw with it, each in its own colours. Records, pairing and asking stay in `door/`; the page from the PC reaches them through its way (`way.pcs`, `way.look`, `way.to`, `way.meet`, `way.beg`). A door that does not have these yet, as the one online until the approval, leaves the list and those buttons out.
- A record with a slot is never given up by the phone. An invitation for the same PC is put aside and only used if the PC says that the pairing was removed.
- Several PCs: the one that was used last is opened at once, the others stand in the list and in the menu under "Connected".
- "Online" in the list: one call to the service for each PC when the screen opens. It answers "away" at once if the PC is not there, so nobody has to be woken and `signal/` stays as it is.
- The six digits from anywhere: the first two say where to meet (one of 100 rooms at the introduction service: hub = hash of "cookimote code NN", which anybody can take, so it proves nothing). The four others, with the first two, are the secret of a CPace exchange (P-256, x only): whoever listens, runs the service or sits in the room as a false PC or phone gets one guess in 10,000 for each try, and none afterwards. What comes out is sealed: an ordinary invitation, as in the QR code. From there on everything is as with the QR code: in this house no question, elsewhere the four digits.
- One guess for each code: if it is wrong the window shows a new one, which is what the phone tells people anyway. After three within an hour nobody may try for 30 seconds, then a minute and so on up to an hour. Who only begins and does not go on has learned nothing, so that is no guess, and up to 16 may be about it at once.
- Two PCs in the same room: the later one takes it, the other shows a new code from another room.
- Asking for access: a letter through the old slot with `beg`. The PC keeps the name and the kind of a removed device for as long as its key (90 days). A no ends it for good (`shut` in `Gone`).
- An empty room says "wrong or expired" the first time and "computer not found" the second time in a row.
- An invitation out of a link that nobody answers is called expired after about six seconds, as it only lives for minutes anyway. That of an icon lives for a day, so there the PC is offline.

The look of a separate agent at the digits and at "ask for access" (a stranger in the same Wi-Fi, one on the internet, a phone that was taken off): nobody gets in, no list of codes can be tried, a no is final. What it found is repaired: somebody who only began with a
code used it up and made everybody wait (now it is no guess), and one phone could fill the window's three questions from three places (now one question for each phone). What stays: whoever sits in the hundred rooms can be in the way there; the QR code does not need them.

Before the approval the little page online is still the one of 3.1. With it a PC of this version already has the menu under "Connected", disconnecting and the new words; the list, the digits outside the address at home and asking for access come with the new page. The
owner can try them at an address of his own: a public repository of his with the files of `python3 door/build.py FOLDER` in it and Pages switched on. Its address begins with https://ngbsta.github.io, which the introduction service already lets in. This session cannot make
one, it only reaches this repository.

He said on 26 December, 16:40: no more trying with 3.0 and 3.1 or the way back, he is the only one who uses it; only once from the pre-release that is online to the new one. (`updating` and `moving` in check.yml are left out therefore, the others are run one by one.)

State (26 December, 18:25): 3.2.0 is out. The owner said so at 18:13 ("pushla bunları github a, 3.2 yi realse et") and wanted the runs that were still going left out. `main` = `v3.2` = tag `v3.2.0` = 792080c, the files are those of the pre-release and were not built again.
The introduction service went online again with it and a real Windows still connects through it. cookimote.github.io takes the new `door/` in its next nightly run, or when he presses "Run workflow" on `page.yml` there.

Left for 3.3:
- This branch has three small commits that `main` does not have: a number in `docs/remote.md`, two tests that were in too much of a hurry.
- Oven, on the smallest phone or sideways, from afar, with a delay of three digits and a long word for "Connected": the number reaches 6 to 9 points into the edge of the power button. Nothing is covered. The small arrow took that room (`tests/test_layout.py oven`, "does not fit its button").
- The runs that were left out: five iPhone jobs that never got a machine (the parts for the new screen passed on iOS 26 and 27 the same day), Brave on Android 16, whose emulator broke off.
- Not possible yet: taking a PC off the phone's own list.
- The other texts of 3.2 in the formal tone: the owner wants that in 3.3.

## How to run things
- `cargo build --release --locked`, then `COOKIMOTE_EXE=<the exe> python3 tests/test_X.py`. Pages are read from `web/` as they are, the program is not: build after every change in `src/`. The Linux jobs in check.yml show what has to be installed.
- `test_remote.py [part …]` needs root (networks of its own), iptables, Chromium from Playwright and miniflare (`npm ci` in `signal/`, or `MINIFLARE`). Never two at once: they take each other's networks away.
- `test_window.py tr FOLDER` keeps pictures of every state of the window.
- For Windows without its toolchain: `RUSTC_BOOTSTRAP=1 cargo check --release --locked -Zbuild-std=std,panic_unwind --target x86_64-pc-windows-gnu`.
- Logs: `gh api repos/ngbsta/cookimote/actions/runs/RUN/jobs`, then `…/actions/jobs/JOB/logs`.
