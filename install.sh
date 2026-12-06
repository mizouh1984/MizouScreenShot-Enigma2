#!/bin/sh
REPO="https://github.com/mizouh1984/MizouScreenShot-Enigma2/releases/latest/download"
if command -v opkg >/dev/null 2>&1; then
    wget -qO /tmp/m.ipk "$REPO/enigma2-plugin-extensions-mizouscreenshot_all.ipk" && opkg install --force-overwrite /tmp/m.ipk && rm -f /tmp/m.ipk
elif command -v dpkg >/dev/null 2>&1; then
    wget -qO /tmp/m.deb "$REPO/enigma2-plugin-extensions-mizouscreenshot_all.deb" && dpkg -i /tmp/m.deb && apt-get -f -y install && rm -f /tmp/m.deb
fi
