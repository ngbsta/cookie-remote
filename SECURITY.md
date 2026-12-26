# Security

## Reporting a hole

Please do not write it into a public issue. Use [Report a vulnerability](https://github.com/ngbsta/cookimote/security/advisories/new) under the repository's Security tab: only the maintainer sees what you write there.

Helpful are the version (at the bottom of the phone's settings), what an attacker needs, and the steps. Try it only on your own PC and in your own network.

## Which version gets corrections

The latest release. If an older one turns out to be unsafe for connections from outside, those can be switched off in it from afar, with a link to the new version. Use at home goes on, and nothing else can be done to a PC in this way.

## What is protected, and what is not

[docs/remote.md](docs/remote.md) describes how a phone reaches the PC, at home and from anywhere, and what that protects against. The local address of the PC is plain HTTP and needs a Wi-Fi that you trust, see [Security in the README](README.md#security).
