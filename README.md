# 🍪 Cookimote

Cookimote turns a phone or tablet into the touchpad, keyboard, media remote and live touch screen of a Windows 11 PC, both on the home network and remotely. Files can be transferred in both directions.

No app has to be installed on the phone; everything runs in the browser. The interface is available in Čeština, Deutsch, English, Español, Français, Polski, Slovenčina and Türkçe.

<p align="center">
  <img src="docs/touchpad.png" width="24%" alt="Touchpad tab with click buttons, keys and volume">
  <img src="docs/player.png" width="24%" alt="Player tab with cover, time bar and playback buttons">
  <img src="docs/shortcuts.png" width="24%" alt="Shortcuts tab with favourites, sending files and window keys">
  <img src="docs/timer.png" width="24%" alt="Sleep, shut down and the shutdown timer">
</p>
<p align="center"><img src="docs/screen.png" width="80%" alt="The PC's screen live on the phone, held sideways"></p>
<p align="center"><img src="docs/tablet.png" width="80%" alt="On a tablet the player and the touchpad are displayed side by side"></p>
<p align="center"><img src="docs/themes.png" width="80%" alt="The player in the four themes: Milk, Oven, Pixel and Plain"></p>
<p align="center"><img src="docs/window.png" width="60%" alt="The window on the PC"></p>

## Setup

