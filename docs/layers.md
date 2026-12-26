# Architecture

This document describes the responsibilities of each part of the code. The boundaries between the layers ensure that a new connection method, a phone app, a player or a theme can be added without rewriting existing code.

```
        phone                                                PC
  themes      web/themes/*/                            themes      web/themes/*/  (src/themes.rs)
  screens     pad, typing, player, screen,             actions     media, stream, power, clip, files,
              clip, more, phone (.js)                              touch, keys, devices, events
  conversation  link.js                                conversation  session.rs, asks.rs
  ─────────────────────────────── docs/protocol.md ───────────────────────────────
  way         way.js  (local)                          way         local/   (local)
              door/way.js  (remote)                                remote/  (remote)
  browser     host.js, store.js                        Windows     win/  (mock/ in the tests)
```

## On the phone

- **`host.js`** and the short file **`store.js`** are the only files that use special browser functions: the location of the page and the content of the link, storage, haptic feedback,
  keeping the screen on, the clipboard, file selection, the home screen, full screen and error handling. An app that displays the same page supplies its own version of these two files. The camera is the only exception, see `scan.js`.
- **`way.js`** is the connection to the PC: pairing, keys, the connection itself and requests. The functions that a connection method has to provide, about a dozen, are listed at the top of that file. The page that is loaded from the internet
  supplies a different implementation as `window.WAY` (`door/way.js`). No other file depends on the implementation. One flag (`way.home`) indicates whether the connection is limited to the home network: `link.js` requires it to describe the
  available options when the PC does not respond, and themes that are not in use are loaded in advance only where this incurs no data charges.
- **`link.js`** monitors the connection, reconnects, and passes messages to their registered handlers (`on.name = …`).
- **`off.js`**, with `off.html` and `off.css`, is the screen displayed when there is no connection: the cause, the available options, the PCs known to this phone, and the six digits. It is used in two places, in the page supplied by the PC and in the entry page on the internet (`door/`), which is available
  before any PC has responded. The page that uses it specifies the available options in `off.at`. Information about known PCs is stored only in `door/`.
- **`scan.js`** reads the QR code of a PC for that screen, with the camera or from a photo, and passes on the invitation it contains. It is also part of both pages. **`qr.js`** is the only third-party component of the pages: it locates the
  code in an image. Its origin is documented at the top of the file.
- **The screens** send messages and listen for them (`on`, `after`). They have no knowledge of addresses or keys.
- **Themes** are folders: colours, fonts, scenery, drawings, the appearance of the window on the PC and the name in every language. `src/themes.rs` detects them at build time. Anything a theme does not define is taken
  from Milk. A theme may restyle existing elements, and it may supply its own layout, which rearranges the elements of the page; their behaviour remains the responsibility of the screens. Neither can add
  functions. See the beginning of `web/theme.js` and [web/themes/README.md](../web/themes/README.md).

The page is assembled into a single file by `src/pages.rs`. It has no other dependencies and can therefore also be displayed inside an app: `tests/test_protocol.py` opens it from a file, with either connection method.
`tests/test_code.py` verifies these boundaries.

## On the PC

- **`link.rs`** defines a connection to a phone: an output (`Out`), an input (`In`), and the type of route.
- **`local/`** is the web server for the home network: WebSocket, HTTP, the greeting with keys (`greet.rs`) and the network name (`mdns.rs`). It responds to private addresses only.
- **`remote/`** is the connection through the page on the internet, used locally and remotely, see [remote.md](remote.md).
- **`session.rs`** represents one connected phone. The same code converts its messages into actions, regardless of the connection method. **`asks.rs`** does the same for requests: files, clipboard, pictures.
- **`devices.rs`** is the list of phones and their keys, **`nets.rs`** the list of networks and their trust status, **`config.rs`** the settings file.
- **`media.rs`** determines the active player, **`stream.rs`** which part of the screen is sent to which phone (`tiles.rs` detects changes, `jpeg.rs` and `cpu.rs` handle compression, `thrift.rs` limits the amount of data
  sent to phones with a remote connection).
- **`win/`** contains all code that calls Windows, and **`win/players/`** one file for each player ([players.md](players.md)). **`mock/`** provides the same functions to the tests on Linux as a simulated PC.
  No code outside these two folders calls Windows.
- **`log.rs`** records the causes of errors, without any personal data.

The cookie, the icons and the images of the setup are generated by the scripts in `design/`; the results are stored in `assets/`, `setup/` and `web/icons.svg`.

## On the internet

- **`door/`** is the entry page that phones open. It establishes the connection to the PC and then replaces itself with the page supplied by the PC, so the two may be of different versions.
- **`signal/`** is the introduction service. It forwards sealed letters and has no access to any other information.

Both addresses are stored exclusively in `remote.json`. If one of them is missing there, only the local network address is available, and no screen refers to any other option.

## Moving the entry page to another address

1. Publish the page at the new address (`python3 door/build.py FOLDER`), with the new `door` in `remote.json`, and add its origin to `DOORS` in `signal/wrangler.toml`.
2. Build the page again for the previous address with `--moved https://new.address/`. A client that opens it there, for example an existing icon, is connected to the PC once, receives an invitation for the new address
   and is redirected there. No device has to be paired again.
3. Keep the previous address available for as long as existing icons may use it.
