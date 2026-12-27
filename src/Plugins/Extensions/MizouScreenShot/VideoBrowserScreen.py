# -*- coding: utf-8 -*-
"""
Internal 4K Video Recordings Gallery & Player Manager for MizouScreenShot.
Allows previewing/playing, deleting, and renaming recorded .ts/.mp4/.mkv videos.
Author: mizouh1984
"""

from __future__ import print_function
import os
import time
from enigma import getDesktop, eServiceReference
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Sources.StaticText import StaticText

try:
    from Screens.InfoBar import MoviePlayer
except ImportError:
    MoviePlayer = None

from . import get_video_directory, PLUGIN_NAME, PLUGIN_AUTHOR
from .compat import get_free_space_mb
from .VideoRecorder import video_recorder

VIDEO_EXTENSIONS = (".ts", ".mp4", ".mkv", ".m2ts")
SIDECAR_EXTENSIONS = (".meta", ".cuts", ".ap", ".sc", ".eit")


def _is_fhd():
    return getDesktop(0).size().width() >= 1920


def _format_size(num_bytes):
    mb = num_bytes / (1024.0 * 1024.0)
    if mb >= 1024.0:
        return "%.2f GB" % (mb / 1024.0)
    return "%.1f MB" % mb


class MizouVideoBrowserScreen(Screen):
    """Browse, preview/play, rename, and delete recorded 4K videos."""

    def __init__(self, session):
        Screen.__init__(self, session)
        fhd = _is_fhd()
        if fhd:
            self.skin = """
                <screen name="MizouVideoBrowserScreen" position="center,center" size="1480,820" title="Mizou 4K Video Gallery - mizouh1984" backgroundColor="#0f172a">
                    <widget name="folder_label" position="30,20" size="1420,40" font="Regular;26" foregroundColor="#38bdf8" backgroundColor="#0f172a" transparent="1" />
                    <widget name="videolist" position="30,75" size="820,620" font="Regular;24" itemHeight="46" scrollbarMode="showOnDemand" backgroundColor="#1e293b" foregroundColor="#f8fafc" />
                    <widget name="details" position="880,75" size="570,620" font="Regular;24" foregroundColor="#cbd5e1" backgroundColor="#1e293b" valign="top" />
                    <widget source="key_red" render="Label" position="30,735" size="320,50" font="Regular;24" halign="center" valign="center" backgroundColor="#b91c1c" foregroundColor="#ffffff" />
                    <widget source="key_green" render="Label" position="395,735" size="320,50" font="Regular;24" halign="center" valign="center" backgroundColor="#15803d" foregroundColor="#ffffff" />
                    <widget source="key_yellow" render="Label" position="760,735" size="320,50" font="Regular;24" halign="center" valign="center" backgroundColor="#a16207" foregroundColor="#ffffff" />
                    <widget source="key_blue" render="Label" position="1125,735" size="320,50" font="Regular;24" halign="center" valign="center" backgroundColor="#0369a1" foregroundColor="#ffffff" />
                </screen>
            """
        else:
            self.skin = """
                <screen name="MizouVideoBrowserScreen" position="center,center" size="1080,600" title="Mizou 4K Video Gallery - mizouh1984" backgroundColor="#0f172a">
                    <widget name="folder_label" position="20,15" size="1040,30" font="Regular;20" foregroundColor="#38bdf8" backgroundColor="#0f172a" transparent="1" />
                    <widget name="videolist" position="20,55" size="600,440" font="Regular;18" itemHeight="34" scrollbarMode="showOnDemand" backgroundColor="#1e293b" foregroundColor="#f8fafc" />
                    <widget name="details" position="640,55" size="420,440" font="Regular;18" foregroundColor="#cbd5e1" backgroundColor="#1e293b" valign="top" />
                    <widget source="key_red" render="Label" position="20,525" size="240,42" font="Regular;19" halign="center" valign="center" backgroundColor="#b91c1c" foregroundColor="#ffffff" />
                    <widget source="key_green" render="Label" position="285,525" size="240,42" font="Regular;19" halign="center" valign="center" backgroundColor="#15803d" foregroundColor="#ffffff" />
                    <widget source="key_yellow" render="Label" position="550,525" size="240,42" font="Regular;19" halign="center" valign="center" backgroundColor="#a16207" foregroundColor="#ffffff" />
                    <widget source="key_blue" render="Label" position="815,525" size="240,42" font="Regular;19" halign="center" valign="center" backgroundColor="#0369a1" foregroundColor="#ffffff" />
                </screen>
            """

        self.setTitle("%s 4K Video Gallery - %s" % (PLUGIN_NAME, PLUGIN_AUTHOR))
        self.folder = get_video_directory()
        self.videos = []
        self["folder_label"] = Label("Folder: %s" % self.folder)
        self["videolist"] = MenuList([])
        self["details"] = Label("Select a video recording to inspect or play.")
        self["key_red"] = StaticText("Delete")
        self["key_green"] = StaticText("Start/Stop Rec")
        self["key_yellow"] = StaticText("Rename")
        self["key_blue"] = StaticText("Play / Preview")

        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "DirectionActions"],
            {
                "ok": self._play_selected,
                "cancel": self.close,
                "red": self._confirm_delete,
                "green": self._toggle_record,
                "yellow": self._rename_selected,
                "blue": self._play_selected,
                "up": self._move_up,
                "down": self._move_down,
            },
            -1,
        )

        self.onLayoutFinish.append(self.refresh_list)
        self.onClose.append(self._cleanup)
        video_recorder.add_status_callback(self._on_rec_status)

    def _cleanup(self):
        video_recorder.remove_status_callback(self._on_rec_status)

    def _on_rec_status(self, recording, path):
        self["key_green"].setText("Stop Rec" if recording else "Start Rec")
        self.refresh_list()

    def refresh_list(self):
        self.folder = get_video_directory()
        free_mb = get_free_space_mb(self.folder)
        free_txt = ("%d MB free" % free_mb) if free_mb >= 0 else "Unmounted"
        self["folder_label"].setText("Videos: %s (%s)" % (self.folder, free_txt))
        self["key_green"].setText("Stop Rec" if video_recorder.is_recording() else "Start Rec")

        entries = []
        if os.path.isdir(self.folder):
            for name in os.listdir(self.folder):
                if name.lower().endswith(VIDEO_EXTENSIONS):
                    full = os.path.join(self.folder, name)
                    try:
                        mtime = os.path.getmtime(full)
                        size = os.path.getsize(full)
                        entries.append((mtime, name, full, size))
                    except Exception:
                        pass
        entries.sort(key=lambda item: item[0], reverse=True)
        self.videos = entries
        if entries:
            self["videolist"].setList(["%s  (%s)" % (item[1], _format_size(item[3])) for item in entries])
            self._update_selection()
        else:
            self["videolist"].setList(["(No video recordings found yet)"])
            self["details"].setText(
                "No recordings in:\n%s\n\nPress Green or your configured Video Hotkey to start True 4K TS recording."
                % self.folder
            )

    def _get_selected(self):
        if not self.videos:
            return None
        idx = self["videolist"].getSelectedIndex()
        if 0 <= idx < len(self.videos):
            return self.videos[idx]
        return None

    def _move_up(self):
        self["videolist"].up()
        self._update_selection()

    def _move_down(self):
        self["videolist"].down()
        self._update_selection()

    def _update_selection(self):
        item = self._get_selected()
        if not item:
            return
        mtime, name, full, size = item
        date_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mtime))
        ext = os.path.splitext(name)[1].upper().lstrip(".")
        self["details"].setText(
            "File:\n%s\n\nFormat: %s (Native Lossless)\nSize: %s\nRecorded: %s\n\nPath:\n%s\n\nPress OK / Blue to Play."
            % (name, ext, _format_size(size), date_str, full)
        )

    def _toggle_record(self):
        video_recorder.set_session(self.session)
        video_recorder.toggle_recording()
        self.refresh_list()

    def _play_selected(self):
        item = self._get_selected()
        if not item:
            return
        if MoviePlayer is None:
            self.session.open(MessageBox, "MoviePlayer is not available on this Enigma2 image.", MessageBox.TYPE_ERROR)
            return
        try:
            sref = eServiceReference(4097, 0, item[2])
            sref.setName(item[1])
            self.session.open(MoviePlayer, sref)
        except Exception as exc:
            self.session.open(MessageBox, "Could not play video:\n%s" % exc, MessageBox.TYPE_ERROR)

    def _confirm_delete(self):
        item = self._get_selected()
        if not item:
            return
        self.session.openWithCallback(
            lambda confirmed: self._do_delete(confirmed, item[2]),
            MessageBox,
            "Delete video recording '%s'?" % item[1],
            MessageBox.TYPE_YESNO,
        )

    def _do_delete(self, confirmed, path):
        if not confirmed:
            return
        try:
            if os.path.exists(path):
                os.remove(path)
            base_no_ext = os.path.splitext(path)[0]
            for ext in SIDECAR_EXTENSIONS:
                for candidate in (path + ext, base_no_ext + ext):
                    if os.path.exists(candidate):
                        os.remove(candidate)
        except Exception as exc:
            self.session.open(MessageBox, "Delete failed: %s" % exc, MessageBox.TYPE_ERROR)
        self.refresh_list()

    def _rename_selected(self):
        item = self._get_selected()
        if not item:
            return
        base, ext = os.path.splitext(item[1])
        self.session.openWithCallback(
            lambda new_name: self._do_rename(item[2], new_name, ext or ".ts"),
            VirtualKeyBoard,
            title="Enter new video filename (without extension):",
            text=base,
        )

    def _do_rename(self, old_path, new_name, default_ext):
        if not new_name:
            return
        clean = os.path.basename(new_name).strip()
        if not clean:
            return
        if not clean.lower().endswith(VIDEO_EXTENSIONS):
            clean += default_ext
        new_path = os.path.join(os.path.dirname(old_path), clean)
        try:
            os.rename(old_path, new_path)
        except Exception as exc:
            self.session.open(MessageBox, "Rename failed: %s" % exc, MessageBox.TYPE_ERROR)
        self.refresh_list()
