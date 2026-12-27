# -*- coding: utf-8 -*-
"""
True 4K Native MPEG-TS Video Recording Engine for MizouScreenShot.
Records original lossless broadcast stream (up to 4K UHD HEVC/H.265 50/60fps)
directly to USB/HDD with storage checks, max duration limit, and hideable REC indicator.
Author: mizouh1984
"""

from __future__ import print_function
import os
import time
from enigma import eTimer, eServiceCenter, eConsoleAppContainer, getDesktop
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.Label import Label
from Tools import Notifications

from . import init_plugin_config, get_video_directory, PLUGIN_NAME
from .compat import (
    makedirs_p,
    sanitize_filename,
    get_free_space_mb,
    connect_timer,
    connect_app_closed,
    shell_quote,
)


def format_duration(seconds):
    sec = max(0, int(seconds))
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    return "%02d:%02d:%02d" % (h, m, s)


class MizouRecIndicator(Screen):
    """Small, hideable floating OSD indicator shown while 4K recording is active."""

    def __init__(self, session):
        Screen.__init__(self, session)
        fhd = getDesktop(0).size().width() >= 1920
        if fhd:
            self.skin = """
                <screen name="MizouRecIndicator" position="48,40" size="250,48" zPosition="12" flags="wfNoBorder" backgroundColor="#cc0f172a">
                    <widget name="dot" position="12,11" size="22,26" font="Regular;22" foregroundColor="#ef4444" backgroundColor="#cc0f172a" halign="center" valign="center" transparent="1" />
                    <widget name="text" position="38,8" size="200,32" font="Regular;22" foregroundColor="#f8fafc" backgroundColor="#cc0f172a" halign="left" valign="center" transparent="1" />
                </screen>
            """
        else:
            self.skin = """
                <screen name="MizouRecIndicator" position="30,24" size="190,36" zPosition="12" flags="wfNoBorder" backgroundColor="#cc0f172a">
                    <widget name="dot" position="8,6" size="18,24" font="Regular;18" foregroundColor="#ef4444" backgroundColor="#cc0f172a" halign="center" valign="center" transparent="1" />
                    <widget name="text" position="28,6" size="154,24" font="Regular;17" foregroundColor="#f8fafc" backgroundColor="#cc0f172a" halign="left" valign="center" transparent="1" />
                </screen>
            """
        self["dot"] = Label("●")
        self["text"] = Label("REC 00:00:00")

    def update_label(self, elapsed_sec, is_4k=True):
        tag = " 4K" if is_4k else ""
        self["text"].setText("REC%s %s" % (tag, format_duration(elapsed_sec)))
        blink_color = "#ef4444" if (elapsed_sec % 2 == 0) else "#7f1d1d"
        try:
            self["dot"].setForegroundColorNum(0xEF4444 if (elapsed_sec % 2 == 0) else 0x7F1D1D)
        except Exception:
            pass
        self["dot"].setText("●" if (elapsed_sec % 2 == 0) else "○")
        _ = blink_color


