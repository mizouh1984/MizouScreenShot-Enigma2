# -*- coding: utf-8 -*-
"""
MizouScreenShot - Exclusive Enigma2 High-Quality Screenshot Plugin
Author      : mizouh1984
Version     : 1.1.0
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
PLUGIN_VERSION = "1.1.0"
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

VIDEO_MODE_CHOICES = [
    ("native_ts", "True 4K Native Stream (Lossless TS)"),
    ("uhd_4k_priority", "4K UHD Priority (Raw DVB Stream)"),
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
    # Video recording settings (guarded individually for seamless upgrades from 1.0.x)
    if not hasattr(cfg, "video_enabled"):
        cfg.video_enabled = ConfigYesNo(default=True)
    if not hasattr(cfg, "video_hotkey"):
        cfg.video_hotkey = ConfigSelection(default="KEY_RECORD", choices=HOTKEY_CHOICES)
    if not hasattr(cfg, "video_long_press"):
        cfg.video_long_press = ConfigYesNo(default=False)
    if not hasattr(cfg, "video_mode"):
        cfg.video_mode = ConfigSelection(default="native_ts", choices=VIDEO_MODE_CHOICES)
    if not hasattr(cfg, "video_storage_root"):
        cfg.video_storage_root = ConfigText(default="/media/hdd", fixed_size=False)
    if not hasattr(cfg, "video_folder_name"):
        cfg.video_folder_name = ConfigText(default="MizouRecordings", fixed_size=False)
    if not hasattr(cfg, "video_prefix"):
        cfg.video_prefix = ConfigText(default="Mizou4K", fixed_size=False)
    if not hasattr(cfg, "video_include_channel"):
        cfg.video_include_channel = ConfigYesNo(default=True)
    if not hasattr(cfg, "show_rec_indicator"):
        cfg.show_rec_indicator = ConfigYesNo(default=True)
    if not hasattr(cfg, "video_max_duration"):
        cfg.video_max_duration = ConfigInteger(default=60, limits=(1, 360))
    if not hasattr(cfg, "video_min_free_mb"):
        cfg.video_min_free_mb = ConfigInteger(default=500, limits=(100, 10240))
    return cfg


def get_screenshot_directory():
    """Return full destination path for saved PNG screenshots."""
    cfg = init_plugin_config()
    root = (cfg.storage_root.value or "/media/hdd").strip().rstrip("/")
    folder = (cfg.folder_name.value or "MizouScreenshots").strip().strip("/")
    if not root:
        root = "/tmp"
    return os.path.join(root, folder) if folder else root


def get_video_directory():
    """Return full destination path for saved 4K MPEG-TS video recordings."""
    cfg = init_plugin_config()
    root = (cfg.video_storage_root.value or "/media/hdd").strip().rstrip("/")
    folder = (cfg.video_folder_name.value or "MizouRecordings").strip().strip("/")
    if not root:
        root = "/media/hdd"
    return os.path.join(root, folder) if folder else root


init_plugin_config()
