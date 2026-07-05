"""Manage the Windows "start on login" entry for the Screenshot Tool.

Uses the per-user HKCU ``...\\CurrentVersion\\Run`` registry key. All functions
tolerate a missing key/value so callers never need to guard against it.
"""

from __future__ import annotations

import winreg

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "ScreenshotTool"


def enable_autostart(exe_command: str) -> None:
    """Register ``exe_command`` to launch at login.

    ``exe_command`` is the full command line (already quoted by the caller).
    """
    key = winreg.CreateKeyEx(
        winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
    )
    try:
        winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, exe_command)
    finally:
        winreg.CloseKey(key)


def disable_autostart() -> None:
    """Remove the autostart entry; no-op if it does not exist."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
        )
        try:
            winreg.DeleteValue(key, VALUE_NAME)
        finally:
            winreg.CloseKey(key)
    except FileNotFoundError:
        pass
    except OSError:
        pass


def is_autostart_enabled() -> bool:
    """Return True if a non-empty autostart command is registered."""
    return bool(current_autostart_command())


def current_autostart_command() -> str | None:
    """Return the stored autostart command, or None if unset/missing."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_READ
        )
        try:
            value, _ = winreg.QueryValueEx(key, VALUE_NAME)
        finally:
            winreg.CloseKey(key)
    except FileNotFoundError:
        return None
    except OSError:
        return None
    if isinstance(value, str) and value:
        return value
    return None


if __name__ == "__main__":
    print("enabled:", is_autostart_enabled())
    print("command:", current_autostart_command())
