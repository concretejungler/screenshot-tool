"""Ensure only one copy of the app runs at a time.

Uses a named Windows mutex. The first process creates it; any later process
sees it already exists and bows out. The handle is kept alive for the lifetime
of the process (releasing it would free the mutex).
"""

from __future__ import annotations

import win32api
import win32event
import winerror

# Session-local namespace (no "Global\\" prefix): one instance per user session.
_MUTEX_NAME = "ScreenshotTool_SingleInstance_Mutex_v1"

_handle = None  # module-level so the mutex stays held while the process lives


def already_running() -> bool:
    """Return True if another instance already holds the mutex."""
    global _handle
    _handle = win32event.CreateMutex(None, False, _MUTEX_NAME)
    return win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS
