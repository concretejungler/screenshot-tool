"""Shared configuration contract.

Every module imports :class:`Config` from here. The config is persisted as JSON
in ``%APPDATA%\\ScreenshotTool\\config.json``. Treat the field names and their
allowed values below as a fixed contract — other modules depend on them.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Optional

APP_NAME = "ScreenshotTool"


def appdata_dir() -> Path:
    """Return (creating if needed) the per-user config directory."""
    base = os.environ.get("APPDATA") or str(Path.home())
    d = Path(base) / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


CONFIG_PATH = appdata_dir() / "config.json"


def default_save_folder() -> str:
    # No spaces in the path so the pasted path is recognized as a single token.
    return str(Path.home() / "Pictures" / "ClaudeScreenshots")


@dataclass
class Config:
    # Which capture the hotkey performs.
    insert_action: str = "fullscreen"        # "fullscreen" | "region"
    # What a full-screen capture grabs on a multi-monitor setup.
    fullscreen_scope: str = "cursor"         # "cursor" | "all" | "primary"
    # How the target terminal window is chosen.
    target_mode: str = "last_active"         # "last_active" | "pinned"
    # Title of the pinned Windows Terminal window (when target_mode == "pinned").
    pinned_window_title: Optional[str] = None
    # Folder screenshots are written to.
    save_folder: str = field(default_factory=default_save_folder)
    # Global hotkey string understood by the `keyboard` library.
    hotkey: str = "insert"
    # How the screenshot is handed to the terminal. "path" pastes the saved
    # file's path as text (works everywhere); "image" pastes the bitmap, which
    # Windows Terminal does NOT forward to Claude Code — so "path" is the default.
    insertion_method: str = "path"           # "path" | "image"
    # Whether to focus the target window and send Ctrl+V automatically. Off by
    # default: the hotkey just copies the path to the clipboard so you can paste
    # it yourself wherever you want.
    auto_paste: bool = False
    # Launch on Windows login.
    start_with_windows: bool = True

    @classmethod
    def load(cls) -> "Config":
        """Load config from disk, tolerating missing/extra/corrupt fields."""
        if CONFIG_PATH.exists():
            try:
                data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except Exception:
                data = {}
            known = set(cls.__dataclass_fields__)
            data = {k: v for k, v in data.items() if k in known}
            return cls(**data)
        return cls()

    def save(self) -> None:
        CONFIG_PATH.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    def ensure_save_folder(self) -> Path:
        """Make sure the save folder exists and return it as a Path."""
        p = Path(self.save_folder)
        p.mkdir(parents=True, exist_ok=True)
        return p
