# Cookie Remote

Turns your phone into the touchpad, keyboard, player remote and live touch screen of your Windows 11 PC, over the same Wi-Fi.

There is no app to install on the phone, everything runs in the browser. It speaks Čeština, Deutsch, English, Español, Français, Polski, Slovenčina and Türkçe. The PC side is for Windows 11. So far it has been used with Safari on iOS; it should open in a browser on Android too, but that has not been tried yet.

<p align="center">
  <img src="docs/touchpad.png" width="24%" alt="Touchpad tab with click buttons, keys and volume">
  <img src="docs/player.png" width="24%" alt="Player tab with cover, time bar and playback buttons">
  <img src="docs/shortcuts.png" width="24%" alt="Shortcuts tab with favourites, sending files and window keys">
  <img src="docs/timer.png" width="24%" alt="Sleep, shut down and the shutdown timer">
</p>
<p align="center"><img src="docs/screen.png" width="80%" alt="The PC's screen live on the phone, held sideways"></p>
<p align="center"><img src="docs/themes.png" width="80%" alt="The player in the three themes: Milk, Oven and Pixel"></p>
<p align="center"><img src="docs/window.png" width="60%" alt="The window on the PC"></p>

## Setup

1. Choose one of the two:

   | | [**Setup**](https://github.com/ngbsta/cookie-remote/releases/latest/download/Cookie-Remote-Setup.exe) | [**Portable**](https://github.com/ngbsta/cookie-remote/releases/latest/download/Cookie-Remote.zip) |
   | --- | --- | --- |
   | What it is | A setup wizard that compiles the source code on your own PC | The finished exe |
   | How | Open `Cookie-Remote-Setup.exe`, choose a language and click through | Extract the zip into a folder, open `Cookie Remote.exe` there |
   | Needs | About 250 MB of downloads, 3 GB of free space meanwhile, a few minutes | Nothing else |
   | Afterwards | In the Start menu and in Windows' list of installed apps | Runs from where you put it |

   The setup downloads a C compiler and Rust into a temporary folder and deletes them when it is done. It does not need an administrator. You can cancel it at any moment: it deletes everything it brought, and a version that is already installed stays as it was. To update, open the newer setup or replace the exe; your phone stays paired.
2. If Windows asks about network access, allow it. Otherwise the phone cannot reach the PC.
3. Scan the QR code in the window with your phone's camera.
4. To put it on the home screen, in Safari tap **Share**, then **Add to Home Screen**. If you can't see Share, it is in the menu next to the address bar. The address bar goes away and it opens like an app.

### If Windows says "Windows protected your PC"

Neither file is signed, because a signing certificate costs money every year. Windows shows this for every unsigned program it does not know. Click **More info**, then **Run anyway**. You only do this once.

If it is blocked without a message, right-click the zip, open **Properties**, tick **Unblock** and extract it again.

## Using it

**On every tab:** Esc is at the bottom left, volume in the middle, play at the bottom right. Tap the ends of the volume bar for steps, slide on it for an exact level, tap the number to mute.

**Touchpad:** Slide: pointer. Tap: left click. Tap with two fingers or press and hold: right click. Tap with three fingers: middle click. Slide two fingers: scroll. Press, hold and slide: drag and drop. Ctrl, Alt and Shift apply to the next key.

**Keyboard:** It is your phone's own one, with its autocorrect and suggestions. Turn autocorrect off with `Aa` when typing a password.

**Player:** Drag the cookie to seek. Move your finger away from the bar for finer steps.

**Screen:** Your finger touches the PC. Pinch to zoom, tap with two fingers to right-click. The light button in the middle (Touch / Pointer) switches to using the screen as a touchpad. The phone does not lock itself while this tab is open.

**Shortcuts:** Favourites (change them with Edit; an address, a program or something like `steam://…` works), sending photos, files, text and links, window and browser shortcuts.

**Sleep and shut down:** From the power button at the top. Hold until the cookie is gone. After that you have 8 seconds to cancel. To shut down later, turn the cookie round the ring, where one round is an hour, and hold the button above it; it can be cancelled until the time is up.

**Theme:** Milk, Oven or Pixel, in the window on the PC or in the phone's settings. The PC and every phone wear the same one and change together.

**Language:** Choose it in the window on the PC. The phone takes the same one, unless you choose another one for it in its own settings.

Closing the window leaves the program running in the tray. To quit, right-click the cookie in the tray and choose **Quit**.

## If something does not work

- **The phone can't reach the PC:** Are both on the same Wi-Fi? Guest networks keep devices apart. If the window shows a firewall warning, press **Fix**.
- **The camera won't open the QR code:** Press **Use a code** in the window, open the address it shows in Safari and type the 6 digits.
- **The shortcut stops working one day:** If your network does not allow `cookie.local`, the shortcut uses the PC's IP address and breaks when that changes. Remove it and add it again from the QR code. A fixed IP for the PC in your router solves it for good.
- **A film is black on the phone:** Sites like Netflix protect their picture, so it can be black in the live view. It plays normally on the PC and the player buttons keep working.
- **While the PC is locked or shows a permission prompt**, Windows lets no program see the screen or type. It also blocks clicks from outside in windows opened as administrator, such as Task Manager.

## Security

- A phone pairs only with the QR code or with a 6-digit code that lives for 3 minutes. The connection key never crosses the network in readable form; both sides prove that they know it.
- Only connections from the home network are accepted. Wrong tries have to wait longer and longer.
- The connection is not encrypted (HTTP). Do not use it on a Wi-Fi you don't trust.
- **Forget all** unpairs every phone.

## Where things are kept

| What | Where |
| --- | --- |
| Settings, favourites and the key | `%APPDATA%\Cookie Remote\settings.json` |
| Browser files of the window | `%LOCALAPPDATA%\Cookie Remote` |
| Files from the phone | `Cookie Remote` in your Downloads folder |

To remove it after using the setup, uninstall it in Windows' list of installed apps; it asks whether to delete the settings as well. Without the setup, turn off "Start with Windows", quit, then delete the exe and these folders. It runs side by side with PC Remote and touches nothing of it.

## Building from source

On Windows, with Rust (gnu), MinGW-w64 and NASM installed: `cargo build --release`. The setup is made from `setup/setup.iss` with Inno Setup, and [release.yml](https://github.com/ngbsta/cookie-remote/blob/main/.github/workflows/release.yml) shows how both files of a release come about. Every language is one file in `web/lang`, those of the setup are in `setup/languages.iss`. The fonts are Gabarito for Milk, Corben, Jost and Caveat for Oven, and Jersey for Pixel, all under the SIL Open Font License (`web/GABARITO-OFL.txt` and `web/skins/fonts`).
