#!/bin/bash
# Removes App Store.
SRC="$(cd "$(dirname "$0")" && pwd)"
if [ "$(id -u)" = "0" ]; then
  echo "Run this as your normal user (not with sudo)."
  exit 1
fi

sudo rm -f /usr/local/libexec/pi-store-helper /etc/sudoers.d/pi-store
rm -rf "$HOME/.cache/pi-store"

sudo rm -rf /opt/pi-store /usr/local/bin/pi-store /usr/share/applications/pi-store.desktop \
  /usr/share/icons/hicolor/scalable/apps/pi-store.svg
sudo update-desktop-database -q /usr/share/applications 2>/dev/null || true
echo "App Store removed. Your settings are still in ~/.config/pi-store (delete that folder to remove them)."
