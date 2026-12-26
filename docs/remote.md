# Local and remote access

This document describes how a phone connects to the PC, on the home network and from other networks, and how unauthorised access is prevented.

**A paired device can access the PC from anywhere, with all functions.** There is no separate switch or permission for this. To revoke access, remove the device from the list *Paired devices*, in the window on the PC or on any other paired phone.
The device is disconnected immediately and can no longer connect from any location. A lost phone should therefore be removed from the list. A removed device can only request access again, in which case the window asks for approval.

## Overview

There is no intermediate server. The phone and the PC communicate directly with each other (WebRTC data channels), with end-to-end encryption. Two small internet services help them to find each other, both of which are available free of charge:

- **The entry page** (`door/`, at [cookimote.github.io](https://github.com/cookimote/cookimote.github.io), on GitHub Pages) is the page the phone opens. It establishes the connection to the PC; the actual page is then supplied by the PC itself.
- **The introduction service** (`signal/`, on Cloudflare) forwards a small number of sealed letters between the two. It is not involved after that.

Two public STUN servers tell the PC and the phone their own external addresses. There is no relay (TURN): if two networks do not permit a direct connection, no connection is established, and the phone displays possible solutions.

The same procedure applies on the home network: the code in the window leads to the entry page, and the introduction service brings the two devices together there as well. They then communicate directly within the local network, and none of that traffic leaves it.
As a result, there is one code, one page and one icon, and the phone does not have to detect its location.

If the PC has no internet connection, or the introduction service does not respond, the local network address continues to work: the window then displays a code for it, and the page on the phone opens it with one tap. This works only on the home network.

The camera app of a phone opens the QR code in its browser, and an icon on the home screen is not informed of this. *New connection* on the entry page therefore reads the code itself: with the camera, or from a photo if the page has no access to the camera.
The content of the code is treated in the same way as an opened link. The images remain on the phone, and camera access is requested only when *Scan the QR code* is selected. The local network address does not use HTTPS, and browsers do not grant camera access to such pages.

*Use a code* in the window displays six digits. They are intended for phones on which the camera cannot be used, and can be entered on the entry page as well as at the local network address. The phone must be on the same local network; from any other location, the window asks for approval, as it does for the QR code.

## Data visible to each component

| | Visible | Not visible |
| --- | --- | --- |
| Introduction service | the internet addresses of both devices when they look for each other (including on the home network), the length of the letters, a random identifier for the PC and for each phone | names, keys, local network addresses, anything that is typed, clicked, copied or displayed |
| Entry page (GitHub) | that a device with a given internet address loaded a page | which PC is involved, and all other data |
| STUN servers | the internet addresses | all other data |
| Internet providers in between | that the two devices exchange encrypted data, and the amount | the content |

No data is counted, measured or stored.

## Threat model

The design protects against persons outside the home network. Paired phones are trusted, as is any person with physical access to the PC.

**No open ports.** The PC does not open a port and does not ask a router to do so. It maintains one outgoing connection to the introduction service. Sockets for the direct connection exist only while an authenticated phone is establishing or using a connection, and packets from any other source are discarded unread.

**No response to unknown clients.** Every connection begins with a letter that is sealed for this PC and identifies the key of its author (HPKE, RFC 9180, in authenticated mode). A letter that cannot be opened, originates from an unknown key or has been received before is not answered; no further action is taken, and no WebRTC code is executed.
The introduction service gives an unknown client the same reply whether or not the PC exists.

**Confirmation only when required.** The QR code in the window can be used once and is valid for five minutes. It is visible to anyone in the room, and a copied link can be passed on. By itself, it is therefore sufficient only for a phone on the local network.
In all other cases, the window asks for approval and displays four digits, which must match those on the phone.

The phone does not determine whether it is on the local network. The PC verifies this: at least one packet must arrive from an address on the same cable or Wi-Fi network, on a network that has been marked as trusted, and not from the router (which represents all external addresses). The PC then sends a query to exactly that address, using the password from the sealed letter,
and only a signed response from that address is accepted. A VPN, a shared internet address or a shared range of IPv6 addresses is not sufficient; in these cases, the window asks for approval. Until this has been decided, all data from the phone is held unread, and encryption is not yet initiated.

A phone that is connected locally by its network address receives the invitation over that connection, covered with its own key.

**The six digits only locate the PC.** Because they can be guessed, they do not grant access by themselves. The correct digits provide the phone with the same kind of invitation that a QR code contains, after which the procedure described above applies: on the local network, the phone is admitted; from any other location, the window asks for approval.
The two devices meet in one of one hundred rooms at the introduction service. The first two digits determine the room, which any client may enter. The other four digits are never transmitted, nor is any data that could be used to test a list of all possible codes: they serve as the password of a key exchange designed for such short secrets (CPace), in which each side must prove its knowledge of them.
An observer, including the introduction service, learns nothing. An attacker who takes the place of one of the two sides has one attempt, after which the window displays a different code. After three incorrect attempts within one hour, no attempt is accepted for half a minute, then for one minute, and so on up to one hour.
After a single incorrect attempt, approval is requested for the next phone with the correct digits, even on the local network. A code can be used once, for three minutes, and only while it is displayed in the window.

**A removed phone may request access.** Only the removed phone can do so, with its previous key, and only when *Request access* is selected on it. The window then displays its previous name and four digits, which must match those on the phone. If the request is approved, the phone is restored under that name. If it is denied, the phone can never submit another request, from any storage location on it, and must be paired again.
If the request is not answered, it is withdrawn after two and a half minutes, and the phone must wait before submitting the next one: half a minute, then two minutes, ten minutes, one hour, six hours and one day. The PC deletes its record of such phones after 90 days.

**Protection against interception.** The keys for the direct connection (the DTLS fingerprints) are transmitted in the sealed letters. An operator or attacker in control of the introduction service can prevent a connection, but cannot intercept, read or modify it.

**Non-extractable keys.** On the phone, the private key is generated by the browser and never leaves it: no script can read it. On the PC, it is protected with the Windows data protection of the user account (DPAPI).

**The entry page is the most sensitive component.** Anyone able to modify it could use the PCs of those who open it. It is therefore small, loads nothing from any other source (its content security policy prevents this) and is built from this repository. Its security is equivalent to that of the account with write access to this repository.
It has its own address, because other pages under the same address could not read the keys but could use them. Until version 3.0, it was located at `ngbsta.github.io/cookimote`. The page at that address transfers its phones to the new address, so that no approval has to be repeated.

**Files from the PC.** A file is sent only to the device selected on the PC. The phone receives its name, its size and a thumbnail, but never its folder, and cannot request anything else: there is no file listing, and no request accepts a path. Remotely, and locally through the entry page, files are transferred inside the encrypted connection.
Files that are too large for a page are transferred in a different way, on the home network only, see below. File names are neither logged nor stored elsewhere.

**Lost phones.** A phone that is removed from the list is disconnected immediately in every location, and its icons become invalid. If it requests access again, the request should be denied; this decision is permanent. Every other paired phone can also remove devices, from any location.

**Vulnerabilities in Cookimote.** The introduction service can declare a version unsafe (`OLDEST_SAFE` in `signal/wrangler.toml`). A PC with such a version closes its connection to the internet, no longer accepts remote connections, and indicates where the new version is available. The mechanism is limited to this:
it cannot send commands, and nothing is downloaded. Local access is not affected.

**Abuse protection.** One household may make 40 calls per minute, a call may carry 12 letters of at most 16,000 characters each, and only the address of the entry page may use the service from a browser.

### Remaining risks

- Anyone who can unlock a paired phone can use the PC. This also applies on the home network.
- **The link in the address bar of Safari.** On an iPhone, the address of the page always contains an invitation for an icon, see below. It can be used once, for one day, from anywhere and without approval. A person who obtains the link and opens it in a browser is not admitted: the page reports that it has expired, and the icon can still use it.
  However, only the phone itself can state whether a page was opened from an icon. A person with the necessary knowledge who obtains the link within that day could imitate this and would be admitted as this phone. This would be visible: the window records every use, and the actual icon then reports that its invitation has expired. Removing the phone from the list revokes both.
  The address should therefore not be shared while it contains data after the `#`. This is the consequence of an icon that never requires approval.
- A phone that connects through the plain local address receives the route to the encrypted page over that same connection. An attacker on the home Wi-Fi who not only records but also modifies traffic could use that route at that moment and would then be able to connect from anywhere as this phone.
  The window records when a phone has been transferred ("can now connect from anywhere"). This occurs once for each browser, and never for a phone that was paired with the code in the window.
- Any person on the home Wi-Fi who sees the code in the window and scans or enters it is paired. This was also the case in earlier versions. The window lists every device.
- Any client can enter the one hundred rooms in which the six digits are used and obstruct them: the window then displays one code after another, and the phone reports that the PC cannot be found. The QR code and the local address do not depend on these rooms.
- The introduction service can be overloaded from many addresses at once. In this case, no new connections can be established through it until the attack ends, or until the next day if the free daily limit has been reached. Local access through the network address is not affected.
- Two networks that both assign a different address to every connection do not permit direct connections with each other. This is common in mobile networks but rare in home routers.
- At its local network address, the PC uses plain HTTP. Anyone on the same Wi-Fi who records the traffic can read what is typed. For this reason, the PC asks once in each new network whether the network is trusted.
  Through the entry page, all traffic is also encrypted on the home network, with one exception: a file of more than 200 MB on an iPhone or iPad (500 MB on other devices) is downloaded by the browser itself, over plain HTTP. Its address cannot be guessed, is transmitted over the encrypted connection,
  is valid only for this device and expires when the file has been received, when the transfer is cancelled, or after one day. Anyone who records the Wi-Fi traffic during the transfer can nevertheless read the file.

## Establishing a connection

1. The PC informs the introduction service of the slots for which it accepts letters: one for each storage location on a phone (its browser, its icon) and one for each open invitation.
2. The entry page opens a connection to its slot and sends an *offer*, sealed for the PC, with its possible addresses.
3. The PC opens the letter, verifies the key and that the letter is newer than the previous one, opens its sockets and responds immediately with its local addresses. Meanwhile, it requests its external address from the STUN servers and transmits it a moment later.
4. Both sides test each other's addresses until one pair works. On the same local network, this is a local pair, and no traffic leaves the network.
5. Three channels are opened: conversation, pictures and requests. From this point, the conversation is identical to the local one ([protocol.md](protocol.md)).

The page stores the most recent version of the screens supplied by the PC. It therefore opens immediately, even without an internet connection, in which case it leads to the local address.

If the network changes or the phone wakes up, a new connection is established in the same way. This takes about one second.

### The icon on an iPhone

An iPhone stores the data of a page separately for Safari and for the icon on the home screen, and an icon receives only the address from which it was created. In Safari, the address therefore always contains an invitation for the same phone, which can be used once and is valid for one day.
The icon starts with this invitation, receives its own key under the same entry in the list on the PC, and does not require the invitation again. The permanent key is never part of the address.

The invitation is present whether or not the instructions are open. The PC issues the same invitation for half a day and then a new one, so that only a few exist for each phone at any time, and an icon created with an older invitation can still be opened until that invitation is one day old. As soon as an icon has used an invitation, the page receives a new one.
All invitations issued to a phone become invalid when the phone is removed from the list.

A client that connects with such an invitation must first state that it was opened from the home screen. Until then, the PC ignores all other messages; if it was not opened from the home screen, the entry is withdrawn and the invitation remains available for the icon.

An icon without a connection to a PC, because its invitation has expired or the phone has cleared its storage, can read the QR code or accept the six digits and is paired without being removed from the home screen. The instructions can be opened again in the settings of the page.

An icon that was created from the local address before version 3.2 continues to work there, and only there: on an iPhone, the target of an icon cannot be changed. In its settings, *Add to Home Screen* opens the page from which a new icon can be created. A page in a browser is transferred automatically.

## Limits of the free plans

GitHub Pages: 100 GB per month. The page has a size of about 100 KB and is downloaded once, and again only when it changes.

Cloudflare Workers, free plan: 100,000 requests per day. A PC makes one request whenever its connection begins, and one for each six-digit code. A phone makes one request for each connection, including on the home network, one for each entry of six digits, and one for each other known PC whenever the list of PCs has to be
displayed: availability is queried once and not repeatedly. A message on a connection counts as one twentieth of a request, and while the window of the PC is open, it sends one message every three minutes, because its code is renewed at that interval. An idle connection incurs no cost. Measured values (`tests/measure_service.py`): a connection requires one request and two messages, or slightly
more if addresses are found late. A PC that is on all day, whose phone is opened 50 times and whose window is open for one hour, requires about 60 requests, so the daily limit is sufficient for approximately 1,600 such PCs. With 150 connections, it is
sufficient for about 600. If the limit is reached, new connections through the entry page are not possible until midnight UTC, while the local address continues to work. No costs are incurred, as no payment method is registered.

## Deployment

1. **The page.** Settings → Pages → Deploy from a branch → `pages`, folder `/ (root)`.
2. **The service.** Cloudflare → My Profile → API Tokens → Create Token → *Edit Cloudflare Workers*. In this repository: Settings → Secrets and variables → Actions → New repository secret: `CLOUDFLARE_API_TOKEN` with the token,
   `CLOUDFLARE_ACCOUNT_ID` with the account number. Then Actions → *Introduction service* → Run workflow.
3. **The addresses** are entered in `remote.json`.

`tests/real_signal.mjs` verifies that the service is operating correctly.
