# -*- coding: utf-8 -*-
"""
Universal Python 2 / Python 3 and OE2.0 / DreamOS (OE2.5/2.6) compatibility layer.
Maintained exclusively by mizouh1984.
"""

from __future__ import print_function
import os
import sys
import ssl
import errno

PY2 = sys.version_info[0] == 2

if PY2:
    import urllib2 as url_request
    from urllib2 import URLError, HTTPError
else:
    import urllib.request as url_request
    from urllib.error import URLError, HTTPError


def is_dreamos():
    """Detect Dreambox OS (OE2.5 / OE2.6) environment."""
    try:
        from enigma import eMediaDatabase  # noqa: F401
        return True
    except ImportError:
        return os.path.exists("/usr/bin/dpkg") and os.path.exists("/etc/apt/sources.list")


def detect_package_format():
    """Return 'deb' on DreamOS / apt systems, otherwise 'ipk' on opkg images."""
    if os.path.exists("/usr/bin/dpkg") and os.path.exists("/usr/bin/apt-get"):
        return "deb"
    return "ipk"


def makedirs_p(path):
    """Python 2.7 & Python 3 safe recursive directory creation."""
    if not path:
        return
    try:
        os.makedirs(path)
    except OSError as exc:
        if exc.errno == errno.EEXIST and os.path.isdir(path):
            return
        raise


def ensure_text(value):
    """Convert bytes/unicode safely to str across Python 2 and Python 3."""
    if value is None:
        return ""
    if PY2:
        if isinstance(value, unicode):  # noqa: F821
            return value.encode("utf-8", "ignore")
        return str(value)
    if isinstance(value, bytes):
        return value.decode("utf-8", "ignore")
    return str(value)


def sanitize_filename(name):
    """Sanitize channel names and prefixes for FAT32, exFAT, NTFS, and ext4."""
    clean = ensure_text(name).strip()
    forbidden = '<>:"/\\|?*'
    out = []
    for ch in clean:
        if ch in forbidden or ord(ch) < 32:
            out.append("_")
        elif ch == " ":
            out.append("_")
        else:
            out.append(ch)
    result = "".join(out)
    while "__" in result:
        result = result.replace("__", "_")
    return result.strip("_")[:48]


def connect_timer(timer, callback):
    """Attach callback to eTimer on both OE-Alliance/OpenPLi and DreamOS."""
    if is_dreamos():
        conn = timer.timeout.connect(callback)
        return conn
    timer.callback.append(callback)
    return callback


def connect_app_closed(container, callback):
    """Attach appClosed handler to eConsoleAppContainer across all Enigma2 images."""
    if is_dreamos():
        return container.appClosed.connect(callback)
    container.appClosed.append(callback)
    return callback


def connect_picload(picload, callback):
    """Attach PictureData handler to ePicLoad across OE2.0 and DreamOS."""
    if is_dreamos():
        return picload.PictureData.connect(callback)
    picload.PictureData.get().append(callback)
    return callback


def detect_available_storages():
    """Scan mounted storage devices and return writable candidate paths."""
    candidates = [
        "/media/hdd",
        "/media/usb",
        "/media/usb1",
        "/media/sd",
        "/media/mmc",
        "/media/cf",
        "/media/net",
    ]
    found = []
    if os.path.exists("/proc/mounts"):
        try:
            with open("/proc/mounts", "r") as fh:
                for line in fh:
                    parts = line.split()
                    if len(parts) >= 2:
                        mnt = parts[1]
                        if mnt.startswith("/media/") and mnt not in found:
                            found.append(mnt)
        except Exception:
            pass
    for item in candidates:
        if os.path.ismount(item) and item not in found:
            found.append(item)
    if "/tmp" not in found:
        found.append("/tmp")
    return found


def get_free_space_mb(path):
    """Return available disk space in megabytes for target path."""
    target = path if os.path.exists(path) else os.path.dirname(path) or "/tmp"
    try:
        st = os.statvfs(target)
        return int((st.f_bavail * st.f_frsize) / (1024 * 1024))
    except Exception:
        return -1


def get_framebuffer_scale():
    """Return framebuffer aspect scale safely across all Enigma2 images."""
    try:
        from Components.AVSwitch import AVSwitch
        return AVSwitch().getFramebufferScale()
    except Exception:
        return (1, 1)


def shell_quote(value):
    """Safely quote arguments for /bin/sh -c across Python 2 and Python 3."""
    text = ensure_text(value)
    sq = chr(39)
    dq = chr(34)
    return sq + text.replace(sq, sq + dq + sq + dq + sq) + sq


def http_get_bytes(url, timeout=12):
    """Fetch remote URL safely with User-Agent and TLS fallback for older receivers."""
    headers = {"User-Agent": "MizouScreenShot/1.0.5 (mizouh1984)"}
    req = url_request.Request(url, headers=headers)
    try:
        ctx = ssl.create_default_context()
        resp = url_request.urlopen(req, timeout=timeout, context=ctx)
        return resp.read()
    except Exception:
        try:
            unverified = ssl._create_unverified_context()
            resp = url_request.urlopen(req, timeout=timeout, context=unverified)
            return resp.read()
        except Exception:
            resp = url_request.urlopen(req, timeout=timeout)
            return resp.read()
