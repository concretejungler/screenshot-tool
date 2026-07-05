"""System-tray icon and menu (pystray).

`run()` blocks and should be called on the main thread. All menu callbacks are
invoked on pystray's own thread.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Callable

import pystray
from PIL import Image, ImageDraw

from screenshot_tool import __version__


def _assets_dir() -> Path:
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        return Path(base) / "assets"
    return Path(__file__).resolve().parent.parent / "assets"


_ASSETS = _assets_dir()


def _draw_fallback_icon() -> Image.Image:
    """A simple camera glyph, used if assets/icon.png is missing."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 4, 60, 60], radius=12, fill=(37, 99, 235, 255))
    d.rounded_rectangle([14, 22, 50, 48], radius=5, fill=(255, 255, 255, 255))
    d.rectangle([24, 17, 40, 24], fill=(255, 255, 255, 255))
    d.ellipse([26, 28, 38, 40], fill=(37, 99, 235, 255))
    d.ellipse([29, 31, 35, 37], fill=(255, 255, 255, 255))
    return img


def load_icon_image() -> Image.Image:
    for name in ("icon.png", "icon.ico"):
        p = _ASSETS / name
        if p.exists():
            try:
                return Image.open(p)
            except Exception:
                pass
    return _draw_fallback_icon()


class Tray:
    def __init__(
        self,
        on_capture: Callable[[], None],
        on_settings: Callable[[], None],
        on_toggle_pause: Callable[[], None],
        on_quit: Callable[[], None],
        is_paused: Callable[[], bool],
    ) -> None:
        self._on_capture = on_capture
        self._on_settings = on_settings
        self._on_toggle_pause = on_toggle_pause
        self._on_quit = on_quit
        self._is_paused = is_paused
        self._icon = pystray.Icon(
            "screenshot_tool",
            icon=load_icon_image(),
            title=f"Screenshot Tool v{__version__}",
            menu=self._build_menu(),
        )

    def _build_menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem("Capture now", lambda: self._on_capture(), default=True),
            pystray.MenuItem("Settings…", lambda: self._on_settings()),
            pystray.MenuItem(
                "Pause hotkey",
                lambda: self._on_toggle_pause(),
                checked=lambda item: self._is_paused(),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", lambda: self._on_quit()),
        )

    def run(self) -> None:
        self._icon.run()

    def stop(self) -> None:
        try:
            self._icon.stop()
        except Exception:
            pass

    def update(self) -> None:
        """Refresh the menu (e.g. after the paused state changes)."""
        try:
            self._icon.update_menu()
        except Exception:
            pass

    def notify(self, message: str, title: str = "Screenshot Tool") -> None:
        try:
            self._icon.notify(message, title)
        except Exception:
            pass
