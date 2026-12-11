"""Small Windows touches: clipboard, taskbar identity, dark title bar and window icon."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

CF_UNICODETEXT = 13


def _user32():
    u = ctypes.windll.user32
    u.GetClipboardData.restype = ctypes.c_void_p
    u.GetClipboardData.argtypes = [wintypes.UINT]
    u.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    u.OpenClipboard.argtypes = [wintypes.HWND]
    return u


def _kernel32():
    k = ctypes.windll.kernel32
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    return k


def clipboard_get() -> str:
    if sys.platform != "win32":
        return ""
    user32, kernel32 = _user32(), _kernel32()
    if not user32.OpenClipboard(None):
        return ""
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""
        pointer = kernel32.GlobalLock(handle)
        try:
            return ctypes.wstring_at(pointer) if pointer else ""
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def clipboard_set(text: str) -> bool:
    if sys.platform != "win32":
        return False
    user32, kernel32 = _user32(), _kernel32()
    data = (text + "\0").encode("utf-16-le")
    if not user32.OpenClipboard(None):
        return False
    try:
        user32.EmptyClipboard()
        handle = kernel32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
        pointer = kernel32.GlobalLock(handle)
        ctypes.memmove(pointer, data, len(data))
        kernel32.GlobalUnlock(handle)
        return bool(user32.SetClipboardData(CF_UNICODETEXT, handle))
    finally:
        user32.CloseClipboard()


def set_app_id(app_id: str) -> None:
    """Own taskbar identity, so the launcher groups under its own icon instead of python.exe."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        except Exception:
            pass


def _window_handle(window) -> int | None:
    try:
        return int(window.native.Handle.ToInt64())
    except Exception:
        return None


def style_window(window, icon: Path | None, caption_rgb: int = 0x12171B) -> None:
    """Dark title bar (Windows 10 2004+/11) and own window icon. Failures are harmless."""
    if sys.platform != "win32":
        return
    hwnd = _window_handle(window)
    if not hwnd:
        return
    dwm = ctypes.windll.dwmapi
    for attribute, value in ((20, 1), (35, _bgr(caption_rgb)), (36, _bgr(0xE6EBE8))):
        try:
            dwm.DwmSetWindowAttribute(
                wintypes.HWND(hwnd), attribute, ctypes.byref(ctypes.c_int(value)), 4
            )
        except Exception:
            pass
    if icon is not None:
        user32 = ctypes.windll.user32
        user32.LoadImageW.restype = ctypes.c_void_p
        for kind, size in ((0, 16), (1, 32)):  # ICON_SMALL, ICON_BIG
            handle = user32.LoadImageW(None, str(icon), 1, size, size, 0x10)  # LR_LOADFROMFILE
            if handle:
                user32.SendMessageW(wintypes.HWND(hwnd), 0x80, kind, ctypes.c_void_p(handle))


def _bgr(rgb: int) -> int:
    return ((rgb & 0xFF) << 16) | (rgb & 0xFF00) | ((rgb >> 16) & 0xFF)
