# -*- coding: utf-8 -*-
"""
Dynamic Remote Control Hotkey Manager for MizouScreenShot.
Allows changing capture button directly from plugin settings on all receivers.
Author: mizouh1984
"""

from __future__ import print_function
import os
from enigma import eActionMap

try:
    import keymapparser
except ImportError:
    keymapparser = None

from . import init_plugin_config, PLUGIN_NAME
from .ScreenshotManager import screenshot_manager

PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
KEYMAP_PATH = os.path.join(PLUGIN_DIR, "keymap.xml")

# Enigma2 key codes mapped to internal numeric key IDs when using eActionMap
KEY_CODE_MAP = {
    "KEY_HELP": 138,
    "KEY_F1": 59,
    "KEY_F2": 60,
    "KEY_F3": 61,
    "KEY_F4": 62,
    "KEY_TV": 377,
    "KEY_MEDIA": 226,
    "KEY_TEXT": 388,
    "KEY_SUBTITLE": 370,
    "KEY_RECORD": 167,
    "KEY_RADIO": 385,
}


class MizouHotkeyController(object):
    """Global action map hook supporting short and long key presses."""

    def __init__(self):
        self._bound = False
        self._action_id = "MizouScreenShotGlobal"

    def install(self):
        if not self._bound:
            try:
                eActionMap.getInstance().bindAction("", -100, self._handle_key)
                self._bound = True
                print("[%s] Global hotkey hook installed." % PLUGIN_NAME)
            except Exception as exc:
                print("[%s] bindAction failed, falling back to keymap.xml: %s" % (PLUGIN_NAME, exc))
        self.write_and_reload_keymap()

    def uninstall(self):
        if self._bound:
            try:
                eActionMap.getInstance().unbindAction("", self._handle_key)
            except Exception:
                pass
            self._bound = False

    def _handle_key(self, key, flag):
        """
        Intercept remote key events cleanly.
        flag == 0: key make (press), flag == 1: key break (release), flag == 3: long press.
        """
        cfg = init_plugin_config()
        if not cfg.enabled.value:
            return 0

        target_key = cfg.hotkey.value
        target_code = KEY_CODE_MAP.get(target_key)
        if target_code is None or key != target_code:
            return 0

        want_long = bool(cfg.long_press.value)
        if want_long and flag == 3:
            screenshot_manager.capture()
            return 1
        if (not want_long) and flag == 0:
            screenshot_manager.capture()
            return 1
        return 0

    def write_and_reload_keymap(self):
        """Persist active hotkey to keymap.xml and reload Enigma2 keymap parser."""
        cfg = init_plugin_config()
        key_name = cfg.hotkey.value or "KEY_HELP"
        flags = "l" if cfg.long_press.value else "m"
        xml_content = (
            "<keymap>\n"
            '  <map context="GlobalActions">\n'
            '    <key id="%s" mapto="mizouCaptureScreenshot" flags="%s" />\n'
            "  </map>\n"
            "</keymap>\n"
        ) % (key_name, flags)
        try:
            with open(KEYMAP_PATH, "w") as fh:
                fh.write(xml_content)
            if keymapparser is not None:
                keymapparser.readKeymap(KEYMAP_PATH)
        except Exception as exc:
            print("[%s] Keymap reload notice: %s" % (PLUGIN_NAME, exc))


hotkey_controller = MizouHotkeyController()
