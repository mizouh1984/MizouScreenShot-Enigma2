# -*- coding: utf-8 -*-
"""
MizouScreenShot Enigma2 Entry Point
PNG Screenshots + True 4K Video Recording Studio for mizouh1984.
"""

from __future__ import print_function
from Plugins.Plugin import PluginDescriptor
from enigma import eTimer

from . import init_plugin_config, PLUGIN_NAME, PLUGIN_VERSION, PLUGIN_AUTHOR
from .compat import connect_timer
from .ScreenshotManager import screenshot_manager
from .VideoRecorder import video_recorder
from .KeymapHook import hotkey_controller
from .SettingsScreen import MizouConfigScreen
from .BrowserScreen import MizouFileBrowserScreen
from .VideoBrowserScreen import MizouVideoBrowserScreen
from .AutoUpdater import auto_updater

_startup_timer = None
_startup_conn = None


def _on_session_start(reason, **kwargs):
    global _startup_timer, _startup_conn
    if reason == 0 and "session" in kwargs:
        session = kwargs["session"]
        screenshot_manager.set_session(session)
        video_recorder.set_session(session)
        hotkey_controller.install()
        cfg = init_plugin_config()
        if cfg.auto_update.value:
            _startup_timer = eTimer()
            _startup_conn = connect_timer(
                _startup_timer,
                lambda: auto_updater.check_for_updates_async(),
            )
            _startup_timer.start(15000, True)


def _open_settings(session, **kwargs):
    screenshot_manager.set_session(session)
    video_recorder.set_session(session)
    session.open(MizouConfigScreen)


def _open_gallery(session, **kwargs):
    screenshot_manager.set_session(session)
    session.open(MizouFileBrowserScreen)


def _open_video_gallery(session, **kwargs):
    video_recorder.set_session(session)
    session.open(MizouVideoBrowserScreen)


def _quick_capture(session, **kwargs):
    screenshot_manager.set_session(session)
    screenshot_manager.capture()


def _toggle_video_record(session, **kwargs):
    video_recorder.set_session(session)
    video_recorder.toggle_recording()


def _toggle_rec_indicator(session, **kwargs):
    video_recorder.set_session(session)
    video_recorder.toggle_indicator()


def Plugins(**kwargs):
    return [
        PluginDescriptor(
            where=[PluginDescriptor.WHERE_SESSIONSTART],
            fnc=_on_session_start,
        ),
        PluginDescriptor(
            name="%s (Settings)" % PLUGIN_NAME,
            description="PNG & 4K Video Studio v%s by %s" % (PLUGIN_VERSION, PLUGIN_AUTHOR),
            where=[PluginDescriptor.WHERE_PLUGINMENU],
            icon="plugin.png",
            fnc=_open_settings,
        ),
        PluginDescriptor(
            name="%s: Capture PNG Now" % PLUGIN_NAME,
            description="Take high-quality PNG screenshot immediately",
            where=[PluginDescriptor.WHERE_EXTENSIONSMENU],
            fnc=_quick_capture,
        ),
        PluginDescriptor(
            name="%s: View Screenshots" % PLUGIN_NAME,
            description="Open PNG screenshot gallery & file manager",
            where=[PluginDescriptor.WHERE_EXTENSIONSMENU],
            fnc=_open_gallery,
        ),
        PluginDescriptor(
            name="%s: Start / Stop 4K Recording" % PLUGIN_NAME,
            description="Toggle True 4K native TS video recording",
            where=[PluginDescriptor.WHERE_EXTENSIONSMENU],
            fnc=_toggle_video_record,
        ),
        PluginDescriptor(
            name="%s: Video Recordings Gallery" % PLUGIN_NAME,
            description="Preview, play, rename & delete recorded videos",
            where=[PluginDescriptor.WHERE_EXTENSIONSMENU],
            fnc=_open_video_gallery,
        ),
        PluginDescriptor(
            name="%s: Show / Hide REC Indicator" % PLUGIN_NAME,
            description="Toggle small floating recording indicator",
            where=[PluginDescriptor.WHERE_EXTENSIONSMENU],
            fnc=_toggle_rec_indicator,
        ),
    ]
