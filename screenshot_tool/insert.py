"""Orchestrates the core flow: capture -> save -> clipboard -> focus + paste."""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

import win32gui

from screenshot_tool import capture, clipboard, region_overlay, targeting
from screenshot_tool.config import Config
from screenshot_tool.log import get_logger

log = get_logger()


def _timestamp_name() -> str:
    return datetime.now().strftime("shot_%Y%m%d_%H%M%S.png")


def _resolve_target(config: Config, tracker: "targeting.ForegroundTracker | None") -> Optional[int]:
    """Pick the Windows Terminal window to paste into.

    Called BEFORE any region overlay is shown, so the current foreground window
    is still whatever the user was looking at when the hotkey fired.
    """
    # Pinned mode: always the chosen window if we can still find it.
    if config.target_mode == "pinned" and config.pinned_window_title:
        for t in targeting.list_terminals():
            if t.title == config.pinned_window_title:
                return t.hwnd
        # fall through to last-active behaviour if the pinned window is gone

    # If the user is already in a terminal, use it.
    fg = win32gui.GetForegroundWindow()
    if fg and targeting.is_terminal_window(fg):
        return fg

    # Otherwise the most recently active terminal we saw.
    if tracker is not None:
        hwnd = tracker.last_active_hwnd()
        if hwnd and win32gui.IsWindow(hwnd) and targeting.is_terminal_window(hwnd):
            return hwnd

    # Last resort: any open terminal.
    terms = targeting.list_terminals()
    return terms[0].hwnd if terms else None


def perform_insert(
    config: Config,
    tracker: "targeting.ForegroundTracker | None" = None,
    notify: Optional[Callable[[str], None]] = None,
) -> Optional[Path]:
    """Run the full capture-and-insert flow. Returns the saved path, or None if
    the capture was cancelled (e.g. the region selection was aborted)."""

    log.info("perform_insert: action=%s method=%s target_mode=%s",
             config.insert_action, config.insertion_method, config.target_mode)

    # 1. Decide the target terminal before the overlay can steal focus.
    #    Only needed when auto-paste is on; otherwise we just copy to clipboard.
    target_hwnd = _resolve_target(config, tracker) if config.auto_paste else None
    if config.auto_paste:
        log.info("resolved target hwnd=%s", target_hwnd)

    # 2. Capture.
    if config.insert_action == "region":
        bbox = region_overlay.select_region()
        if bbox is None:
            log.info("region selection cancelled")
            return None  # user cancelled the selection
        img = capture.capture_region(bbox)
    else:
        img = capture.capture_fullscreen(config.fullscreen_scope)
    log.info("captured image %s", img.size)

    # 3. Save a timestamped PNG.
    folder = config.ensure_save_folder()
    path = folder / _timestamp_name()
    img.save(path, "PNG")
    log.info("saved %s", path)

    # 4. Put it on the clipboard (the file path as text, or the bitmap).
    if config.insertion_method == "path":
        # Trailing space so the path is a complete token in the prompt.
        clipboard.copy_text(str(path) + " ")
        log.info("copied path to clipboard as text")
    else:
        clipboard.copy_image(img)
        log.info("copied image to clipboard")

    # 5. Either paste automatically, or just leave it on the clipboard.
    if config.auto_paste:
        if target_hwnd:
            focused = targeting.focus_window(target_hwnd)
            log.info("focus_window -> %s", focused)
            if focused:
                time.sleep(0.12)  # let the window settle before sending keys
                targeting.send_paste()
                log.info("sent Ctrl+V")
            elif notify:
                notify("Couldn't focus the terminal — it's on the clipboard, press Ctrl+V.")
        else:
            log.info("no target terminal found")
            if notify:
                notify("No Windows Terminal found — copied to clipboard.")
    else:
        # Default: path is on the clipboard, user pastes it themselves.
        log.info("path on clipboard; manual paste")
        if notify:
            notify("Screenshot saved — path copied. Press Ctrl+V to paste.")

    return path
