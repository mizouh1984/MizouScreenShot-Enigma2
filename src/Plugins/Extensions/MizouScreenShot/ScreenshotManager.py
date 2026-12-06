# -*- coding: utf-8 -*-
"""
High-quality PNG Screenshot Engine for Enigma2 using native grab / aio-grab.
Author: mizouh1984
"""

from __future__ import print_function
import os
import time
from enigma import eConsoleAppContainer, eServiceCenter
from Screens.MessageBox import MessageBox
from Tools import Notifications

from . import init_plugin_config, get_screenshot_directory, PLUGIN_NAME
from .compat import (
    makedirs_p,
    sanitize_filename,
    connect_app_closed,
    get_free_space_mb,
    shell_quote,
)


def find_grab_binary():
    """Locate Enigma2 screenshot binary across MIPS, ARM, AArch64, and SH4 boxes."""
    for candidate in ("/usr/bin/grab", "/usr/sbin/grab", "/bin/grab"):
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return "/usr/bin/grab"


class MizouScreenshotManager(object):
    """Non-blocking asynchronous PNG screenshot capture manager."""

    def __init__(self, session=None):
        self.session = session
        self._busy = False
        self._container = None
        self._closed_conn = None
        self._pending_callback = None
        self._last_file = None

    def set_session(self, session):
        self.session = session

    def _get_current_channel_name(self):
        if not self.session:
            return ""
        try:
            ref = self.session.nav.getCurrentlyPlayingServiceReference()
            if not ref:
                return ""
            info = eServiceCenter.getInstance().info(ref)
            if info:
                name = info.getName(ref)
                return sanitize_filename(name)
        except Exception as exc:
            print("[%s] Channel lookup skipped: %s" % (PLUGIN_NAME, exc))
        return ""

    def _resolve_target_directory(self):
        target_dir = get_screenshot_directory()
        try:
            makedirs_p(target_dir)
            probe_file = os.path.join(target_dir, ".mizou_write_test")
            with open(probe_file, "w") as fh:
                fh.write("ok")
            os.remove(probe_file)
            return target_dir, False
        except Exception as exc:
            print("[%s] Storage unavailable (%s): %s" % (PLUGIN_NAME, target_dir, exc))
            fallback = "/tmp/MizouScreenshots"
            makedirs_p(fallback)
            return fallback, True

    def _build_filename(self, cfg):
        timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        prefix = sanitize_filename(cfg.filename_prefix.value or "Mizou")
        parts = []
        if prefix:
            parts.append(prefix)
        if cfg.include_channel.value:
            channel = self._get_current_channel_name()
            if channel:
                parts.append(channel)
        parts.append(timestamp)
        return "_".join(parts) + ".png"

    def capture(self, callback=None):
        """Trigger high-quality lossless PNG capture without freezing Enigma2 UI."""
        if self._busy:
            self._notify("Screenshot capture already in progress...", MessageBox.TYPE_INFO, 2)
            return

        grab_bin = find_grab_binary()
        if not os.path.exists(grab_bin):
            self._notify(
                "Error: 'grab' binary not found on this Enigma2 image.\nPlease install aio-grab.",
                MessageBox.TYPE_ERROR,
                5,
            )
            if callback:
                callback(False, None)
            return

        cfg = init_plugin_config()
        target_dir, used_fallback = self._resolve_target_directory()
        free_mb = get_free_space_mb(target_dir)
        if 0 <= free_mb < 5:
            self._notify(
                "Insufficient free storage space in:\n%s" % target_dir,
                MessageBox.TYPE_ERROR,
                5,
            )
            if callback:
                callback(False, None)
            return

        filename = self._build_filename(cfg)
        output_path = os.path.join(target_dir, filename)
        self._last_file = output_path
        self._pending_callback = callback

        args = [grab_bin, "-p"]  # -p forces lossless high-quality PNG format
        mode = cfg.capture_mode.value
        if mode == "osd":
            args.append("-o")
        elif mode == "video":
            args.append("-v")

        res = cfg.resolution.value
        if res in ("1920", "1280"):
            args.extend(["-r", res])

        args.append(output_path)

        cmd_str = " ".join([shell_quote(a) for a in args])
        self._busy = True
        self._container = eConsoleAppContainer()
        self._closed_conn = connect_app_closed(
            self._container,
            lambda retval: self._on_capture_finished(retval, output_path, used_fallback),
        )
        print("[%s] Executing: %s" % (PLUGIN_NAME, cmd_str))
        self._container.execute(cmd_str)

    def _on_capture_finished(self, retval, output_path, used_fallback):
        self._busy = False
        self._closed_conn = None
        self._container = None
        cfg = init_plugin_config()
        timeout = int(cfg.notify_timeout.value or 4)

        success = retval == 0 and os.path.isfile(output_path) and os.path.getsize(output_path) > 0
        if success:
            size_kb = os.path.getsize(output_path) / 1024.0
            msg = "PNG Screenshot Saved (%.1f KB)\n%s" % (size_kb, output_path)
            if used_fallback:
                msg += "\n(Saved to /tmp fallback because selected disk is unmounted)"
            self._notify(msg, MessageBox.TYPE_INFO, timeout)
        else:
            self._notify(
                "Screenshot capture failed (exit code %s)." % retval,
                MessageBox.TYPE_ERROR,
                timeout,
            )

        if self._pending_callback:
            cb = self._pending_callback
            self._pending_callback = None
            cb(success, output_path if success else None)

    def _notify(self, text, msg_type, timeout):
        try:
            Notifications.AddNotification(MessageBox, text, type=msg_type, timeout=timeout)
        except Exception:
            if self.session:
                self.session.open(MessageBox, text, type=msg_type, timeout=timeout)


screenshot_manager = MizouScreenshotManager()
