# -*- coding: utf-8 -*-
"""
User-friendly Setup & Control Interface for MizouScreenShot.
Supports HD (1280x720) & FullHD (1920x1080) skins across all Enigma2 images.
Author: mizouh1984
"""

from __future__ import print_function
from enigma import getDesktop
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
try:
    from Screens.LocationBox import LocationBox
except ImportError:
    LocationBox = None
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.config import getConfigListEntry, configfile

from . import (
    init_plugin_config,
    get_screenshot_directory,
    PLUGIN_NAME,
    PLUGIN_VERSION,
    PLUGIN_AUTHOR,
)
from .compat import detect_available_storages, get_free_space_mb
from .KeymapHook import hotkey_controller
from .ScreenshotManager import screenshot_manager
from .BrowserScreen import MizouFileBrowserScreen
from .AutoUpdater import auto_updater


class MizouConfigScreen(ConfigListScreen, Screen):
    """Main Settings Screen for MizouScreenShot."""

    def __init__(self, session):
        Screen.__init__(self, session)
        fhd = getDesktop(0).size().width() >= 1920
        if fhd:
            self.skin = """
                <screen name="MizouConfigScreen" position="center,center" size="1280,780" title="MizouScreenShot Settings - mizouh1984" backgroundColor="#0f172a">
                    <widget name="header" position="30,20" size="1220,44" font="Regular;30" foregroundColor="#38bdf8" backgroundColor="#0f172a" transparent="1" />
                    <widget name="config" position="30,80" size="1220,500" itemHeight="44" scrollbarMode="showOnDemand" backgroundColor="#1e293b" foregroundColor="#f8fafc" />
                    <widget name="status" position="30,595" size="1220,90" font="Regular;22" foregroundColor="#cbd5e1" backgroundColor="#1e293b" valign="center" />
                    <widget source="key_red" render="Label" position="30,705" size="280,50" font="Regular;24" halign="center" valign="center" backgroundColor="#b91c1c" foregroundColor="#ffffff" />
                    <widget source="key_green" render="Label" position="343,705" size="280,50" font="Regular;24" halign="center" valign="center" backgroundColor="#15803d" foregroundColor="#ffffff" />
                    <widget source="key_yellow" render="Label" position="656,705" size="280,50" font="Regular;24" halign="center" valign="center" backgroundColor="#a16207" foregroundColor="#ffffff" />
                    <widget source="key_blue" render="Label" position="970,705" size="280,50" font="Regular;24" halign="center" valign="center" backgroundColor="#0369a1" foregroundColor="#ffffff" />
                </screen>
            """
        else:
            self.skin = """
                <screen name="MizouConfigScreen" position="center,center" size="980,560" title="MizouScreenShot Settings - mizouh1984" backgroundColor="#0f172a">
                    <widget name="header" position="20,14" size="940,34" font="Regular;22" foregroundColor="#38bdf8" backgroundColor="#0f172a" transparent="1" />
                    <widget name="config" position="20,56" size="940,360" itemHeight="34" scrollbarMode="showOnDemand" backgroundColor="#1e293b" foregroundColor="#f8fafc" />
                    <widget name="status" position="20,425" size="940,65" font="Regular;18" foregroundColor="#cbd5e1" backgroundColor="#1e293b" valign="center" />
                    <widget source="key_red" render="Label" position="20,502" size="215,42" font="Regular;19" halign="center" valign="center" backgroundColor="#b91c1c" foregroundColor="#ffffff" />
                    <widget source="key_green" render="Label" position="260,502" size="215,42" font="Regular;19" halign="center" valign="center" backgroundColor="#15803d" foregroundColor="#ffffff" />
                    <widget source="key_yellow" render="Label" position="500,502" size="215,42" font="Regular;19" halign="center" valign="center" backgroundColor="#a16207" foregroundColor="#ffffff" />
                    <widget source="key_blue" render="Label" position="745,502" size="215,42" font="Regular;19" halign="center" valign="center" backgroundColor="#0369a1" foregroundColor="#ffffff" />
                </screen>
            """

        self.cfg = init_plugin_config()
        self.setTitle("%s v%s - Exclusive %s" % (PLUGIN_NAME, PLUGIN_VERSION, PLUGIN_AUTHOR))
        self["header"] = Label("%s v%s | Exclusive Edition by %s" % (PLUGIN_NAME, PLUGIN_VERSION, PLUGIN_AUTHOR))
        self["status"] = Label("")
        self["key_red"] = StaticText("Cancel")
        self["key_green"] = StaticText("Save")
        self["key_yellow"] = StaticText("Gallery")
        self["key_blue"] = StaticText("Update")

        self.list = []
        ConfigListScreen.__init__(self, self.list, session=session)
        try:
            if hasattr(self["config"], "onSelectionChanged") and self._refresh_status not in self["config"].onSelectionChanged:
                self["config"].onSelectionChanged.append(self._refresh_status)
        except Exception:
            pass

        self["actions"] = ActionMap(
            ["SetupActions", "ColorActions", "MenuActions"],
            {
                "ok": self._on_ok_pressed,
                "cancel": self._cancel,
                "save": self._save,
                "red": self._cancel,
                "green": self._save,
                "yellow": self._open_gallery,
                "blue": self._check_update,
                "menu": self._capture_test,
            },
            -2,
        )

        self._build_entries()
        self._refresh_status()

    def _build_entries(self):
        cfg = self.cfg
        self.entry_storage = getConfigListEntry("Storage Device Path (Press OK to Browse)", cfg.storage_root)
        self.list = [
            getConfigListEntry("Enable Global Screenshot Hotkey", cfg.enabled),
            getConfigListEntry("Capture Button (Remote Hotkey)", cfg.hotkey),
            getConfigListEntry("Require Long Key Press", cfg.long_press),
            getConfigListEntry("Capture Mode (PNG Lossless)", cfg.capture_mode),
            getConfigListEntry("PNG Output Resolution", cfg.resolution),
            self.entry_storage,
            getConfigListEntry("Custom Screenshots Folder Name", cfg.folder_name),
            getConfigListEntry("Filename Prefix", cfg.filename_prefix),
            getConfigListEntry("Include Channel Name in Filename", cfg.include_channel),
            getConfigListEntry("OSD Notification Duration (Seconds)", cfg.notify_timeout),
            getConfigListEntry("Auto-Check GitHub Updates on Startup", cfg.auto_update),
        ]
        self["config"].list = self.list
        self["config"].l.setList(self.list)

    def _refresh_status(self):
        target = get_screenshot_directory()
        free_mb = get_free_space_mb(self.cfg.storage_root.value)
        storages = ", ".join(detect_available_storages())
        free_txt = ("%d MB free" % free_mb) if free_mb >= 0 else "Unmounted"
        self["status"].setText(
            "Save Path: %s (%s)\nDetected Mounts: %s | Press MENU to take a test PNG now."
            % (target, free_txt, storages)
        )

    def _on_ok_pressed(self):
        current = self["config"].getCurrent()
        if current == self.entry_storage and LocationBox is not None:
            self.session.openWithCallback(
                self._on_location_selected,
                LocationBox,
                text="Select storage mount for screenshots:",
                currDir=self.cfg.storage_root.value or "/media/hdd",
            )
        else:
            self._save()

    def _on_location_selected(self, chosen_path):
        if chosen_path:
            self.cfg.storage_root.value = chosen_path.rstrip("/") or "/media/hdd"
            self._build_entries()
            self._refresh_status()

    def _save(self):
        for item in self["config"].list:
            item[1].save()
        configfile.save()
        hotkey_controller.write_and_reload_keymap()
        self.session.openWithCallback(
            lambda _: self.close(),
            MessageBox,
            "Settings saved!\nScreenshots folder: %s" % get_screenshot_directory(),
            MessageBox.TYPE_INFO,
            timeout=3,
        )

    def _cancel(self):
        for item in self["config"].list:
            item[1].cancel()
        self.close()

    def _open_gallery(self):
        self.session.open(MizouFileBrowserScreen)

    def _check_update(self):
        auto_updater.check_for_updates(session=self.session, silent=False)

    def _capture_test(self):
        screenshot_manager.set_session(self.session)
        screenshot_manager.capture()
