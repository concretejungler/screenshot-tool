"""Find, focus, and paste into Windows Terminal windows.

Public interface (see INTERFACES.md):
    list_terminals() -> list[TerminalWindow]
    is_terminal_window(hwnd) -> bool
    focus_window(hwnd) -> bool
    send_paste() -> None
    ForegroundTracker: background poller for the last-focused terminal.
"""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass

import win32api
import win32con
import win32gui
import win32process

# Class name of the Windows Terminal top-level window.
_TERMINAL_CLASS = "CASCADIA_HOSTING_WINDOW_CLASS"
# Image name of the Windows Terminal process.
_TERMINAL_EXE = "windowsterminal.exe"


@dataclass
class TerminalWindow:
    """A visible Windows Terminal top-level window."""

    hwnd: int
    title: str


def _process_image_name(hwnd: int) -> str | None:
    """Return the lowercase basename of the process image owning ``hwnd``.

    Returns None on any failure so callers can fall back gracefully.
    """
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        handle = win32api.OpenProcess(
            win32con.PROCESS_QUERY_LIMITED_INFORMATION, False, pid
        )
        try:
            try:
                path = win32process.QueryFullProcessImageName(handle, 0)
            except Exception:
                path = win32process.GetModuleFileNameEx(handle, 0)
        finally:
            win32api.CloseHandle(handle)
        if not path:
            return None
        return os.path.basename(path).lower()
    except Exception:
        return None


def is_terminal_window(hwnd: int) -> bool:
    """True if ``hwnd`` is a Windows Terminal window.

    Matches either the Cascadia hosting window class or a process image
    named ``WindowsTerminal.exe``. Falls back to the class check on error.
    """
    try:
        if win32gui.GetClassName(hwnd) == _TERMINAL_CLASS:
            return True
    except Exception:
        pass
    return _process_image_name(hwnd) == _TERMINAL_EXE


def list_terminals() -> list[TerminalWindow]:
    """Return the visible, titled Windows Terminal windows, de-duped by hwnd."""
    found: dict[int, TerminalWindow] = {}

    def _enum(hwnd: int, _extra: object) -> None:
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return
            title = win32gui.GetWindowText(hwnd)
            if not title:
                return
            if not is_terminal_window(hwnd):
                return
            found[hwnd] = TerminalWindow(hwnd=hwnd, title=title)
        except Exception:
            # Skip windows that vanish or misbehave mid-enumeration.
            pass

    win32gui.EnumWindows(_enum, None)
    return list(found.values())


def focus_window(hwnd: int) -> bool:
    """Reliably bring ``hwnd`` to the foreground.

    Restores a minimized window, then uses the AttachThreadInput trick to
    defeat the foreground lock. Returns True on apparent success.
    """
    if not hwnd or not win32gui.IsWindow(hwnd):
        return False

    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    except Exception:
        pass

    fg = win32gui.GetForegroundWindow()
    cur_thread = win32api.GetCurrentThreadId()
    target_thread = win32process.GetWindowThreadProcessId(hwnd)[0]
    fg_thread = win32process.GetWindowThreadProcessId(fg)[0] if fg else 0

    attached_fg = False
    attached_target = False
    raised = False
    try:
        if fg_thread and fg_thread != cur_thread:
            attached_fg = win32process.AttachThreadInput(cur_thread, fg_thread, True)
        if target_thread and target_thread != cur_thread:
            attached_target = win32process.AttachThreadInput(
                cur_thread, target_thread, True
            )
        try:
            win32gui.BringWindowToTop(hwnd)
        except Exception:
            pass
        win32gui.SetForegroundWindow(hwnd)
        raised = True
    except Exception:
        raised = False
    finally:
        try:
            if attached_fg:
                win32process.AttachThreadInput(cur_thread, fg_thread, False)
        except Exception:
            pass
        try:
            if attached_target:
                win32process.AttachThreadInput(cur_thread, target_thread, False)
        except Exception:
            pass

    time.sleep(0.05)
    try:
        if win32gui.GetForegroundWindow() == hwnd:
            return True
    except Exception:
        pass
    return raised


def send_paste() -> None:
    """Send Ctrl+V to whatever window currently has the foreground."""
    win32api.keybd_event(win32con.VK_CONTROL, 0, 0, 0)
    win32api.keybd_event(ord("V"), 0, 0, 0)
    time.sleep(0.02)
    win32api.keybd_event(ord("V"), 0, win32con.KEYEVENTF_KEYUP, 0)
    win32api.keybd_event(win32con.VK_CONTROL, 0, win32con.KEYEVENTF_KEYUP, 0)


class ForegroundTracker:
    """Poll ``GetForegroundWindow()`` and remember the last focused terminal.

    A daemon thread checks the foreground window every ~0.3s. When it is a
    Windows Terminal window, its hwnd and title are stored thread-safely.
    """

    def __init__(self, interval: float = 0.3) -> None:
        self._interval = interval
        self._lock = threading.Lock()
        self._running = False
        self._thread: threading.Thread | None = None
        self._hwnd: int | None = None
        self._title: str | None = None

    def start(self) -> None:
        """Start the background polling thread (idempotent)."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Signal the polling loop to end."""
        self._running = False

    def _loop(self) -> None:
        while self._running:
            try:
                hwnd = win32gui.GetForegroundWindow()
                if hwnd and is_terminal_window(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    with self._lock:
                        self._hwnd = hwnd
                        self._title = title
            except Exception:
                # The loop must never raise out.
                pass
            time.sleep(self._interval)

    def last_active_hwnd(self) -> int | None:
        """Return the last-seen terminal hwnd, or None."""
        with self._lock:
            return self._hwnd

    def last_active_title(self) -> str | None:
        """Return the last-seen terminal title, or None."""
        with self._lock:
            return self._title


if __name__ == "__main__":
    def _safe_print(text: str) -> None:
        """Print without dying on consoles that can't encode a title."""
        enc = getattr(__import__("sys").stdout, "encoding", None) or "utf-8"
        print(text.encode(enc, errors="replace").decode(enc))

    terminals = list_terminals()
    _safe_print(f"Found {len(terminals)} terminal window(s):")
    for t in terminals:
        _safe_print(f"  hwnd={t.hwnd}  title={t.title!r}")
