# -*- coding: utf-8 -*-
"""
Built-in PNG Screenshot Gallery & File Manager for MizouScreenShot.
Screenshots are also directly visible in the receiver's native File Browser.
Author: mizouh1984
"""

from __future__ import print_function
import os
import time
from enigma import ePicLoad, getDesktop
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from Components.Sources.StaticText import StaticText

from . import get_screenshot_directory, PLUGIN_NAME, PLUGIN_AUTHOR
from .compat import connect_picload, get_framebuffer_scale
from .ScreenshotManager import screenshot_manager


def _is_fhd():
    return getDesktop(0).size().width() >= 1920


class MizouFullscreenPreview(Screen):
    """Fullscreen PNG screenshot viewer."""

    skin = """
        <screen name="MizouFullscreenPreview" position="0,0" size="1920,1080" flags="wfNoBorder" backgroundColor="#000000">
            <widget name="picture" position="0,0" size="1920,1080" zPosition="1" alphatest="on" />
            <widget name="caption" position="40,990" size="1840,56" zPosition="2" font="Regular;28" halign="center" valign="center" foregroundColor="#ffffff" backgroundColor="#80000000" transparent="0" />
        </screen>
    """

    def __init__(self, session, image_path):
        Screen.__init__(self, session)
        w = getDesktop(0).size().width()
        h = getDesktop(0).size().height()
        self.skin = (
            '<screen name="MizouFullscreenPreview" position="0,0" size="%d,%d" flags="wfNoBorder" backgroundColor="#000000">'
            '<widget name="picture" position="0,0" size="%d,%d" zPosition="1" />'
            '<widget name="caption" position="20,%d" size="%d,44" zPosition="2" font="Regular;24" halign="center" valign="center" foregroundColor="#ffffff" backgroundColor="#80000000" />'
            "</screen>"
        ) % (w, h, w, h, h - 60, w - 40)
        self.image_path = image_path
        self["picture"] = Pixmap()
        self["caption"] = Label(os.path.basename(image_path))
        self["actions"] = ActionMap(
            ["OkCancelActions"],
            {"ok": self.close, "cancel": self.close},
            -1,
        )
        self.picload = ePicLoad()
        self._pic_conn = connect_picload(self.picload, self._decode_done)
        self.onLayoutFinish.append(self._load_image)

    def _load_image(self):
        try:
            sc = get_framebuffer_scale()
            w = getDesktop(0).size().width()
            h = getDesktop(0).size().height()
            self.picload.setPara((w, h, sc[0], sc[1], False, 1, "#00000000"))
            self.picload.startDecode(self.image_path)
        except Exception:
            pass

    def _decode_done(self, picInfo=None):
        ptr = self.picload.getData()
        if ptr is not None and self["picture"].instance:
            self["picture"].instance.setPixmap(ptr)