1. Choose one of the two editions:

   | | [**Setup**](https://github.com/ngbsta/cookimote/releases/latest/download/Cookimote-Setup.exe) | [**Portable**](https://github.com/ngbsta/cookimote/releases/latest/download/Cookimote.zip) |
   | --- | --- | --- |
   | Description | A setup wizard that compiles the source code on the PC | The compiled program |
   | Installation | Open `Cookimote-Setup.exe`, choose a language and follow the steps | Extract the zip file into a folder and open `Cookimote.exe` |
   | Requirements | About 250 MB of downloads, 3 GB of temporary free space and several minutes | None |
   | Result | Available in the Start menu and in the Windows list of installed apps | Runs from the folder in which it was placed |

   The setup downloads a C compiler and Rust into a temporary folder and deletes them once it is complete. Administrator rights are not required. Setup can be cancelled at any time: all files it downloaded are deleted, and a version that is already installed remains unchanged. To update, open the newer setup or replace the exe; paired phones remain paired. This also applies when upgrading from Cookie Remote, the name used for Cookimote until version 2.0.
2. If Windows asks for network access, allow it. Otherwise, the phone cannot connect to the PC.
3. Scan the QR code in the window with the camera of the phone or tablet. On the home network, no further steps are required. If the phone is on a different network, the window displays four digits and asks for confirmation. To add further devices, choose **Add a device**. Each device has its own key and can be removed individually.
4. Add the page to the home screen so that it opens like an app, without an address bar. The page displays the required steps: on an iPhone or iPad, **Share** → **Add to Home Screen**; on Android, the menu of the browser. The same icon works on the home network and remotely. The instructions are also available in the settings of the page.

### System requirements

| | Minimum version | Tested with |
| --- | --- | --- |
| PC | Windows 11 | Windows Server 2025, which is based on the same core as Windows 11 |
| iPhone, iPad | iOS and iPadOS 15.4, in Safari | Apple's simulator, with the actual Safari browser |
| Android phones and tablets | Chrome 108, Samsung Internet 21 | Google's emulator (Android 13 to 16), with its bundled version of Chrome and with a newer engine. Samsung Internet has not been tested |

Version 3 has not yet been tested on a wide range of physical devices. Please [report your experience](https://github.com/ngbsta/cookimote/issues/new/choose) with your device. Unsupported browser versions display a corresponding message. Automated tests cover all screen sizes from small phones to 13-inch tablets, in portrait and landscape orientation, folded and unfolded.

### If Windows displays "Windows protected your PC"

The files are not digitally signed, because a signing certificate involves a recurring annual cost. Windows displays this message for every unsigned program it does not recognise. Click **More info**, then **Run anyway**. This is required only once.

If the program is blocked without a message, right-click the zip file, open **Properties**, select **Unblock** and extract the file again.

## Usage

**On every tab:** Esc is located at the bottom left, the volume control in the middle and the play button at the bottom right. Tap the ends of the volume bar to change the volume in steps, slide along the bar to set an exact level, or tap the number to mute.

**Touchpad:** Slide: move the pointer. Tap: left click. Tap with two fingers or press and hold: right click. Tap with three fingers: middle click. Slide with two fingers: scroll. Press and hold, then slide: drag and drop. Ctrl, Alt and Shift apply to the next key.

**Keyboard:** The phone's own keyboard is used, including its autocorrect and suggestions. Autocorrect can be turned off with `Aa`, which is recommended when entering a password.

**Player:** Drag the cookie to seek. Move the finger away from the bar for finer steps. If several players are open, tap the name of the current player to select another one. See [Players](#players).

**Screen:** Taps are sent directly to the PC. Pinch to zoom and tap with two fingers to right-click. The light button in the middle (Touch / Pointer) switches to touchpad mode. The phone does not lock automatically while this tab is open.

**Shortcuts:** This tab contains favourites (which can be changed with Edit; addresses, programs and links such as `steam://…` are supported), files received from the PC, options for sending photos, files, text and links to the PC, the clipboard, and window and browser shortcuts. **Switch window** lists the open windows on the PC, which can be brought to the front, minimised, closed or moved to the other monitor.

**Clipboard:** **To the PC** and **To this phone** transfer text, links and images. A transfer takes place only when one of these buttons is pressed, never automatically. Content that a password manager has marked as confidential is sent only after confirmation.

**Sound:** Tap the name of the sound output on the Player tab to select another output or to set the volume of individual programs.

**Sleep, shut down, restart:** These functions are available from the power button at the top. Hold until the cookie disappears. The action can then be cancelled within 8 seconds. To schedule a shutdown, turn the cookie around the ring, where one full turn corresponds to one hour, and hold the button above it. A scheduled shutdown can be cancelled until the time has elapsed.

**Tablets:** The player and the touchpad are displayed side by side, and the keys of both are always available.

**Theme and language:** Both can be changed in the window on the PC or in the settings on the phone. The settings are shared by the PC and all phones. The available themes are Milk, Oven, Pixel and Plain. Changes take effect immediately and do not interrupt the connection.

**Plain** has its own layout and is intended for users who primarily require the touchpad. Instead of tabs, there are four keys at the bottom: the cookie, the keyboard, volume and play. The cookie opens and closes the menu, which contains all other functions. The current media is displayed in a line above the keys; tap the line to open the player. Plain is also the least resource-intensive of the four themes.

**Networks:** When the PC connects to a network for the first time, the window asks whether the network is trusted. On a trusted home network, the code alone is sufficient to connect a new phone. On any other network, the window requests confirmation for every new phone, and the local address of the PC remains closed. Devices that are already paired can connect in either case.

Closing the window leaves the program running in the notification area. To quit, right-click the cookie icon there and choose **Quit**.

## Files from the PC

There are four equivalent ways to send a file from the PC to a phone or tablet:

- **Right-click the file** and choose **Send with Cookimote**. Windows 11 lists the entries of most programs in its extended menu: hold **Shift** while right-clicking, or choose **Show more options**. In the new menu that has been rolled out to Windows since October 2026, the entry can also be enabled permanently under Settings → Personalization → Context menu.
- **Drop the file** on the window.
- Choose **Send files** in the window.
- **Copy the file** in File Explorer, then choose **To this phone** under Clipboard on the phone.

<p align="center"><img src="docs/files.png" width="80%" alt="A notification for an incoming photo on the phone, and the window on the PC with the current transfers"></p>

The setup adds the entry to the right-click menu unless the option is cleared. In the portable edition, the entry can be enabled in the window, under **Files**. Administrator rights are not required.

If one device is connected, the files are sent to that device. If several devices are connected, the window asks for the recipient, listing the most recently used device first. If no device is connected, one of the paired devices can be selected: the files are sent when that device connects, within one day at most and only while Cookimote is running. Several files are sent as a single transfer. Folders cannot be sent.

On the phone, a notification with **Get** and **Later** is displayed at the top, either immediately or as soon as the page is opened. Postponed files are available under Shortcuts. Because web pages cannot save files on their own, the next steps depend on the device:

| | |
| --- | --- |
| iPhone, iPad | The system menu opens. **Save Image** or **Save Video** saves the file to Photos, and **Save to Files** saves it to a folder. Photos does not support videos in the VP9 or AV1 format, which are common on YouTube, and does not report this. Cookimote therefore displays a message, and such videos are saved to Files. |
| Android | The file is saved to the downloads. From the second file onwards, Chrome may ask once whether multiple downloads are permitted. |
| More than 200 MB on an iPhone or iPad, more than 500 MB on Android | Available only on the home network. The browser downloads the file directly, regardless of its size, and can resume an interrupted download. On an iPhone, the download takes place in Safari, and the page describes the required steps. |
| At the address on the home network (no internet connection, icons created before version 3.2) | An iPhone displays photos, which can be saved to Photos by pressing and holding or saved as a file, and downloads all other files in Safari. Chrome reports that a document cannot be downloaded securely: tap **Keep**. In this case, multiple documents are downloaded individually, with one tap each. |

## Local and remote access

**A paired device can access the PC from anywhere: over Wi-Fi, over mobile data and from abroad.** No additional setting is required. If a phone is lost or a user should no longer have access, remove the device under **Paired devices** in the window on the PC or in the settings of any other paired phone. The device is disconnected immediately and can no longer connect from any location. On the removed phone, **Request access** can be selected; the window then asks for approval. A denial is permanent.

The phone and the PC communicate directly, with end-to-end encryption. On the home network, the traffic does not leave the network. No intermediate server is able to read the data. Two small free services allow the devices to find each other, **including on the home network**: a page hosted on GitHub, and a service on Cloudflare that forwards a small number of sealed messages. These services can see the internet addresses of the devices and the time at which they connect, but no names, keys or information about how the PC is used. [Technical description and threat model](docs/remote.md).

Additional information:

- **New connection** on the phone can read the QR code in the window directly: choose **Scan the QR code**. This also pairs an existing icon on the home screen without removing it. If the page cannot access the camera, a photo of the code can be used instead.
- **Use a code** in the window displays six digits. Enter them on the phone under **New connection** for the same result. The phone must be on the same network; otherwise, the window asks for approval.
- Tap **Connected** at the top of the page to disconnect temporarily or to switch to another PC that is saved on the phone. The device remains paired.
- If the home network has no internet connection, the window displays a different code for the local network address. This code works only on the home network. The icon indicates that the internet connection is missing and opens the local address with one tap.
- A PC in sleep mode cannot be reached. Cookimote does not change the Windows power settings.
- Some networks do not permit direct connections between two devices. In this case, the phone displays a message with possible solutions.
- Icons created before version 3.2 continue to work on the home network. For an icon that works everywhere, tap **Add to Home Screen** in its settings.
- On an iPhone, do not share the address of the page in Safari: for one day, it contains the information an icon requires to connect. Opening the address in a browser does not grant access, but [it could be misused with specialist knowledge](docs/remote.md#remaining-risks).

## Players

| | |
| --- | --- |
| **All functions:** name, time, seeking, speed, subtitles, language, full screen | MPC-HC, MPC-BE, PotPlayer, mpv, Kodi |
| **All functions except speed** | BS.Player, SMPlayer |
| **No time and no speed:** these players do not report their position, so steps of ten seconds are offered instead of a time bar | VLC, GOM Player (the language cannot be changed in GOM Player either) |
| **Functions supported by the web page** | Chrome, Edge |
| **Play, pause, ten seconds back and forward, volume** | Any other player that Cookimote does not recognise but that appears in the Windows volume mixer |
| **Supported, but not tested or only partially tested** | Firefox, Opera, Brave, Spotify, iTunes, Apple Music, AIMP, Winamp, foobar2000, MusicBee, KMPlayer, Plex, Jellyfin, Stremio, Windows Media Player |

Commands are sent only to the player displayed on the phone, never to another program. Instructions for adding a player are available in [docs/players.md](docs/players.md).

## Troubleshooting

- **The phone cannot reach the PC:** Make sure that the PC is on, is not in sleep mode and has an internet connection. On a home network without internet access, both devices must be on the same Wi-Fi network. Guest networks isolate devices from each other. If the window displays a firewall warning, choose **Fix**. If the phone displays "Approve this network on the PC", answer the question in the window.
- **The camera does not open the QR code:** Choose **Use a code** in the window, open [cookimote.github.io](https://cookimote.github.io) or the displayed address in the browser of the phone and enter the 6 digits.
- **The icon reports that the pairing was removed, or asks for a code:** The icon does not have to be deleted. **Request access** sends a request to the PC, and **New connection** accepts the 6 digits.
- **An older shortcut no longer works:** Shortcuts created before version 3.2 open the local network address. If the network does not support `cookimote.local`, the shortcut uses the IP address of the PC and stops working when that address changes. Remove the shortcut and add a new one using the QR code.
- **A video is black on the phone:** Services such as Netflix protect their content, which can therefore appear black in the live view. Playback on the PC is not affected and the player buttons continue to work.
- **The PC is locked or displays a permission prompt:** In this state, Windows does not allow any program to capture the screen or enter text. Windows also blocks remote clicks in windows opened as administrator, such as Task Manager. The phone displays a message and offers another window.
- **Other problems:** Right-click the cookie icon in the notification area and choose **Show the log file**. The log describes the causes of errors and does not contain anything that was typed, copied, opened or viewed. Please attach it when you [report the problem](https://github.com/ngbsta/cookimote/issues/new/choose).

New versions are announced on the [releases page](https://github.com/ngbsta/cookimote/releases). To receive email notifications from GitHub, choose **Watch** → **Custom** → **Releases**. The program itself does not check for updates.

## Security

- A device can be paired only with the QR code or with a 6-digit code that is valid for 3 minutes. Each device receives its own key, which is never transmitted over the network in readable form; both sides prove that they possess it.
- The connection is end-to-end encrypted, including on the home network. The only exception is the local network address (no internet connection, icons created before version 3.2), which uses plain HTTP: anyone on the same Wi-Fi network who records the traffic can read what is typed. The same applies to files that are too large for the page, see [above](#files-from-the-pc).
- The PC does not open any port to the internet, and its web server accepts only devices on the same network. Unknown clients receive no response that would reveal the existence of a PC.
- If a version is found to contain a serious vulnerability, the service on Cloudflare can report this. Remote connections are then disabled until the program is updated; local access continues to work.
- A file from the PC is sent only to the selected device, with its name but without its folder. Its address cannot be guessed, is valid for that device only, and expires when the file has been received, when the transfer is cancelled, or after one day. Phones cannot browse the folders of the PC.
- Failed attempts result in progressively longer waiting periods. Individual devices or all devices can be removed in the window.
- Keys are protected with the Windows data protection of the user account. Cookimote contains no statistics, tracking or advertising.

Please do not report vulnerabilities in a public issue. Use **Report a vulnerability** under the Security tab of the repository.

## Storage locations

| Content | Location |
| --- | --- |
| Settings, favourites, devices and their keys, the log | `%APPDATA%\Cookimote` |
| Browser files of the window | `%LOCALAPPDATA%\Cookimote` |
| Files received from the phone | `Cookimote` in the Downloads folder |
| The entry in the right-click menu | The registry, under `HKEY_CURRENT_USER\Software\Classes` |

If Cookimote was installed with the setup, uninstall it from the Windows list of installed apps; the uninstaller asks whether the settings should also be deleted. For the portable edition, turn off "Start with Windows" and the right-click menu, quit the program, then delete the exe and the folders listed above. Cookimote can be used alongside PC Remote and does not modify it.

## Building from source

On Windows, with Rust (gnu), MinGW-w64 and NASM installed, run `cargo build --release`. The setup is built from `setup/setup.iss` with Inno Setup, and [release.yml](https://github.com/ngbsta/cookimote/blob/main/.github/workflows/release.yml) defines how both files of a release are created. Each language is stored in one file in `web/lang`; the languages of the setup are stored in `setup/languages.iss`. The fonts are Gabarito for Milk, Corben, Jost and Caveat for Oven, and Jersey for Pixel, all under the SIL Open Font License (the licence texts are stored next to the fonts); Plain uses the system font of the device. The licences of all included components are listed in `licences.txt`, which is supplied with both files.

[docs/layers.md](docs/layers.md) describes the structure of the code, [docs/protocol.md](docs/protocol.md) the communication between the phone and the PC, and [web/themes/README.md](web/themes/README.md) how to create a theme.

## Licence

Cookimote is available free of charge, and its source code is publicly accessible. It is licensed under the [PolyForm Shield License 1.0.0](LICENSE.md): it may be used, modified and distributed for any purpose except for a product that competes with it. This also applies to version 3.0.0, whose files were published before this text was added.

The name Cookimote and the cookie logo are not covered by this licence: modified versions must use their own name and logo. Libraries and typefaces remain subject to their own licences, see `licences.txt`.
