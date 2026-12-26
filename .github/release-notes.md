Two files, take one of them:

- **Cookimote-Setup.exe** is a setup wizard. It compiles Cookimote on your own PC and installs it, in one of eight languages.
- **Cookimote.zip** is portable. Extract it and open `Cookimote.exe`.

Both were made from this source by GitHub, see [release.yml](https://github.com/ngbsta/cookimote/blob/main/.github/workflows/release.yml).

New in 3.2.1:

- **The phone reads the QR code itself.** Under **New connection** press **Scan the QR code** and point the camera at the window. The page stays where it is, so an icon on the home screen is paired without a detour through the browser. If the page gets no camera, take a photo of the code. The pictures never leave the phone.

New in 3.2:

- **One code, one icon.** Scan the code in the window once and put the page on the home screen once. That icon works on your Wi-Fi and everywhere else, and it changes over by itself when you leave the house or come back. "Remote access", with its switch, its second page and its second icon, is gone.
- **Every paired device can use the PC from anywhere.** There is nothing to switch on. If a phone is lost, take it off the list under **Paired devices**, in the window or on another phone: it is out at once and gets in from nowhere. Somebody who scans the code outside your home network only gets in if you say yes in the window.
- **The icon on an iPhone connects,** no matter when you add it. Before, one that was added after the instructions had been closed did not.
- **No dead ends without a connection.** The phone now lists the PCs it knows, and **New connection** takes the six digits from **Use a code** in the window: that pairs an icon where it stands, nobody has to remove it and scan again. An old code that is opened once more no longer harms a pairing that works. A phone that was taken off the list can ask for access, and the window asks you.
- **Disconnect, or go to another PC:** tap **Connected** at the top of the page. The phone stays paired.
- **Files from the PC to the phone.** Right-click files and choose **Send with Cookimote**, drop them on the window, press **Send files** there, or copy them and press **To this phone** under Clipboard on the phone. A notice comes up on the phone, and two taps later they are among your photos, in the Files app or among the downloads. A device that is not connected gets them when it comes back. [How it goes, and what a phone allows](https://github.com/ngbsta/cookimote#files-from-the-pc).
- **Where the row in the right-click menu is:** Windows 11 keeps it in its longer menu. Hold **Shift** while you right-click, or choose **Show more options**. The setup has a box for it, and it can be switched on and off in the window, under **Files**.
- **A fourth theme, Plain.** It has a layout of its own: the touchpad and four keys, and everything else behind the cookie. It is also the lightest one. Milk stays the first.
- What you change in the settings of the phone, such as the speed of the pointer, stays that way. It went back every time the icon was opened.

**Coming from 3.1 or 3.0?** Phones that are paired stay paired. An old icon goes on working at home; for one that works everywhere, remove it, open the window's code with the camera and add the page to the home screen once more.

**Going back to an older version?** Switch the right-click menu off in the window first, under **Files**: older ones do not know it. Phones and settings stay.

**Coming from Cookie Remote?** That is what Cookimote was called until 2.0. Your phones, settings and favourites come along, and the old icons keep working at home. What came with 3.0 is on [its own page](https://github.com/ngbsta/cookimote/releases/tag/v3.0.0).
