"""Simple file logging so failures are visible after the fact.

Writes to ``%APPDATA%\\ScreenshotTool\\app.log``. The tray app has no console,
so this file is the only window into what happened on a hotkey press.
"""

from __future__ import annotations

import logging

from screenshot_tool.config import appdata_dir

LOG_PATH = appdata_dir() / "app.log"

_logger: logging.Logger | None = None


def get_logger() -> logging.Logger:
    global _logger
    if _logger is not None:
        return _logger
    logger = logging.getLogger("screenshot_tool")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        try:
            handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
            handler.setFormatter(
                logging.Formatter("%(asctime)s %(levelname)s %(message)s")
            )
            logger.addHandler(handler)
        except Exception:
            logger.addHandler(logging.NullHandler())
    _logger = logger
    return logger
