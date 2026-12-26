Two editions are available; only one of them is required:

- **Cookimote-Setup.exe** is a setup wizard. It compiles Cookimote on the PC and installs it. Eight languages are available.
- **Cookimote.zip** is the portable edition. Extract the file and open `Cookimote.exe`.

Both files were built from this source code by GitHub, see [release.yml](https://github.com/ngbsta/cookimote/blob/main/.github/workflows/release.yml).

New in 3.2.1:

- **The phone can read the QR code directly.** Under **New connection**, choose **Scan the QR code** and point the camera at the window. The page remains open, so an icon on the home screen can be paired without opening the browser. If the page cannot access the camera, take a photo of the code. The images never leave the phone.

New in 3.2:

- **One code, one icon.** Scan the code in the window once and add the page to the home screen once. The icon works on the home Wi-Fi network and everywhere else, and switches automatically when the location changes. The separate "Remote access" option, with its switch, second page and second icon, has been removed.
- **Every paired device can access the PC from anywhere.** No additional setting is required. If a phone is lost, remove it under **Paired devices**, in the window or on another phone: it is disconnected immediately and can no longer connect from any location. If the code is scanned outside the home network, access is granted only after approval in the window.
- **The icon on an iPhone connects reliably,** regardless of when it is added. Previously, an icon that was added after the instructions had been closed did not connect.
- **Improved options when no connection is available.** The phone now lists the PCs it knows, and **New connection** accepts the six digits from **Use a code** in the window. This pairs an existing icon without removing it and scanning again. Opening an expired code no longer affects a valid pairing. A phone that was removed from the list can request access, and the window asks for approval.
- **Disconnect or switch to another PC:** tap **Connected** at the top of the page. The phone remains paired.
- **Files from the PC to the phone.** Right-click files and choose **Send with Cookimote**, drop them on the window, choose **Send files** there, or copy them and choose **To this phone** under Clipboard on the phone. A notification is displayed on the phone, and the files can be saved to Photos, the Files app or the downloads with two taps. Devices that are not connected receive the files when they reconnect. [Details and device-specific limitations](https://github.com/ngbsta/cookimote#files-from-the-pc).
- **Location of the entry in the right-click menu:** Windows 11 displays the entry in its extended menu. Hold **Shift** while right-clicking, or choose **Show more options**. The setup includes an option for this entry, which can also be turned on and off in the window, under **Files**.
- **A fourth theme, Plain.** This theme has its own layout: the touchpad and four keys, with all other functions in the menu behind the cookie. It is also the least resource-intensive theme. Milk remains the first theme in the list.
- Changes made in the settings of the phone, such as the pointer speed, are now retained. Previously, they were reset each time the icon was opened.

**Upgrading from 3.1 or 3.0:** Paired phones remain paired. Existing icons continue to work on the home network. For an icon that works everywhere, remove the existing icon, open the code in the window with the camera and add the page to the home screen again.

**Returning to an older version:** First turn off the right-click menu in the window, under **Files**, because older versions do not support it. Phones and settings are retained.

**Upgrading from Cookie Remote:** This was the name of Cookimote until version 2.0. Phones, settings and favourites are transferred, and existing icons continue to work on the home network. The changes introduced in 3.0 are described on [a separate page](https://github.com/ngbsta/cookimote/releases/tag/v3.0.0).
