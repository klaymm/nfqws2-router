[Русский](README.md) | [English](README.en.md)

# nfqws2-router

![License](https://img.shields.io/github/license/klaymm/nfqws2-router) ![Platform](https://img.shields.io/badge/platform-Keenetic%20%7C%20Netcraze-blue)

A build of nfqws2 for Keenetic and Netcraze routers that makes Discord, including voice channels, and YouTube work through the router. nfqws2 is a program from the [zapret2](https://github.com/bol-van/zapret2) project: it modifies the first packets of a connection so that the provider's blocking system does not recognize the site.

The bypass runs on the router itself, nothing needs to be installed on phones and computers. The build includes 26 strategies and site lists from the [Flowseal 2.0.0-rc2 pre-release](https://github.com/Flowseal/zapret-discord-youtube/releases/tag/2.0.0-rc2) for zapret2. A strategy is a set of bypass techniques, ALT11 is enabled by default. The nfqws2 package comes from [nfqws2-keenetic](https://github.com/nfqws/nfqws2-keenetic), and the web interface is adapted from [nfqws-keenetic-web](https://github.com/nfqws/nfqws-keenetic-web).

## Features

- **Bypass on the router** - Discord (including voice channels) and YouTube work on all devices in the network
- **Flowseal strategies** - including the new ALT14, FAKE TLS AUTO ALT4, YouTube WS and WS2
- **Custom strategies** - copy profiles and edit nfqws2 ports and options in the web interface
- **Web interface** - change the strategy, add your own sites to `user.list`, set a password and turn on auto-update, unclear places have "?" hints
- **Device selection** - all devices, only devices from the router's access policy, or all except them
- **`nfqws2-router` command** - the same over SSH
- **Auto-update** - the build can update itself once a day

## Installation

Entware, the package manager for routers ([in internal memory](https://help.keenetic.com/hc/en-us/articles/360021888880) or [on a USB drive](https://help.keenetic.com/hc/en-us/articles/360021214160)), and the "Netfilter subsystem kernel modules" component in the router's web interface are required. Log in to the router over SSH, type `exec sh` and run:

```
opkg update && opkg install ca-certificates wget-ssl && wget -qO- https://raw.githubusercontent.com/klaymm/nfqws2-router/main/install.sh | sh
```

The script installs everything and asks about auto-update and a password for the web interface. If the first `opkg update` hangs for more than a minute, interrupt it (Ctrl+C) and run the command again.

## Usage

The web interface opens on port 90 of the router, for example `http://192.168.1.1:90`. There you can change the strategy if ALT11 does not help, add your own sites to `user.list`, set a password and turn on auto-update. The same is available over SSH:

```
nfqws2-router status              what is installed and whether nfqws2 is running
nfqws2-router strategy            list of strategies
nfqws2-router strategy alt5       switch to another strategy
nfqws2-router policy              router policies and device selection
nfqws2-router password off        log in without a password if it is forgotten
```

Which devices to process is chosen on the "Strategy" tab: all, only devices from the router's access policy, or all except them. Do not edit the config by hand, the build overwrites it.

To set up a custom strategy, select a preset on the "Strategy" tab and choose "Create a copy". Give the profile a name, edit the ports and zapret2 options, save it and select "Apply". Custom profiles are kept across updates. When editing the active strategy, "Save and apply" checks the new configuration and restores the previous one if nfqws2 fails to start. The editor supports zapret2 profile options and the lists, binary data and Lua functions included in the build.

## Updating and removal

To switch from the previous `nfqws2-flowseal` name, run the command in [Installation](#installation) once. It carries over your selected strategy, access settings, password and auto-update schedule.

A new version of the build is installed with `nfqws2-router update`, and `nfqws2-router update --check` shows what will change. To let the build update itself once a day, run `nfqws2-router autoupdate on`, switch it off with `autoupdate off`. Everything can be removed with `nfqws2-router remove`.

## Limitations

The previous build was tested on Netcraze Ultra. Flowseal's Game Filter is disabled. Packet capture on the router limits TCP window compensation on long connections when using YouTube WS or WS2. [Strategy details](docs/strategies.md)

## License

[MIT](LICENSE). The lists, fakes and Lua files in `flowseal/` and the web interface in `web/` come from other projects and are distributed under their licenses (also MIT), the texts are in those folders.