class MizouVideoRecorder(object):
    """Manages true 4K native TS recording via Enigma2 tuner recordService or stream fallback."""

    def __init__(self, session=None):
        self.session = session
        self._recording = False
        self._record_service = None
        self._fallback_container = None
        self._fallback_conn = None
        self._current_path = None
        self._current_channel = ""
        self._is_4k_channel = False
        self._start_time = 0
        self._tick_timer = None
        self._tick_conn = None
        self._indicator = None
        self._indicator_visible = True
        self._status_callbacks = []

    def set_session(self, session):
        self.session = session
        cfg = init_plugin_config()
        self._indicator_visible = bool(cfg.show_rec_indicator.value)

    def add_status_callback(self, cb):
        if cb not in self._status_callbacks:
            self._status_callbacks.append(cb)

    def remove_status_callback(self, cb):
        if cb in self._status_callbacks:
            self._status_callbacks.remove(cb)

    def _emit_status(self):
        for cb in list(self._status_callbacks):
            try:
                cb(self._recording, self._current_path)
            except Exception:
                pass

    def is_recording(self):
        return self._recording

    def get_current_path(self):
        return self._current_path

    def get_elapsed_seconds(self):
        if not self._recording:
            return 0
        return max(0, int(time.time() - self._start_time))

    def _get_service_info(self):
        if not self.session:
            return None, "LiveChannel", False
        try:
            ref = self.session.nav.getCurrentlyPlayingServiceReference()
            if not ref:
                return None, "LiveChannel", False
            info = eServiceCenter.getInstance().info(ref)
            name = info.getName(ref) if info else "LiveChannel"
            is_4k = ("4K" in name.upper()) or ("UHD" in name.upper())
            try:
                service = self.session.nav.getCurrentService()
                if service:
                    sinfo = service.info()
                    if sinfo:
                        from enigma import iServiceInformation
                        w = sinfo.getInfo(iServiceInformation.sVideoWidth)
                        if w and w >= 3000:
                            is_4k = True
            except Exception:
                pass
            return ref, sanitize_filename(name) or "LiveChannel", is_4k
        except Exception as exc:
            print("[%s] Service lookup warning: %s" % (PLUGIN_NAME, exc))
            return None, "LiveChannel", False

    def _resolve_video_directory(self, min_free_mb):
        target_dir = get_video_directory()
        try:
            makedirs_p(target_dir)
            probe = os.path.join(target_dir, ".mizou_vid_write_test")
            with open(probe, "w") as fh:
                fh.write("ok")
            os.remove(probe)
        except Exception as exc:
            return None, "Storage path unavailable (%s): %s" % (target_dir, exc)

        free_mb = get_free_space_mb(target_dir)
        if 0 <= free_mb < min_free_mb:
            return None, (
                "Insufficient free space on %s.\nAvailable: %d MB | Required minimum: %d MB."
                % (target_dir, free_mb, min_free_mb)
            )
        return target_dir, None

    def _build_filename(self, cfg, channel_name):
        ts = time.strftime("%Y-%m-%d_%H-%M-%S")
        prefix = sanitize_filename(cfg.video_prefix.value or "Mizou4K")
        parts = []
        if prefix:
            parts.append(prefix)
        if cfg.video_include_channel.value and channel_name:
            parts.append(channel_name)
        parts.append(ts)
        return "_".join(parts) + ".ts"

    def toggle_indicator(self, show=None):
        """Show or hide the small recording indicator overlay."""
        if show is None:
            self._indicator_visible = not self._indicator_visible
        else:
            self._indicator_visible = bool(show)

        if self._recording:
            if self._indicator_visible:
                self._show_indicator()
            else:
                self._hide_indicator()
        state_txt = "shown" if self._indicator_visible else "hidden"
        self._notify("REC Indicator %s." % state_txt, MessageBox.TYPE_INFO, 2)

    def _show_indicator(self):
        if not self.session or not self._indicator_visible:
            return
        try:
            if self._indicator is None:
                self._indicator = self.session.instantiateDialog(MizouRecIndicator)
            self._indicator.update_label(self.get_elapsed_seconds(), self._is_4k_channel)
            self._indicator.show()
        except Exception as exc:
            print("[%s] Indicator show skipped: %s" % (PLUGIN_NAME, exc))

    def _hide_indicator(self):
        try:
            if self._indicator is not None:
                self._indicator.hide()
        except Exception:
            pass

    def toggle_recording(self):
        """Start or stop true 4K TS recording on the active channel."""
        if self._recording:
            self.stop_recording(reason="Stopped by user.")
        else:
            self.start_recording()

    def start_recording(self):
        if self._recording:
            self._notify("Video recording is already active.", MessageBox.TYPE_INFO, 2)
            return False

        cfg = init_plugin_config()
        min_free = int(cfg.video_min_free_mb.value or 500)
        target_dir, err = self._resolve_video_directory(min_free)
        if err:
            self._notify(err, MessageBox.TYPE_ERROR, 6)
            return False

        ref, channel_name, is_4k = self._get_service_info()
        if not ref:
            self._notify("No active TV channel to record.", MessageBox.TYPE_ERROR, 4)
            return False

        filename = self._build_filename(cfg, channel_name)
        output_path = os.path.join(target_dir, filename)
        self._current_path = output_path
        self._current_channel = channel_name
        self._is_4k_channel = is_4k or (cfg.video_mode.value == "uhd_4k_priority")

        # Primary engine: native Enigma2 lossless MPEG-TS tuner recording (True 4K UHD)
        started = self._start_native_record_service(ref, output_path, channel_name)
        if not started:
            # Fallback engine: local Enigma2 OpenWebif stream capture
            started = self._start_stream_fallback(ref, output_path)

        if not started:
            self._current_path = None
            self._notify("Could not start recording on this tuner/channel.", MessageBox.TYPE_ERROR, 5)
            return False

        self._recording = True
        self._start_time = time.time()
        self._indicator_visible = bool(cfg.show_rec_indicator.value)
        if self._indicator_visible:
            self._show_indicator()

        self._tick_timer = eTimer()
        self._tick_conn = connect_timer(self._tick_timer, self._on_tick)
        self._tick_timer.start(1000, False)

        free_mb = get_free_space_mb(target_dir)
        max_min = int(cfg.video_max_duration.value or 60)
        self._notify(
            "4K TS Recording Started\n%s\nMax: %d min | Free: %d MB"
            % (filename, max_min, free_mb if free_mb >= 0 else 0),
            MessageBox.TYPE_INFO,
            int(cfg.notify_timeout.value or 4),
        )
        self._emit_status()
        return True

    def _start_native_record_service(self, ref, output_path, channel_name):
        try:
            rec_srv = self.session.nav.recordService(ref)
            if not rec_srv:
                return False
            now = int(time.time())
            cfg = init_plugin_config()
            end_time = now + int(cfg.video_max_duration.value or 60) * 60
            prep_res = -1
            try:
                prep_res = rec_srv.prepare(output_path, now, end_time, -1, channel_name, "", "")
            except TypeError:
                try:
                    prep_res = rec_srv.prepare(output_path)
                except Exception:
                    prep_res = -1
            if prep_res != 0:
                try:
                    self.session.nav.stopRecordService(rec_srv)
                except Exception:
                    pass
                return False
            start_res = rec_srv.start()
            if start_res != 0:
                try:
                    self.session.nav.stopRecordService(rec_srv)
                except Exception:
                    pass
                return False
            self._record_service = rec_srv
            return True
        except Exception as exc:
            print("[%s] Native recordService fallback triggered: %s" % (PLUGIN_NAME, exc))
            return False

    def _start_stream_fallback(self, ref, output_path):
        try:
            ref_str = ref.toString()
            if not ref_str:
                return False
            url = "http://127.0.0.1:8001/%s" % ref_str
            cmd = "wget -q -O %s %s || curl -s -o %s %s" % (
                shell_quote(output_path),
                shell_quote(url),
                shell_quote(output_path),
                shell_quote(url),
            )
            self._fallback_container = eConsoleAppContainer()
            self._fallback_conn = connect_app_closed(
                self._fallback_container,
                lambda retval: self._on_fallback_closed(retval),
            )
            self._fallback_container.execute(cmd)
            return True
        except Exception as exc:
            print("[%s] Stream fallback failed: %s" % (PLUGIN_NAME, exc))
            return False

    def _on_fallback_closed(self, retval):
        self._fallback_conn = None
        self._fallback_container = None
        if self._recording:
            self.stop_recording(reason="Stream ended (code %s)." % retval)

    def _on_tick(self):
        if not self._recording:
            return
        elapsed = self.get_elapsed_seconds()
        if self._indicator_visible and self._indicator is not None:
            try:
                self._indicator.update_label(elapsed, self._is_4k_channel)
            except Exception:
                pass

        cfg = init_plugin_config()
        max_sec = int(cfg.video_max_duration.value or 60) * 60
        if elapsed >= max_sec:
            self.stop_recording(reason="Maximum duration limit (%d min) reached." % int(cfg.video_max_duration.value or 60))
            return

        # Check storage space every 15 seconds while recording
        if elapsed > 0 and (elapsed % 15 == 0) and self._current_path:
            free_mb = get_free_space_mb(os.path.dirname(self._current_path))
            if 0 <= free_mb < 50:
                self.stop_recording(reason="Stopped safely: storage space critically low (%d MB)." % free_mb)

    def stop_recording(self, reason="Saved."):
        if not self._recording:
            return
        self._recording = False
        elapsed = max(0, int(time.time() - self._start_time))

        if self._tick_timer:
            try:
                self._tick_timer.stop()
            except Exception:
                pass
            self._tick_timer = None
            self._tick_conn = None

        self._hide_indicator()

        if self._record_service is not None:
            try:
                self._record_service.stop()
            except Exception:
                pass
            try:
                self.session.nav.stopRecordService(self._record_service)
            except Exception:
                pass
            self._record_service = None

        if self._fallback_container is not None:
            try:
                self._fallback_container.sendCtrlC()
            except Exception:
                pass
            self._fallback_container = None
            self._fallback_conn = None

        saved_path = self._current_path
        size_mb = 0.0
        if saved_path and os.path.isfile(saved_path):
            try:
                size_mb = os.path.getsize(saved_path) / (1024.0 * 1024.0)
            except Exception:
                pass

        cfg = init_plugin_config()
        msg = "Recording Finished (%s | %.1f MB)\n%s\n%s" % (
            format_duration(elapsed),
            size_mb,
            saved_path or "",
            reason,
        )
        self._notify(msg, MessageBox.TYPE_INFO, int(cfg.notify_timeout.value or 4) + 1)
        self._emit_status()

    def _notify(self, text, msg_type, timeout):
        try:
            Notifications.AddNotification(MessageBox, text, type=msg_type, timeout=timeout)
        except Exception:
            if self.session:
                self.session.open(MessageBox, text, type=msg_type, timeout=timeout)


video_recorder = MizouVideoRecorder()
