# Intel T2 Mac support for openSUSE Tumbleweed

This independent port is based on [KAIT2EN](https://github.com/kaiT2en/KaiT2en-Fedora).
Currently only tested on the 2020 Intel MBP (2 thunderbolt ports).
Supports for component I don't have (e.g., AMD graphics) are disabled to speed up building on OBS.

- [Try the KDE Live USB without installing](packaging/opensuse/live/README.md)
- [Installation, firmware transfer and build instructions](packaging/opensuse/README.md)
- [Open Build Service project and build status](https://build.opensuse.org/project/show/home:zruoyou:T2)

## Upstream community

Join the KAIT2EN community on [Discord](https://discord.gg/AGfjRk4ydj) or on
[Matrix](https://matrix.to/#/%23kait2en:matrix.org).

## Contributing upstream

Contributions are welcome, especially when they move KAIT2EN fixes closer to
clean upstream Linux support.

Please keep changes and PR descriptions focused.
**We will reject PRs and Issues when we notice we are talking to AI!**
At least talk to us in person.
We are not interested in workarounds.
We are not interested in major AI refactories.
There is a distinct difference between making broken things work and fixing things.

## License

The kernel modules are GPL-2.0. Everything else KAIT2EN writes, apps,
protocols, audio DSP profiles, scripts, howto documents and project text, is
GPL-3.0-or-later. Vendored third-party code keeps its upstream license. The
full breakdown is in [LICENSING.md](LICENSING.md).

The code licenses do not grant the KAIT2EN name or logo. Their use, and what
the project stands for, are described in [TRADEMARK.md](TRADEMARK.md) and
[VALUES.md](VALUES.md).