class MizouFileBrowserScreen(Screen):
    """Browse, preview, rename, and delete captured PNG screenshots."""

    def __init__(self, session):
        Screen.__init__(self, session)
        fhd = _is_fhd()
        if fhd:
            self.skin = """
                <screen name="MizouFileBrowserScreen" position="center,center" size="1480,820" title="MizouScreenShot Gallery - mizouh1984" backgroundColor="#111827">
                    <widget name="folder_label" position="30,20" size="1420,40" font="Regular;26" foregroundColor="#38bdf8" backgroundColor="#111827" transparent="1" />
                    <widget name="filelist" position="30,75" size="680,620" font="Regular;24" itemHeight="44" scrollbarMode="showOnDemand" backgroundColor="#1e293b" foregroundColor="#f8fafc" />
                    <widget name="preview" position="740,75" size="710,400" backgroundColor="#0f172a" />
                    <widget name="details" position="740,495" size="710,200" font="Regular;22" foregroundColor="#cbd5e1" backgroundColor="#1e293b" valign="top" />
                    <widget source="key_red" render="Label" position="30,735" size="320,50" font="Regular;24" halign="center" valign="center" backgroundColor="#b91c1c" foregroundColor="#ffffff" />
                    <widget source="key_green" render="Label" position="395,735" size="320,50" font="Regular;24" halign="center" valign="center" backgroundColor="#15803d" foregroundColor="#ffffff" />
                    <widget source="key_yellow" render="Label" position="760,735" size="320,50" font="Regular;24" halign="center" valign="center" backgroundColor="#a16207" foregroundColor="#ffffff" />
                    <widget source="key_blue" render="Label" position="1125,735" size="320,50" font="Regular;24" halign="center" valign="center" backgroundColor="#0369a1" foregroundColor="#ffffff" />
                </screen>
            """
        else:
            self.skin = """
                <screen name="MizouFileBrowserScreen" position="center,center" size="1080,600" title="MizouScreenShot Gallery - mizouh1984" backgroundColor="#111827">
                    <widget name="folder_label" position="20,15" size="1040,30" font="Regular;20" foregroundColor="#38bdf8" backgroundColor="#111827" transparent="1" />
                    <widget name="filelist" position="20,55" size="490,440" font="Regular;18" itemHeight="32" scrollbarMode="showOnDemand" backgroundColor="#1e293b" foregroundColor="#f8fafc" />
                    <widget name="preview" position="530,55" size="530,300" backgroundColor="#0f172a" />
                    <widget name="details" position="530,365" size="530,130" font="Regular;17" foregroundColor="#cbd5e1" backgroundColor="#1e293b" valign="top" />
                    <widget source="key_red" render="Label" position="20,525" size="240,42" font="Regular;19" halign="center" valign="center" backgroundColor="#b91c1c" foregroundColor="#ffffff" />
                    <widget source="key_green" render="Label" position="285,525" size="240,42" font="Regular;19" halign="center" valign="center" backgroundColor="#15803d" foregroundColor="#ffffff" />
                    <widget source="key_yellow" render="Label" position="550,525" size="240,42" font="Regular;19" halign="center" valign="center" backgroundColor="#a16207" foregroundColor="#ffffff" />
                    <widget source="key_blue" render="Label" position="815,525" size="240,42" font="Regular;19" halign="center" valign="center" backgroundColor="#0369a1" foregroundColor="#ffffff" />
                </screen>
            """

        self.setTitle("%s Gallery - %s" % (PLUGIN_NAME, PLUGIN_AUTHOR))
        self.folder = get_screenshot_directory()
        self.files = []
        self["folder_label"] = Label("Folder: %s" % self.folder)
        self["filelist"] = MenuList([])
        self["preview"] = Pixmap()
        self["details"] = Label("Select a PNG file to inspect details.")
        self["key_red"] = StaticText("Delete")
        self["key_green"] = StaticText("Capture Now")
        self["key_yellow"] = StaticText("Rename")
        self["key_blue"] = StaticText("Fullscreen")

        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "DirectionActions"],
            {
                "ok": self._open_fullscreen,
                "cancel": self.close,
                "red": self._confirm_delete,
                "green": self._capture_now,
                "yellow": self._rename_selected,
                "blue": self._open_fullscreen,
                "up": self._move_up,
                "down": self._move_down,
            },
            -1,
        )

        self.picload = ePicLoad()
        self._pic_conn = connect_picload(self.picload, self._on_thumb_decoded)
        self.onLayoutFinish.append(self.refresh_list)

    def refresh_list(self):
        self.folder = get_screenshot_directory()
        self["folder_label"].setText("Folder: %s" % self.folder)
        entries = []
        if os.path.isdir(self.folder):
            for name in os.listdir(self.folder):
                if name.lower().endswith(".png"):
                    full = os.path.join(self.folder, name)
                    try:
                        mtime = os.path.getmtime(full)
                        size = os.path.getsize(full)
                        entries.append((mtime, name, full, size))
                    except Exception:
                        pass
        entries.sort(key=lambda item: item[0], reverse=True)
        self.files = entries
        if entries:
            self["filelist"].setList([item[1] for item in entries])
            self._update_selection()
        else:
            self["filelist"].setList(["(No PNG screenshots found yet)"])
            self["details"].setText("Directory is empty.\nPress Green to capture a PNG screenshot.")

    def _get_selected(self):
        if not self.files:
            return None
        idx = self["filelist"].getSelectedIndex()
        if 0 <= idx < len(self.files):
            return self.files[idx]
        return None

    def _move_up(self):
        self["filelist"].up()
        self._update_selection()

    def _move_down(self):
        self["filelist"].down()
        self._update_selection()

    def _update_selection(self):
        item = self._get_selected()
        if not item:
            return
        mtime, name, full, size = item
        date_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mtime))
        self["details"].setText(
            "File: %s\nSize: %.1f KB\nCaptured: %s\nPath: %s"
            % (name, size / 1024.0, date_str, full)
        )
        try:
            sc = get_framebuffer_scale()
            pw = self["preview"].instance.size().width()
            ph = self["preview"].instance.size().height()
            self.picload.setPara((pw, ph, sc[0], sc[1], False, 1, "#00000000"))
            self.picload.startDecode(full)
        except Exception:
            pass

    def _on_thumb_decoded(self, picInfo=None):
        ptr = self.picload.getData()
        if ptr is not None and self["preview"].instance:
            self["preview"].instance.setPixmap(ptr)

    def _open_fullscreen(self):
        item = self._get_selected()
        if item:
            self.session.open(MizouFullscreenPreview, item[2])

    def _capture_now(self):
        screenshot_manager.set_session(self.session)
        screenshot_manager.capture(lambda ok, path: self.refresh_list())

    def _confirm_delete(self):
        item = self._get_selected()
        if not item:
            return
        self.session.openWithCallback(
            lambda confirmed: self._do_delete(confirmed, item[2]),
            MessageBox,
            "Delete screenshot '%s'?" % item[1],
            MessageBox.TYPE_YESNO,
        )

    def _do_delete(self, confirmed, path):
        if confirmed and os.path.exists(path):
            try:
                os.remove(path)
            except Exception as exc:
                self.session.open(MessageBox, "Delete failed: %s" % exc, MessageBox.TYPE_ERROR)
        self.refresh_list()

    def _rename_selected(self):
        item = self._get_selected()
        if not item:
            return
        base = os.path.splitext(item[1])[0]
        self.session.openWithCallback(
            lambda new_name: self._do_rename(item[2], new_name),
            VirtualKeyBoard,
            title="Enter new PNG filename (without .png):",
            text=base,
        )

    def _do_rename(self, old_path, new_name):
        if not new_name:
            return
        clean = os.path.basename(new_name).strip()
        if not clean:
            return
        if not clean.lower().endswith(".png"):
            clean += ".png"
        new_path = os.path.join(os.path.dirname(old_path), clean)
        try:
            os.rename(old_path, new_path)
        except Exception as exc:
            self.session.open(MessageBox, "Rename failed: %s" % exc, MessageBox.TYPE_ERROR)
        self.refresh_list()
