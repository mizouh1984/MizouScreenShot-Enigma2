# -*- coding: utf-8 -*-
"""
GitHub & E2 Store Auto-Updater for MizouScreenShot.
Automatically detects .ipk (opkg) vs .deb (dpkg/DreamOS) and installs updates.
Exclusive to mizouh1984.
"""

from __future__ import print_function
import json
import os
import threading
from enigma import eConsoleAppContainer, eTimer
from Screens.MessageBox import MessageBox
from Screens.Standby import TryQuitMainloop
from Tools import Notifications

from . import (
    PLUGIN_NAME,
    PLUGIN_VERSION,
    PACKAGE_NAME,
    VERSION_JSON_URL,
)
from .compat import (
    ensure_text,
    http_get_bytes,
    detect_package_format,
    connect_app_closed,
)


def parse_version_tuple(ver_str):
    parts = []
    for chunk in ensure_text(ver_str).lstrip("vV").split("."):
        digits = "".join(ch for ch in chunk if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


class MizouAutoUpdater(object):
    """Checks GitHub / E2 Store version feed and installs IPK or DEB updates."""

    def __init__(self):
        self._container = None
        self._conn = None
        self._ui_timer = None
        self._ui_timer_conn = None

    def _run_on_main_thread(self, callback):
        """Safely dispatch UI calls back to Enigma2's main thread."""
        self._ui_timer = eTimer()
        self._ui_timer_conn = connect_app_closed(self._ui_timer, callback)
        self._ui_timer.start(100, True)

    def check_for_updates_async(self):
        """Run silent startup update check in a background thread."""
        t = threading.Thread(target=self.check_for_updates, kwargs={"session": None, "silent": True})
        t.daemon = True
        t.start()

    def check_for_updates(self, session=None, silent=False):
        try:
            raw = http_get_bytes(VERSION_JSON_URL, timeout=10)
            data = json.loads(ensure_text(raw))
        except Exception as exc:
            if not silent and session:
                session.open(
                    MessageBox,
                    "Could not reach update server:\n%s" % exc,
                    MessageBox.TYPE_ERROR,
                    timeout=6,
                )
            return

        remote_ver = data.get("version", PLUGIN_VERSION)
        if parse_version_tuple(remote_ver) <= parse_version_tuple(PLUGIN_VERSION):
            if not silent and session:
                session.open(
                    MessageBox,
                    "%s v%s is up to date." % (PLUGIN_NAME, PLUGIN_VERSION),
                    MessageBox.TYPE_INFO,
                    timeout=4,
                )
            return

        pkg_fmt = detect_package_format()
        pkg_url = data.get("ipk_url") if pkg_fmt == "ipk" else data.get("deb_url")
        if not pkg_url:
            pkg_url = data.get("packages", {}).get(pkg_fmt)
        changelog = data.get("changelog", "Stability & performance improvements.")

        if not pkg_url:
            if not silent and session:
                session.open(
                    MessageBox,
                    "New version v%s found, but no .%s package URL is published." % (remote_ver, pkg_fmt),
                    MessageBox.TYPE_WARNING,
                    timeout=5,
                )
            return

        prompt = (
            "New %s update available: v%s (installed: v%s)\n\n"
            "Changes: %s\n\n"
            "Download and install .%s update now?"
        ) % (PLUGIN_NAME, remote_ver, PLUGIN_VERSION, changelog, pkg_fmt)

        if session:
            session.openWithCallback(
                lambda ok: self._download_and_install(session, pkg_url, pkg_fmt) if ok else None,
                MessageBox,
                prompt,
                MessageBox.TYPE_YESNO,
            )
        else:
            msg = "Update v%s available for %s! Open plugin settings to install." % (remote_ver, PLUGIN_NAME)
            self._run_on_main_thread(
                lambda: Notifications.AddNotification(
                    MessageBox,
                    msg,
                    type=MessageBox.TYPE_INFO,
                    timeout=6,
                )
            )

    def _download_and_install(self, session, pkg_url, pkg_fmt):
        tmp_pkg = "/tmp/%s_update.%s" % (PACKAGE_NAME, pkg_fmt)
        try:
            payload = http_get_bytes(pkg_url, timeout=30)
            if not payload or not payload[:7].startswith(b"!<arch>"):
                raise ValueError("Downloaded file is not a valid IPK/DEB archive")
            with open(tmp_pkg, "wb") as fh:
                fh.write(payload)
        except Exception as exc:
            session.open(MessageBox, "Update download failed:\n%s" % exc, MessageBox.TYPE_ERROR)
            return

        if pkg_fmt == "deb":
            cmd = "DEBIAN_FRONTEND=noninteractive dpkg -i --force-overwrite --force-confold '%s' || apt-get -f -y install" % tmp_pkg
        else:
            cmd = "opkg install --force-reinstall '%s'" % tmp_pkg

        self._container = eConsoleAppContainer()
        self._conn = connect_app_closed(
            self._container,
            lambda retval: self._on_install_done(session, retval, tmp_pkg),
        )
        self._container.execute("/bin/sh", "/bin/sh", "-c", cmd)

    def _on_install_done(self, session, retval, tmp_pkg):
        self._conn = None
        self._container = None
        try:
            if os.path.exists(tmp_pkg):
                os.remove(tmp_pkg)
        except Exception:
            pass

        if retval == 0:
            session.openWithCallback(
                lambda restart: session.open(TryQuitMainloop, 3) if restart else None,
                MessageBox,
                "%s updated successfully!\nRestart Enigma2 GUI now to activate the new version?" % PLUGIN_NAME,
                MessageBox.TYPE_YESNO,
            )
        else:
            session.open(
                MessageBox,
                "Update installation returned exit code %s." % retval,
                MessageBox.TYPE_ERROR,
            )


auto_updater = MizouAutoUpdater()
