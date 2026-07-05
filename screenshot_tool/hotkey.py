"""Global hotkey registration via the `keyboard` library.

The callback runs on the keyboard listener thread, so keep it fast — the app
offloads the actual capture to a worker thread.
"""

from __future__ import annotations

from typing import Callable, Optional

import keyboard


class HotkeyManager:
    def __init__(self) -> None:
        self._handle = None
        self._current: Optional[str] = None

    def register(self, hotkey: str, callback: Callable[[], None]) -> bool:
        """(Re)register the global hotkey. Returns True on success."""
        self.unregister()
        try:
            self._handle = keyboard.add_hotkey(hotkey, callback)
            self._current = hotkey
            return True
        except Exception:
            self._handle = None
            self._current = None
            return False

    def unregister(self) -> None:
        if self._handle is not None:
            try:
                keyboard.remove_hotkey(self._handle)
            except Exception:
                pass
        self._handle = None
        self._current = None

    @property
    def current(self) -> Optional[str]:
        return self._current
