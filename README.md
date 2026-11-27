# pi-store

A Windows 11 Microsoft Store style App Store app for the Raspberry Pi (built for the Pi 5, works on other Pis running Raspberry Pi OS). Native GTK app with the Windows 11 dark look, made to match [pi-explorer](https://github.com/wvfouram/pi-explorer) and [pi-taskmgr](https://github.com/wvfouram/pi-taskmgr).

![App Store](screenshots/home.png)

## Features

- **All the Windows-style Pi apps in one place**: Start menu, File Explorer, Task Manager, Settings, Notepad and the rest, with screenshots. **Get them all** installs every one you don't have yet
- **Over 30 popular apps** from Raspberry Pi OS: Chromium, Firefox, VLC, GIMP, LibreOffice, Thonny, VS Code, Arduino IDE, OpenSCAD, FreeCAD, PrusaSlicer, KiCad, RetroArch and more, sorted into categories
- **Search** the store, plus every package in Raspberry Pi OS
- **Get**, **Open**, **Update** and **Uninstall** buttons, a progress bar while it installs, and the full install log if something goes wrong
- **Library** with everything you installed from the store, **Check for updates** and **Update all**
- Installs run one after another in the background, with a notification when each one is ready
- **New apps show up on their own**: the list comes from `catalog.json` in this repo, which the store downloads every time it opens

![detail](screenshots/detail.png)
![piapps](screenshots/piapps.png)
![apps](screenshots/apps.png)

## Install

In a terminal on the Pi (as your normal user, not with sudo):

```
git clone https://github.com/wvfouram/pi-store.git && bash pi-store/install.sh
```

Then open **App Store** from the menu, or run `pi-store`.

Package installs go through a small helper, `/usr/local/libexec/pi-store-helper`, that can only install or remove packages. The installer lets members of the `sudo` group run it without a password. The Windows-style Pi apps run their own install.sh; if your account needs a password for sudo, the App Store asks for it once and forgets it when you close the store.

## Adding an app to the store

Add an entry to `catalog.json`: under `pi_apps` for a GitHub repo of `wvfouram` (it must have `install.sh`, `uninstall.sh`, `<repo>.svg` and a `screenshots` folder), or under `apps` for a Raspberry Pi OS package. Every copy of the App Store picks it up the next time it opens.

To update later:

```
cd ~/pi-store && git pull && bash install.sh
```

## Uninstall

```
bash pi-store/uninstall.sh
```

## License

MIT
