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
from Screens.ChoiceBox import ChoiceBox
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
    get_video_directory,
    PLUGIN_NAME,
    PLUGIN_VERSION,
    PLUGIN_AUTHOR,
)
from .compat import detect_available_storages, get_free_space_mb
from .KeymapHook import hotkey_controller
from .ScreenshotManager import screenshot_manager
from .VideoRecorder import video_recorder
from .BrowserScreen import MizouFileBrowserScreen
from .VideoBrowserScreen import MizouVideoBrowserScreen
from .AutoUpdater import auto_updater


class MizouConfigScreen(ConfigListScreen, Screen):
    """Main Settings Screen for MizouScreenShot & 4K Video Recorder."""

    def __init__(self, session):
        Screen.__init__(self, session)
        fhd = getDesktop(0).size().width() >= 1920
        if fhd:
            self.skin = """
                <screen name="MizouConfigScreen" position="center,center" size="1320,820" title="MizouScreenShot &amp; 4K Video Settings - mizouh1984" backgroundColor="#0f172a">
                    <widget name="header" position="30,20" size="1260,44" font="Regular;30" foregroundColor="#38bdf8" backgroundColor="#0f172a" transparent="1" />
                    <widget name="config" position="30,80" size="1260,540" itemHeight="42" scrollbarMode="showOnDemand" backgroundColor="#1e293b" foregroundColor="#f8fafc" />
                    <widget name="status" position="30,635" size="1260,90" font="Regular;22" foregroundColor="#cbd5e1" backgroundColor="#1e293b" valign="center" />
                    <widget source="key_red" render="Label" position="30,745" size="290,50" font="Regular;24" halign="center" valign="center" backgroundColor="#b91c1c" foregroundColor="#ffffff" />
                    <widget source="key_green" render="Label" position="353,745" size="290,50" font="Regular;24" halign="center" valign="center" backgroundColor="#15803d" foregroundColor="#ffffff" />
                    <widget source="key_yellow" render="Label" position="676,745" size="290,50" font="Regular;24" halign="center" valign="center" backgroundColor="#a16207" foregroundColor="#ffffff" />
                    <widget source="key_blue" render="Label" position="1000,745" size="290,50" font="Regular;24" halign="center" valign="center" backgroundColor="#0369a1" foregroundColor="#ffffff" />
                </screen>
            """
        else:
            self.skin = """
                <screen name="MizouConfigScreen" position="center,center" size="1000,590" title="MizouScreenShot &amp; 4K Video Settings - mizouh1984" backgroundColor="#0f172a">
                    <widget name="header" position="20,14" size="960,34" font="Regular;22" foregroundColor="#38bdf8" backgroundColor="#0f172a" transparent="1" />
                    <widget name="config" position="20,56" size="960,390" itemHeight="32" scrollbarMode="showOnDemand" backgroundColor="#1e293b" foregroundColor="#f8fafc" />
                    <widget name="status" position="20,455" size="960,65" font="Regular;17" foregroundColor="#cbd5e1" backgroundColor="#1e293b" valign="center" />
                    <widget source="key_red" render="Label" position="20,532" size="220,42" font="Regular;19" halign="center" valign="center" backgroundColor="#b91c1c" foregroundColor="#ffffff" />
                    <widget source="key_green" render="Label" position="266,532" size="220,42" font="Regular;19" halign="center" valign="center" backgroundColor="#15803d" foregroundColor="#ffffff" />
                    <widget source="key_yellow" render="Label" position="512,532" size="220,42" font="Regular;19" halign="center" valign="center" backgroundColor="#a16207" foregroundColor="#ffffff" />
                    <widget source="key_blue" render="Label" position="760,532" size="220,42" font="Regular;19" halign="center" valign="center" backgroundColor="#0369a1" foregroundColor="#ffffff" />
                </screen>
            """

        self.cfg = init_plugin_config()
        self.setTitle("%s v%s - Exclusive %s" % (PLUGIN_NAME, PLUGIN_VERSION, PLUGIN_AUTHOR))
        self["header"] = Label("%s v%s | PNG & 4K Video Studio by %s" % (PLUGIN_NAME, PLUGIN_VERSION, PLUGIN_AUTHOR))
        self["status"] = Label("")
        self["key_red"] = StaticText("Cancel")
        self["key_green"] = StaticText("Save")
        self["key_yellow"] = StaticText("Galleries / Rec")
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
                "yellow": self._open_actions_menu,
                "blue": self._check_update,
                "menu": self._capture_test,
            },
            -2,
        )

        self._build_entries()
        self._refresh_status()

    def _build_entries(self):
        cfg = self.cfg
        self.entry_storage = getConfigListEntry("PNG Storage Path (Press OK to Browse)", cfg.storage_root)
        self.entry_video_storage = getConfigListEntry("4K Video Storage Path (Press OK to Browse)", cfg.video_storage_root)
        self.list = [
            getConfigListEntry("--- PNG Screenshot Settings ---", cfg.enabled),
            getConfigListEntry("Screenshot Remote Button (Hotkey)", cfg.hotkey),
            getConfigListEntry("Screenshot Require Long Key Press", cfg.long_press),
            getConfigListEntry("PNG Capture Mode (All / OSD / Video)", cfg.capture_mode),
            getConfigListEntry("PNG Output Resolution", cfg.resolution),
            self.entry_storage,
            getConfigListEntry("Custom Screenshots Folder Name", cfg.folder_name),
            getConfigListEntry("Screenshot Filename Prefix", cfg.filename_prefix),
            getConfigListEntry("Include Channel Name in PNG Filename", cfg.include_channel),
            getConfigListEntry("--- True 4K Video Recording ---", cfg.video_enabled),
            getConfigListEntry("Video Record Toggle Button (Hotkey)", cfg.video_hotkey),
            getConfigListEntry("Video Button Require Long Key Press", cfg.video_long_press),
            getConfigListEntry("Video Stream Mode (True 4K Native TS)", cfg.video_mode),
            getConfigListEntry("Show Small REC Indicator Overlay", cfg.show_rec_indicator),
            self.entry_video_storage,
            getConfigListEntry("Video Recordings Folder Name", cfg.video_folder_name),
            getConfigListEntry("Video Filename Prefix", cfg.video_prefix),
            getConfigListEntry("Include Channel Name in Video Filename", cfg.video_include_channel),
            getConfigListEntry("Max Recording Duration (Minutes)", cfg.video_max_duration),
            getConfigListEntry("Min Free Storage Required (MB)", cfg.video_min_free_mb),
            getConfigListEntry("--- System & Updates ---", cfg.auto_update),
            getConfigListEntry("OSD Notification Duration (Seconds)", cfg.notify_timeout),
        ]
        self["config"].list = self.list
        self["config"].l.setList(self.list)

    def _refresh_status(self):
        shot_dir = get_screenshot_directory()
        vid_dir = get_video_directory()
        free_mb = get_free_space_mb(self.cfg.video_storage_root.value)
        free_txt = ("%d MB free" % free_mb) if free_mb >= 0 else "Unmounted"
        rec_txt = "RECORDING ACTIVE" if video_recorder.is_recording() else "Idle"
        self["status"].setText(
            "PNG: %s | Video: %s (%s)\nStatus: %s | Yellow: Galleries / 4K Rec | MENU: Test PNG"
            % (shot_dir, vid_dir, free_txt, rec_txt)
        )

    def _on_ok_pressed(self):
        current = self["config"].getCurrent()
        if current == self.entry_storage and LocationBox is not None:
            self.session.openWithCallback(
                lambda path: self._on_location_selected("storage_root", path),
                LocationBox,
                text="Select storage mount for PNG screenshots:",
                currDir=self.cfg.storage_root.value or "/media/hdd",
            )
        elif current == self.entry_video_storage and LocationBox is not None:
            self.session.openWithCallback(
                lambda path: self._on_location_selected("video_storage_root", path),
                LocationBox,
                text="Select USB/HDD storage mount for 4K video recordings:",
                currDir=self.cfg.video_storage_root.value or "/media/hdd",
            )
        else:
            self._save()

    def _on_location_selected(self, field_name, chosen_path):
        if chosen_path:
            getattr(self.cfg, field_name).value = chosen_path.rstrip("/") or "/media/hdd"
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
            "Settings saved!\nPNG: %s\nVideo 4K: %s" % (get_screenshot_directory(), get_video_directory()),
            MessageBox.TYPE_INFO,
            timeout=3,
        )

    def _cancel(self):
        for item in self["config"].list:
            item[1].cancel()
        self.close()

    def _open_actions_menu(self):
        rec_label = "Stop 4K Video Recording" if video_recorder.is_recording() else "Start True 4K Video Recording"
        choices = [
            ("Open PNG Screenshots Gallery", "png_gallery"),
            ("Open 4K Video Recordings Gallery", "vid_gallery"),
            (rec_label, "toggle_rec"),
            ("Show / Hide Small REC Indicator", "toggle_ind"),
            ("Capture PNG Screenshot Now", "capture_png"),
        ]
        self.session.openWithCallback(
            self._on_action_selected,
            ChoiceBox,
            title="%s Quick Actions" % PLUGIN_NAME,
            list=choices,
        )

    def _on_action_selected(self, choice):
        if not choice:
            return
        action = choice[1]
        if action == "png_gallery":
            self.session.open(MizouFileBrowserScreen)
        elif action == "vid_gallery":
            self.session.open(MizouVideoBrowserScreen)
        elif action == "toggle_rec":
            video_recorder.set_session(self.session)
            video_recorder.toggle_recording()
            self._refresh_status()
        elif action == "toggle_ind":
            video_recorder.set_session(self.session)
            video_recorder.toggle_indicator()
        elif action == "capture_png":
            self._capture_test()

    def _check_update(self):
        auto_updater.check_for_updates(session=self.session, silent=False)

    def _capture_test(self):
        screenshot_manager.set_session(self.session)
        screenshot_manager.capture()
