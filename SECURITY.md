# Security

## Reporting a vulnerability

Please do not report vulnerabilities in a public issue. Use [Report a vulnerability](https://github.com/ngbsta/cookimote/security/advisories/new) under the Security tab of the repository. Reports submitted there are visible only to the maintainer.

Please include the version (displayed at the bottom of the settings on the phone), the conditions an attacker requires, and the steps to reproduce the issue. Conduct tests only on your own PC and in your own network.

## Supported versions

Only the latest release receives security fixes. If an older version is found to be unsafe for remote connections, these connections can be disabled for that version remotely, with a link to the new version. Local access is not affected, and this mechanism does not permit any other action on a PC.

## Scope of protection

[docs/remote.md](docs/remote.md) describes how a phone connects to the PC, locally and remotely, and which threats this design addresses. The local address of the PC uses plain HTTP and requires a trusted Wi-Fi network, see [Security in the README](README.md#security).
