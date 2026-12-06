# -*- coding: utf-8 -*-
"""
GitHub & E2 Store Auto-Updater for MizouScreenShot.
Automatically detects .ipk (opkg) vs .deb (dpkg/DreamOS) and installs updates.
Exclusive to mizouh1984.
"""

from __future__ import print_function
import json
import os
import time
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
    RELEASES_API_URL,
)
from .compat import (
    ensure_text,
    http_get_bytes,
    detect_package_format,
    connect_app_closed,
    connect_timer,
    shell_quote,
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
    """Checks GitHub / E2 Store version feed and installs IPK or DEB updates reliably."""

    def __init__(self):
        self._container = None
        self._conn = None
        self._poll_timer = None
        self._poll_conn = None
        self._pending_notice = None

    def check_for_updates_async(self):
        """Run silent startup update check in a background thread and notify safely on main thread."""
        self._pending_notice = None
        t = threading.Thread(target=self._background_check_worker)
        t.daemon = True
        t.start()
        self._poll_timer = eTimer()
        self._poll_conn = connect_timer(self._poll_timer, self._poll_background_notice)
        self._poll_timer.start(1000, False)

    def _background_check_worker(self):
        try:
            data = self._fetch_remote_manifest()
            remote_ver = data.get("version", PLUGIN_VERSION)
            if parse_version_tuple(remote_ver) > parse_version_tuple(PLUGIN_VERSION):
                self._pending_notice = "Update v%s available for %s! Open plugin settings to install." % (
                    remote_ver,
                    PLUGIN_NAME,
                )
            else:
                self._pending_notice = False
        except Exception:
            self._pending_notice = False

    def _poll_background_notice(self):
        if self._pending_notice is None:
            return
        if self._poll_timer:
            self._poll_timer.stop()
            self._poll_timer = None
            self._poll_conn = None
        msg = self._pending_notice
        self._pending_notice = None
        if msg:
            Notifications.AddNotification(
                MessageBox,
                msg,
                type=MessageBox.TYPE_INFO,
                timeout=6,
            )

    def _fetch_remote_manifest(self):
        """Fetch version.json with cache-busting timestamp and GitHub Releases API fallback."""
        sep = "&" if "?" in VERSION_JSON_URL else "?"
        bust_url = "%s%s_ts=%d" % (VERSION_JSON_URL, sep, int(time.time()))
        try:
            raw = http_get_bytes(bust_url, timeout=10)
            return json.loads(ensure_text(raw))
        except Exception:
            rel_raw = http_get_bytes(RELEASES_API_URL, timeout=10)
            rel_data = json.loads(ensure_text(rel_raw))
            tag = rel_data.get("tag_name", PLUGIN_VERSION).lstrip("vV")
            ipk_url = None
            deb_url = None
            for asset in rel_data.get("assets", []):
                url = asset.get("browser_download_url", "")
                if url.endswith(".ipk"):
                    ipk_url = url
                elif url.endswith(".deb"):
                    deb_url = url
            return {
                "version": tag,
                "ipk_url": ipk_url,
                "deb_url": deb_url,
                "changelog": rel_data.get("body") or "Latest GitHub Release.",
            }

    def _resolve_release_asset_url(self, pkg_fmt):
        """Query GitHub Releases API directly for matching .ipk or .deb download URL."""
        try:
            rel_raw = http_get_bytes(RELEASES_API_URL, timeout=10)
            rel_data = json.loads(ensure_text(rel_raw))
            suffix = ".%s" % pkg_fmt
            for asset in rel_data.get("assets", []):
                url = asset.get("browser_download_url", "")
                if url.endswith(suffix):
                    return url
        except Exception:
            pass
        return None

    def check_for_updates(self, session=None, silent=False):
        try:
            data = self._fetch_remote_manifest()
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
        if not pkg_url:
            pkg_url = self._resolve_release_asset_url(pkg_fmt)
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
                lambda ok: self._download_and_install(session, pkg_url, pkg_fmt, remote_ver) if ok else None,
                MessageBox,
                prompt,
                MessageBox.TYPE_YESNO,
            )
        else:
            Notifications.AddNotification(
                MessageBox,
                "Update v%s available for %s! Open plugin settings to install." % (remote_ver, PLUGIN_NAME),
                type=MessageBox.TYPE_INFO,
                timeout=6,
            )

    def _download_and_install(self, session, pkg_url, pkg_fmt, target_ver):
        tmp_pkg = "/tmp/%s_update.%s" % (PACKAGE_NAME, pkg_fmt)
        tmp_script = "/tmp/mizou_do_update.sh"
        log_file = "/tmp/mizou_update.log"

        payload = None
        last_err = None
        candidate_urls = [pkg_url]
        fallback_url = self._resolve_release_asset_url(pkg_fmt)
        if fallback_url and fallback_url not in candidate_urls:
            candidate_urls.append(fallback_url)

        for url in candidate_urls:
            try:
                data = http_get_bytes(url, timeout=35)
                if data and data[:7].startswith(b"!<arch>"):
                    payload = data
                    break
                last_err = ValueError("Invalid %s archive header from %s" % (pkg_fmt.upper(), url))
            except Exception as exc:
                last_err = exc

        if not payload:
            session.open(
                MessageBox,
                "Update download failed:\n%s" % (last_err or "Empty package"),
                MessageBox.TYPE_ERROR,
            )
            return

        try:
            with open(tmp_pkg, "wb") as fh:
                fh.write(payload)

            plugin_dir = os.path.dirname(os.path.abspath(__file__))
            if pkg_fmt == "deb":
                install_cmd = "dpkg -i --force-overwrite --force-depends --force-downgrade %s || apt-get -f -y install" % shell_quote(tmp_pkg)
            else:
                install_cmd = "opkg install --force-overwrite --force-reinstall --force-depends --force-downgrade %s" % shell_quote(tmp_pkg)

            script_content = (
                "#!/bin/sh\n"
                "LOG=%s\n"
                "rm -rf %s/__pycache__ 2>/dev/null || true\n"
                "rm -f %s/*.pyc 2>/dev/null || true\n"
                "(%s) >\"$LOG\" 2>&1\n"
                "RC=$?\n"
                "rm -f %s 2>/dev/null || true\n"
                "exit $RC\n"
            ) % (
                shell_quote(log_file),
                shell_quote(plugin_dir),
                shell_quote(plugin_dir),
                install_cmd,
                shell_quote(tmp_pkg),
            )
            with open(tmp_script, "w") as sh:
                sh.write(script_content)
            os.chmod(tmp_script, 0o755)
        except Exception as exc:
            session.open(MessageBox, "Failed preparing update script:\n%s" % exc, MessageBox.TYPE_ERROR)
            return

        self._container = eConsoleAppContainer()
        self._conn = connect_app_closed(
            self._container,
            lambda retval: self._on_install_done(session, retval, tmp_pkg, tmp_script, log_file, target_ver),
        )
        self._container.execute("/bin/sh %s" % shell_quote(tmp_script))

    def _on_install_done(self, session, retval, tmp_pkg, tmp_script, log_file, target_ver):
        self._conn = None
        self._container = None
        for p in (tmp_pkg, tmp_script):
            try:
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass

        log_tail = ""
        try:
            if os.path.exists(log_file):
                with open(log_file, "r") as fh:
                    lines = fh.read().strip().splitlines()
                    log_tail = "\n".join(lines[-5:])
        except Exception:
            pass

        # Verify that __init__.py on disk actually reflects the upgraded code
        disk_ok = False
        try:
            init_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "__init__.py")
            with open(init_path, "r") as fh:
                content = fh.read()
                if ('"%s"' % target_ver) in content or ("'%s'" % target_ver) in content:
                    disk_ok = True
        except Exception:
            disk_ok = (retval == 0)

        if retval == 0 and disk_ok:
            session.openWithCallback(
                lambda restart: session.open(TryQuitMainloop, 3) if restart else None,
                MessageBox,
                "%s updated to v%s successfully!\nRestart Enigma2 GUI now to activate the new version?"
                % (PLUGIN_NAME, target_ver),
                MessageBox.TYPE_YESNO,
            )
        else:
            detail = log_tail if log_tail else ("Exit code %s" % retval)
            session.open(
                MessageBox,
                "Update installation did not complete (code %s).\n%s" % (retval, detail),
                MessageBox.TYPE_ERROR,
            )


auto_updater = MizouAutoUpdater()
