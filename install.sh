#!/bin/bash
# Installer for App Store (Windows 11 style) on Raspberry Pi
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
if [ "$(id -u)" = "0" ]; then
  echo "Run this as your normal user (not with sudo). It will ask for sudo when needed."
  exit 1
fi

echo "==> Installing packages"
sudo apt-get update || echo "   (apt update had errors, continuing)"
if ! sudo apt-get install -y python3-gi python3-gi-cairo gir1.2-gtk-3.0 git xdg-utils; then
  for p in python3-gi python3-gi-cairo gir1.2-gtk-3.0 git xdg-utils; do
    sudo apt-get install -y "$p" || echo "   (could not install $p)"
  done
fi
sudo apt-get install -y fonts-open-sans || echo "   (Open Sans font not available, using system font)"
for p in ; do
  sudo apt-get install -y "$p" || echo "   ($p not available, skipping)"
done

echo "==> Installing app"
sudo install -d /opt/pi-store
sudo install -m 644 "$SRC/pi_store.py" /opt/pi-store/pi_store.py
printf '#!/bin/sh\nexec /usr/bin/python3 /opt/pi-store/pi_store.py "$@"\n' | sudo tee /usr/local/bin/pi-store >/dev/null
sudo chmod 755 /usr/local/bin/pi-store

echo "==> Adding menu entry and icon"
sudo install -D -m 644 "$SRC/pi-store.svg" /usr/share/icons/hicolor/scalable/apps/pi-store.svg
sudo gtk-update-icon-cache -f -t /usr/share/icons/hicolor >/dev/null 2>&1 || true
sudo tee /usr/share/applications/pi-store.desktop >/dev/null <<'DESK'
[Desktop Entry]
Type=Application
Name=App Store
GenericName=Software store
Comment=Get the Windows-style Pi apps and other software
Exec=pi-store 
Icon=pi-store
Terminal=false
Categories=System;PackageManager;GTK;
StartupWMClass=pi-store
StartupNotify=true
DESK
sudo update-desktop-database -q /usr/share/applications 2>/dev/null || true

echo "==> Installing the App Store helper (installs and removes packages)"
sudo install -D -m 755 "$SRC/pi-store-helper" /usr/local/libexec/pi-store-helper
TMP="$(mktemp)"
echo "%sudo ALL=(root) NOPASSWD: /usr/local/libexec/pi-store-helper" > "$TMP"
if sudo visudo -cf "$TMP" >/dev/null; then
  sudo install -m 440 "$TMP" /etc/sudoers.d/pi-store
else
  echo "   (could not add the sudoers rule; installing apps will not work)"
fi
rm -f "$TMP"

echo
echo "Done. Open App Store from the menu or run: pi-store"
