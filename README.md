# 🍪 Cookimote

Turns your phone or tablet into the touchpad, keyboard, player remote and live touch screen of your Windows 11 PC, at home and from anywhere. Files go both ways.

There is no app to install on the phone, everything runs in the browser. It speaks Čeština, Deutsch, English, Español, Français, Polski, Slovenčina and Türkçe.

<p align="center">
  <img src="docs/touchpad.png" width="24%" alt="Touchpad tab with click buttons, keys and volume">
  <img src="docs/player.png" width="24%" alt="Player tab with cover, time bar and playback buttons">
  <img src="docs/shortcuts.png" width="24%" alt="Shortcuts tab with favourites, sending files and window keys">
  <img src="docs/timer.png" width="24%" alt="Sleep, shut down and the shutdown timer">
</p>
<p align="center"><img src="docs/screen.png" width="80%" alt="The PC's screen live on the phone, held sideways"></p>
<p align="center"><img src="docs/tablet.png" width="80%" alt="On a tablet the player and the touchpad stand side by side"></p>
<p align="center"><img src="docs/themes.png" width="80%" alt="The player in the four themes: Milk, Oven, Pixel and Plain"></p>
<p align="center"><img src="docs/window.png" width="60%" alt="The window on the PC"></p>

## Setup

1. Choose one of the two:

   | | [**Setup**](https://github.com/ngbsta/cookimote/releases/latest/download/Cookimote-Setup.exe) | [**Portable**](https://github.com/ngbsta/cookimote/releases/latest/download/Cookimote.zip) |
   | --- | --- | --- |
   | What it is | A setup wizard that compiles the source code on your own PC | The finished exe |
   | How | Open `Cookimote-Setup.exe`, choose a language and click through | Extract the zip into a folder, open `Cookimote.exe` there |
   | Needs | About 250 MB of downloads, 3 GB of free space meanwhile, some minutes | Nothing else |
   | Afterwards | In the Start menu and in Windows' list of installed apps | Runs from where you put it |

   The setup downloads a C compiler and Rust into a temporary folder and deletes them when it is done. It does not need an administrator. You can cancel it at any moment: it deletes everything it brought, and a version that is already installed stays as it was. To update, open the newer setup or replace the exe; your phones stay paired. That is also true if you come from Cookie Remote, as Cookimote was called until 2.0.
2. If Windows asks about network access, allow it. Otherwise the phone cannot reach the PC.
3. Scan the QR code in the window with the camera of your phone or tablet. At home that is all. If the phone is not on the same network, the window shows four digits and asks. For every further device press **Add a device**; each has a key of its own and can be taken off the list one by one.
4. Put it on the home screen, so that it opens like an app and without an address bar. The page shows how to get there: on an iPhone or iPad **Share** → **Add to Home Screen**, on Android the menu of the browser. This one icon works at home and everywhere else. The instructions are also in the page's settings.

### What it runs on

| | From | Tried so far |
| --- | --- | --- |
| PC | Windows 11 | Windows Server 2025, which has the same inside as Windows 11 |
| iPhone, iPad | iOS and iPadOS 15.4, in Safari | Apple's simulator, with the real Safari |
| Android phones and tablets | Chrome 108, Samsung Internet 21 | Google's emulator (Android 13 to 16), with the Chrome that comes with it and with a newer engine. Samsung Internet not at all |

Version 3 has not been on many real devices yet, so please [tell me](https://github.com/ngbsta/cookimote/issues/new/choose) how it goes on yours. A browser that is too old says so. All sizes from a small phone to a 13-inch tablet, upright and
sideways, folded and unfolded, are checked by tests.

### If Windows says "Windows protected your PC"

Neither file is signed, because a signing certificate costs money every year. Windows shows this for every unsigned program it does not know. Click **More info**, then **Run anyway**. You only do this once.

If it is blocked without a message, right-click the zip, open **Properties**, tick **Unblock** and extract it again.

## Using it

**On every tab:** Esc is at the bottom left, volume in the middle, play at the bottom right. Tap the ends of the volume bar for steps, slide on it for an exact level, tap the number to mute.

**Touchpad:** Slide: pointer. Tap: left click. Tap with two fingers or press and hold: right click. Tap with three fingers: middle click. Slide two fingers: scroll. Press, hold and slide: drag and drop. Ctrl, Alt and Shift apply to the next key.

**Keyboard:** It is your phone's own one, with its autocorrect and suggestions. Turn autocorrect off with `Aa` when typing a password.

**Player:** Drag the cookie to seek. Move your finger away from the bar for finer steps. If several players are open, tap the name of the one to choose another. See [Players](#players).

**Screen:** Your finger touches the PC. Pinch to zoom, tap with two fingers to right-click. The light button in the middle (Touch / Pointer) switches to using the screen as a touchpad. The phone does not lock itself while this tab is open.

**Shortcuts:** Favourites (change them with Edit; an address, a program or something like `steam://…` works), files that have come from the PC, sending photos, files, text and links there, the clipboard, window and browser shortcuts. **Switch window** lists what is open on the PC: bring it to the front, minimise it, close it or move it to the other monitor.

**Clipboard:** **To the PC** and **To this phone** take text, links and pictures across. Only when you press one of them, never by itself. What a password manager has marked as secret is only sent if you say so.

**Sound:** Tap the name of the output on the Player tab to switch to another one, or to set the volume of single programs.

**Sleep, shut down, restart:** From the power button at the top. Hold until the cookie is gone. After that you have 8 seconds to cancel. To shut down later, turn the cookie round the ring, where one round is an hour, and hold the button above it; it can be cancelled until the time is up.

**Tablets:** Player and touchpad stand side by side, and the keys of both are always there.

**Theme and language:** In the window on the PC or in the phone's settings. The PC and every phone share both and change together. The themes are Milk, Oven, Pixel and Plain. They change at once, and nothing is interrupted.

**Plain** has a layout of its own, for those who want nothing but the touchpad in front of them. There are no tabs, only four keys at the bottom: the cookie, the keyboard, volume and play. The cookie opens the menu with everything else, and wherever you are, it closes it again. What is playing stands in a line above the keys; tap it for the player. It is also the lightest of the four.

**Networks:** The first time the PC is in a network it has not seen before, the window asks whether you trust it. Say yes at home: then the code alone lets a new phone in. Anywhere else the window asks about every new phone, and the local address of the PC stays closed. Phones that are paired already get in either way.

Closing the window leaves the program running in the tray. To quit, right-click the cookie in the tray and choose **Quit**.

## Files from the PC

There are four ways to send a file from the PC to a phone or tablet, and all do the same:

- **Right-click it** and choose **Send with Cookimote**. Windows 11 keeps the rows of most programs in its longer menu: hold **Shift** while you right-click, or choose **Show more options**. In the new menu that Windows has been getting since October 2026, the row can also be switched on for good, under Settings → Personalization → Context menu.
- **Drop it** on the window.
- Press **Send files** in the window.
- **Copy it** in the Explorer, then press **To this phone** under Clipboard on the phone.

<p align="center"><img src="docs/files.png" width="80%" alt="A photo knocks on the phone, and the window on the PC shows what is on its way"></p>

The setup adds the row to the right-click menu unless you untick it; the portable version does it once you switch it on in the window, under **Files**. No administrator is needed.

If one device is connected, it gets the files. If there are several, the window asks, with the one that used the PC last at the top. If there is none, choose one of the paired devices: the files wait and go when it connects, for a day at most and as long as Cookimote runs. Several files are one sending. Folders cannot be sent.

On the phone a notice comes up at the top with **Get** and **Later**. It comes when the page is open, or as soon as you open it. What you put off waits under Shortcuts. No page may save anything by itself, so the rest depends on the phone:

| | |
| --- | --- |
| iPhone, iPad | The phone's own menu opens. **Save Image** or **Save Video** puts it into Photos, **Save to Files** into a folder. Photos refuses films in VP9 or AV1, as YouTube often has them, without a word about it. So Cookimote says it, and such a film goes to Files. |
| Android | It lands among the downloads. From the second file on, Chrome may ask once whether it may load several. |
| More than 200 MB on an iPhone or iPad, more than 500 MB on Android | Only at home. The browser loads it by itself, whatever its size, and can go on where it stopped if the connection breaks. On an iPhone that takes a detour through Safari, and the page says how. |
| By the address in the home network (no internet, icons from before 3.2) | An iPhone shows a photo, to be held and saved to Photos or taken as a file, and loads everything else through Safari. Chrome says that a document cannot be loaded securely: tap **Keep**. There several documents come one by one, with a tap each. |

## At home and away

**A paired device can use the PC from anywhere: on your Wi-Fi, on mobile data, in another country.** There is nothing to switch on. If a phone is lost, or somebody should not have access any more, take it off the list under **Paired devices** in the window on the PC, or in the settings of any other paired phone. It is out at once and gets in from nowhere. On that phone somebody can press **Request access**; then the window asks you, and a no is for good.

The phone and the PC talk directly to each other, encrypted from end to end. At home that stays within your network. There is no server in between that could read along. Two small free services help them find each other, **at home as well**: a page on GitHub, and one on Cloudflare that passes on a few sealed letters. They see your internet addresses and when the two look for each other, but no names, no keys and nothing of what you do. [How it works, and what it protects against](docs/remote.md).

Good to know:

- **New connection** on the phone reads the QR code in the window by itself: press **Scan the QR code** there. That also pairs an icon that is on the home screen already, where it stands. If the page gets no camera, take a photo of the code instead.
- **Use a code** in the window shows six digits. Type them on the phone under **New connection**, with the same result. The phone has to be in the same network, anywhere else the window asks.
- Tap **Connected** at the top of the page to disconnect for now, or to go to another PC that this phone knows. It stays paired.
- Without internet at home the window shows another code, for the address in your own network. That one works at home only. The icon says when the internet is missing and leads there with one tap.
- A PC that sleeps cannot be reached. Cookimote does not change Windows' power settings.
- A few networks do not let two devices find each other directly. The phone says so then, and what you can try.
- An icon from before version 3.2 goes on working at home. For one that works everywhere, tap **Add to Home Screen** in its settings.
- On an iPhone, do not pass on the address of the page in Safari: it carries what an icon needs to get in, for one day. Opened in a browser it lets nobody in, but [somebody who knows how](docs/remote.md#what-remains) could use it.

## Players

| | |
| --- | --- |
| **Everything:** name, time, seeking, speed, subtitles, language, full screen | MPC-HC, MPC-BE, PotPlayer, mpv, Kodi |
| **Everything but the speed** | BS.Player, SMPlayer |
| **No time and no speed:** they tell nobody where they are, so there are steps of ten seconds instead of a bar | VLC, GOM Player (here the language cannot be changed either) |
| **What the page allows** | Chrome, Edge |
| **Play, pause, ten seconds back and on, volume** | Any other player Cookimote does not know but Windows' volume mixer does |
| **Built in, but not or only partly tried** | Firefox, Opera, Brave, Spotify, iTunes, Apple Music, AIMP, Winamp, foobar2000, MusicBee, KMPlayer, Plex, Jellyfin, Stremio, Windows' own Media Player |

A key goes only to the player that the phone shows, never to another program. How to add one is in [docs/players.md](docs/players.md).

## If something does not work

- **The phone can't reach the PC:** Is the PC on and awake, and does it have internet? At home without internet both have to be on the same Wi-Fi. Guest networks keep devices apart. If the window shows a firewall warning, press **Fix**. If the phone says "Approve this network on the PC", answer the question in the window.
- **The camera won't open the QR code:** Press **Use a code** in the window, open [cookimote.github.io](https://cookimote.github.io) or the address it shows in the phone's browser and type the 6 digits.
- **The icon says that the pairing was removed, or asks for a code:** Nothing has to be deleted. **Request access** asks the PC, and **New connection** takes the 6 digits.
- **An old shortcut stops working one day:** One from before version 3.2 leads to the address in your network. If your network does not allow `cookimote.local`, it uses the PC's IP address and breaks when that changes. Remove it and add a new one from the QR code.
- **A film is black on the phone:** Sites like Netflix protect their picture, so it can be black in the live view. It plays normally on the PC and the player buttons keep working.
- **While the PC is locked or shows a permission prompt**, Windows lets no program see the screen or type. It also blocks clicks from outside in windows opened as administrator, such as Task Manager. The phone says so and offers another window.
- **Something else:** Right-click the cookie in the tray and choose **Show the log file**. It says why something did not work, and nothing you type, copy, open or watch gets into it. Attach it when you [report the problem](https://github.com/ngbsta/cookimote/issues/new/choose).

New versions are announced on the [releases page](https://github.com/ngbsta/cookimote/releases); on GitHub, **Watch** → **Custom** → **Releases** sends you a mail. The program itself never looks for them.

## Security

- A device pairs only with the QR code or with a 6-digit code that lives for 3 minutes. Each gets a key of its own that never crosses the network in readable form; both sides prove that they know it.
- The connection is encrypted from end to end, at home as well. Only by the address in the home network (no internet, icons from before 3.2) it is plain HTTP: whoever is in the same Wi-Fi and records everything can read what you type there. The same goes for files that are too large for a page, see [above](#files-from-the-pc).
- The PC opens no port to the internet, and its web server accepts only devices in the same network. A stranger gets no answer that would tell him there is a PC.
- If a version turns out to have a serious hole, the service on Cloudflare can say so. Then nobody gets in from outside any more until you update; at home it keeps working.
- A file from the PC goes only to the device you choose, and only its name goes with it, not its folder. Its address cannot be guessed, works for this one device and ends when the file is there, when you call it off, or after a day. No phone can look into the folders of the PC.
- Wrong tries have to wait longer and longer. In the window you can take off one device or forget all.
- Keys are locked with Windows' own protection for your account. There are no statistics, no tracking and no ads.

If you have found a hole, please do not write it into a public issue: use **Report a vulnerability** under the repository's Security tab.

## Where things are kept

| What | Where |
| --- | --- |
| Settings, favourites, devices and their keys, the log | `%APPDATA%\Cookimote` |
| Browser files of the window | `%LOCALAPPDATA%\Cookimote` |
| Files from the phone | `Cookimote` in your Downloads folder |
| The row in the right-click menu, and the name behind the notifications | The registry, under `HKEY_CURRENT_USER\Software\Classes` |

To remove it after using the setup, uninstall it in Windows' list of installed apps; it asks whether to delete the settings as well. Without the setup, turn off "Start with Windows" and the right-click menu, quit, then delete the exe and these folders. It runs side by side with PC Remote and touches nothing of it.

## Building from source

On Windows, with Rust (gnu), MinGW-w64 and NASM installed: `cargo build --release`. The setup is made from `setup/setup.iss` with Inno Setup, and [release.yml](https://github.com/ngbsta/cookimote/blob/main/.github/workflows/release.yml) shows how both files of a release come about. Every language is one file in `web/lang`, those of the setup are in `setup/languages.iss`. The fonts are Gabarito for Milk, Corben, Jost and Caveat for Oven, and Jersey for Pixel, all under the SIL Open Font License (the texts are beside them); Plain uses that of the device. The licences of everything that is built in are in `licences.txt`, which comes with both files.

[docs/layers.md](docs/layers.md) says which part does what, [docs/protocol.md](docs/protocol.md) what phone and PC say to each other, [web/themes/README.md](web/themes/README.md) how to make a theme.

## Licence

Cookimote is free, and its source is open for everybody to read. It is under the [PolyForm Shield License 1.0.0](LICENSE.md): use it, change it and pass it on, for any purpose except a product that competes with it. This goes for version 3.0.0 as well, whose files came out before this text was added.

The name Cookimote and the cookie logo are not part of it: give a changed version a name and a logo of its own. Libraries and typefaces keep their own licences, see `licences.txt`.
