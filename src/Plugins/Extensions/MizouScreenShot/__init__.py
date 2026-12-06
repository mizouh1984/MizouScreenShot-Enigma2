# -*- coding: utf-8 -*-
"""
MizouScreenShot - Exclusive Enigma2 High-Quality Screenshot Plugin
Author      : mizouh1984
Version     : 1.0.4
Repository  : https://github.com/mizouh1984/MizouScreenShot-Enigma2
License     : GPLv3
Compatibility: Python 2.7 / Python 3.x | OE2.0 / OE2.5 / OE2.6 (IPK & DEB)
"""

from __future__ import print_function
import os
from Components.config import (
    config,
    ConfigSubsection,
    ConfigYesNo,
    ConfigSelection,
    ConfigText,
    ConfigInteger,
)

PLUGIN_NAME = "MizouScreenShot"
PACKAGE_NAME = "enigma2-plugin-extensions-mizouscreenshot"
PLUGIN_VERSION = "1.0.1"
PLUGIN_AUTHOR = "mizouh1984"
GITHUB_OWNER = "mizouh1984"
GITHUB_REPO = "MizouScreenShot-Enigma2"
VERSION_JSON_URL = "https://raw.githubusercontent.com/mizouh1984/MizouScreenShot-Enigma2/main/version.json"
RELEASES_API_URL = "https://api.github.com/repos/mizouh1984/MizouScreenShot-Enigma2/releases/latest"

HOTKEY_CHOICES = [
    ("KEY_HELP", "HELP"),
    ("KEY_F1", "F1"),
    ("KEY_F2", "F2"),
    ("KEY_F3", "F3"),
    ("KEY_F4", "F4"),
    ("KEY_TV", "TV"),
    ("KEY_MEDIA", "MEDIA"),
    ("KEY_TEXT", "TEXT"),
    ("KEY_SUBTITLE", "SUBTITLE"),
    ("KEY_RECORD", "RECORD"),
    ("KEY_RADIO", "RADIO"),
]

CAPTURE_MODE_CHOICES = [
    ("all", "Video + OSD (Full Screen)"),
    ("osd", "OSD Graphics Only"),
    ("video", "TV Video Frame Only"),
]

RESOLUTION_CHOICES = [
    ("native", "Native Full Quality (Original / 4K)"),
    ("1920", "Full HD (1920px Width)"),
    ("1280", "HD Ready (1280px Width)"),
]

STORAGE_CHOICES = [
    ("/media/hdd", "/media/hdd (Internal HDD)"),
    ("/media/usb", "/media/usb (External USB)"),
    ("/media/sd", "/media/sd (SD Card)"),
    ("/media/mmc", "/media/mmc (Internal eMMC)"),
    ("/media/net", "/media/net (Network Share)"),
    ("/tmp", "/tmp (Temporary RAM)"),
]


def init_plugin_config():
    """Register persistent plugin settings in Enigma2 /etc/enigma2/settings."""
    if not hasattr(config.plugins, "mizouscreenshot"):
        config.plugins.mizouscreenshot = ConfigSubsection()
    cfg = config.plugins.mizouscreenshot
    if not hasattr(cfg, "enabled"):
        cfg.enabled = ConfigYesNo(default=True)
        cfg.hotkey = ConfigSelection(default="KEY_HELP", choices=HOTKEY_CHOICES)
        cfg.long_press = ConfigYesNo(default=False)
        cfg.capture_mode = ConfigSelection(default="all", choices=CAPTURE_MODE_CHOICES)
        cfg.resolution = ConfigSelection(default="native", choices=RESOLUTION_CHOICES)
        cfg.storage_root = ConfigText(default="/media/hdd", fixed_size=False)
        cfg.folder_name = ConfigText(default="MizouScreenshots", fixed_size=False)
        cfg.filename_prefix = ConfigText(default="Mizou", fixed_size=False)
        cfg.include_channel = ConfigYesNo(default=True)
        cfg.notify_timeout = ConfigInteger(default=4, limits=(1, 15))
        cfg.auto_update = ConfigYesNo(default=True)
    return cfg


def get_screenshot_directory():
    """Return full destination path for saved PNG screenshots."""
    cfg = init_plugin_config()
    root = (cfg.storage_root.value or "/media/hdd").strip().rstrip("/")
    folder = (cfg.folder_name.value or "MizouScreenshots").strip().strip("/")
    if not root:
        root = "/tmp"
    return os.path.join(root, folder) if folder else root


init_plugin_config()
