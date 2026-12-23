import sys
import ctypes
from ctypes import wintypes
from PyQt6.QtCore import QTimer


def _get_win10_build():
    try:
        return sys.getwindowsversion().build
    except Exception:
        return 0


def _is_windows_11():
    return _get_win10_build() >= 22000


def _force_frame_refresh(hwnd):
    user32 = ctypes.windll.user32
    SWP_NOMOVE = 0x0002
    SWP_NOZORDER = 0x0004
    SWP_NOACTIVATE = 0x0010
    SWP_FRAMECHANGED = 0x0020
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w = rect.right - rect.left
    h = rect.bottom - rect.top
    user32.SetWindowPos(hwnd, 0, rect.left, rect.top, w - 1, h,
                        SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE)
    user32.SetWindowPos(hwnd, 0, rect.left, rect.top, w, h,
                        SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED)


def set_dark_title_bar(window, is_dark=True):
    if sys.platform != 'win32':
        return
    try:
        hwnd = int(window.winId())
        if not hwnd:
            return
        build = _get_win10_build()
        dark_attr = 20 if build >= 19041 else 19
        value = ctypes.c_int(1 if is_dark else 0)
        reset = ctypes.c_int(-1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, dark_attr, ctypes.byref(reset), ctypes.sizeof(reset))
        hr = ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, dark_attr, ctypes.byref(value), ctypes.sizeof(value))
        if hr != 0:
            other = 19 if dark_attr == 20 else 20
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, other, ctypes.byref(reset), ctypes.sizeof(reset))
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, other, ctypes.byref(value), ctypes.sizeof(value))
        if _is_windows_11():
            if is_dark:
                caption_color, text_color = 0x00121212, 0x00E0E0E0
            else:
                caption_color, text_color = 0x00F8F9FA, 0x00212529
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 35, ctypes.byref(ctypes.c_int(caption_color)),
                ctypes.sizeof(ctypes.c_int))
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 36, ctypes.byref(ctypes.c_int(text_color)),
                ctypes.sizeof(ctypes.c_int))
        ctypes.windll.user32.SendMessageW(hwnd, 0x031A, 0, 0)
        ctypes.windll.user32.SendMessageW(hwnd, 0x0085, 1, 0)
        _force_frame_refresh(hwnd)
    except Exception:
        pass


def get_is_dark_from_theme() -> bool:
    """Читает тему из глобальной переменной config.CURRENT_THEME."""
    try:
        from app.config import get_current_theme
        return get_current_theme() == "dark"
    except Exception:
        return True



def apply_theme_to_window(window, is_dark=True):
    window.style().polish(window)
    window.update()
    window.repaint()
    set_dark_title_bar(window, is_dark)
    QTimer.singleShot(0, lambda: set_dark_title_bar(window, is_dark))
    QTimer.singleShot(100, lambda: set_dark_title_bar(window, is_dark))


def theme_dialog(dialog, parent_window=None):
    """Применяет тёмный/светлый заголовок к ЛЮБОМУ QDialog. Вызывать ДО exec()."""
    is_dark = True
    if parent_window is not None and hasattr(parent_window, 'settings_vm'):
        is_dark = (parent_window.settings_vm.get_theme() == "dark")
    set_dark_title_bar(dialog, is_dark=is_dark)