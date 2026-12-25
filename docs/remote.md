# Remote access

How a phone reaches the PC from another network, and what keeps everybody else out.

## The idea

There is no server in the middle. The phone and the PC talk directly to each other (WebRTC data channels), encrypted from end to end. Two small things on the internet help them to find each other,
and both can be had for nothing:

- **The little page** (`door/`, at [cookimote.github.io](https://github.com/cookimote/cookimote.github.io), on GitHub Pages) is what the phone opens. It knows how to reach the PC, and the real page then comes from the PC itself.
- **The introduction service** (`signal/`, on Cloudflare) passes a handful of sealed letters from one to the other. After that it is out of it.

Two public STUN servers tell the PC and the phone their own address as others see it. There is no relay (TURN): if two networks do not let a direct connection through, there is none, and the phone says
what can be done about it.

At home nothing of this is needed. The address in the home network works without the internet, as it always did.

## What each part can see

| | sees | does not see |
| --- | --- | --- |
| Introduction service | the internet addresses of both, when they look for each other, how long the letters are, a random name for the PC and for each phone | names, keys, addresses in the home network, what is typed, clicked, copied or shown |
| Little page (GitHub) | that somebody with this internet address loaded a page | which PC, and everything else |
| STUN servers | the internet addresses | everything else |
| Internet providers in between | that the two exchange encrypted data, and how much | what it is |

Nothing is counted, measured or kept.

## Whom it is meant to keep out

People who are not in the house. Phones that were let in are trusted, and so is whoever sits at the PC.

**No open door.** The PC opens no port and asks no router to do so. It holds one outgoing connection to the introduction service, and only while remote access is switched on. Sockets for the direct connection
exist only while a phone that has proved itself is looking for the way or using it, and what does not come from there is dropped unread.

**No answer to strangers.** Everything begins with a letter that is sealed for this PC and shows which key wrote it (HPKE, RFC 9180, in its authenticated mode). A letter that does not open, comes from an unknown key
or was seen before gets no answer, nothing else happens, and no WebRTC code runs. The introduction service gives a stranger the same reply whether there is a PC or not.

**Permission by hand.** It is given to one device at a time, in the window on the PC: a QR code that works once and for five minutes, and then a question that shows four digits, the same as on the phone. The key for the home
network and the six digits are of no use here. A phone that is connected at home gets the invitation over that connection, covered with its own key, and is not asked about.

**The one in the middle.** The keys for the direct connection (the fingerprints of DTLS) travel in the sealed letters. Whoever runs or takes over the introduction service can keep the two apart, but cannot get between them,
read along or change anything.

**Keys that cannot be carried away.** On the phone the private key is made by the browser and never leaves it: no script can read it. On the PC it is locked with Windows' own protection for the user's account (DPAPI).

**The little page is the weak spot.** Whoever can change it can use the PCs of those who open it. So it is small, loads nothing from anywhere else (its content security policy forbids it), and is built from this repository. The account that can
write to this repository needs two-factor authentication. It has an address of its own, because other pages under the same one could not read the keys, but they could use them. Until 3.0 it was at
`ngbsta.github.io/cookimote`. The page there takes its phones along to the new address, so nobody has to give permission again.

**A lost phone.** Every other phone with remote access can take it off the list or switch remote access off altogether, from anywhere. At the PC it can be switched on again. After 30 days without use it switches itself off.

**A hole in Cookimote.** The introduction service can say that a version is no longer safe (`OLDEST_SAFE` in `signal/wrangler.toml`). Such a PC switches its remote access off and says where the new version is. That is all it can do:
it cannot send commands, and nothing is downloaded. At home everything goes on.

**Abuse.** One home may make 40 calls a minute, a call may carry 12 letters of at most 16,000 characters, and only the little page's own address may use the service from a browser.

### What remains

- Whoever unlocks a phone that has the permission can use the PC. That is true at home as well.
- While the instructions for the icon on an iPhone are open, the address of the page carries an invitation nobody at the PC is asked about. Who photographs the whole address in that moment, and is faster
  than the icon, is in. It would show: in the events of the window, and because the icon then asks for a new QR code.
- The introduction service can be swamped from many addresses at once. Then nobody finds his PC until that is over, or until the next day if the free daily limit is used up. Everything at home goes on.
- Two networks that both give every partner another address do not let each other through. Many mobile networks do that, but few routers at home.
- The home network itself is plain HTTP. Anybody in the same Wi-Fi who records everything can see what is typed there. That is why the PC asks once in a new network whether it can be trusted.
  A phone with remote access can use the encrypted way at home as well: it opens the little page there too and goes directly to the PC.

## How a connection comes about

1. The PC says to the introduction service which slots it listens for: one for each phone with the permission, one for each open invitation.
2. The little page opens a line to its slot and sends an *offer*, sealed for the PC, with its possible addresses.
3. The PC opens it, checks the key and that it is newer than the last one, opens its sockets, asks the STUN servers for its own address and answers, sealed for the phone.
4. Both knock at each other's addresses until one pair works. In the same house that is a local one, and then nothing leaves the house.
5. Three channels open: talk, pictures, requests. From here on it is the same conversation as at home ([protocol.md](protocol.md)).

The page keeps the last version of the screens that came from the PC, so it opens at once and also without the internet: then it leads to the address at home.

If the network changes or the phone wakes up, a new connection is made in the same way. It takes about a second.

### The icon on an iPhone

An iPhone keeps what a page knows apart for Safari and for the icon on the home screen. So while the page shows how to make an icon, its address carries an invitation for this same phone, good for one time and for one day. The icon starts with
it, gets a key of its own under the same entry on the PC's list, and never needs it again. In Safari it disappears from the address as soon as the instructions are closed, and the window on the PC notes when it was used.

## How far the free plans reach

GitHub Pages: 100 GB a month. The page weighs about 80 KB once, and after that nothing unless it changes.

Cloudflare Workers, free: 100,000 requests a day. A PC makes one whenever its line begins, a phone one for each connection; a message on a line counts a twentieth. Counted (`tests/measure_service.py`): a connection
takes one request and two messages, a few more if addresses are found late. A PC that is on all day with a phone that connects 30 times needs about 40 requests, so one day is enough for roughly 2,000 such PCs. If it is used
up, new connections wait until midnight UTC. Nobody pays anything: there is no card on file.

## Setting it up

1. **The page.** Settings → Pages → Deploy from a branch → `pages`, folder `/ (root)`.
2. **The service.** Cloudflare → My Profile → API Tokens → Create Token → *Edit Cloudflare Workers*. In this repository: Settings → Secrets and variables → Actions → New repository secret: `CLOUDFLARE_API_TOKEN` with the token,
   `CLOUDFLARE_ACCOUNT_ID` with the account's number. Then Actions → *Introduction service* → Run workflow.
3. **The addresses** go into `remote.json`.

`tests/real_signal.mjs` says whether the service does its work.
