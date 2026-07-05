"""Application entry point: wires config, tracker, hotkey, tray and settings."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

from screenshot_tool import autostart, insert as insert_mod, single_instance, targeting
from screenshot_tool.config import Config
from screenshot_tool.dpi import set_dpi_awareness
from screenshot_tool.hotkey import HotkeyManager
from screenshot_tool.log import get_logger
from screenshot_tool.settings_window import open_settings
from screenshot_tool.tray import Tray

log = get_logger()


def launch_command() -> str:
    """The command Windows should run at login to start this app."""
    if getattr(sys, "frozen", False):
        # Packaged .exe
        return f'"{sys.executable}"'
    # Running from source — prefer pythonw.exe so no console window appears, and
    # point at run.py by absolute path so the import works from any directory.
    pyw = Path(sys.executable).with_name("pythonw.exe")
    exe = str(pyw) if pyw.exists() else sys.executable
    run_py = Path(__file__).resolve().parent.parent / "run.py"
    return f'"{exe}" "{run_py}"'


class App:
    def __init__(self) -> None:
        self.config = Config.load()
        self.paused = False
        self.tracker = targeting.ForegroundTracker()
        self.hotkeys = HotkeyManager()
        self.tray = Tray(
            on_capture=self.capture_now,
            on_settings=self.open_settings,
            on_toggle_pause=self.toggle_pause,
            on_quit=self.quit,
            is_paused=lambda: self.paused,
        )

    # --- lifecycle ---------------------------------------------------------
    def start(self) -> None:
        log.info("starting: hotkey=%s method=%s", self.config.hotkey, self.config.insertion_method)
        set_dpi_awareness()
        try:
            self.config.save()  # ensure a config.json exists for transparency
        except Exception:
            pass
        self.tracker.start()
        self._apply_autostart()
        if not self._register_hotkey():
            log.warning("hotkey registration failed for %s", self.config.hotkey)
            self.tray.notify(f"Couldn't register hotkey '{self.config.hotkey}'.")
        else:
            log.info("hotkey registered: %s", self.config.hotkey)
        self.tray.run()  # blocks until quit

    def quit(self) -> None:
        self.hotkeys.unregister()
        try:
            self.tracker.stop()
        except Exception:
            pass
        self.tray.stop()

    # --- hotkey ------------------------------------------------------------
    def _register_hotkey(self) -> bool:
        return self.hotkeys.register(self.config.hotkey, self._hotkey_fired)

    def _hotkey_fired(self) -> None:
        if self.paused:
            return
        self._run_capture_async()

    # --- actions -----------------------------------------------------------
    def capture_now(self) -> None:
        self._run_capture_async()

    def _run_capture_async(self) -> None:
        threading.Thread(target=self._do_capture, daemon=True).start()

    def _do_capture(self) -> None:
        try:
            insert_mod.perform_insert(self.config, self.tracker, notify=self.tray.notify)
        except Exception as e:  # never let a capture crash the app
            log.exception("capture failed")
            self.tray.notify(f"Capture failed: {e}")

    def toggle_pause(self) -> None:
        self.paused = not self.paused
        self.tray.update()

    def open_settings(self) -> None:
        # Settings runs its own Tk root; give it its own thread.
        threading.Thread(target=self._settings_thread, daemon=True).start()

    def _settings_thread(self) -> None:
        try:
            open_settings(self.config, self._on_settings_saved)
        except Exception as e:
            self.tray.notify(f"Settings error: {e}")

    def _on_settings_saved(self, new_config: Config) -> None:
        old_hotkey = self.config.hotkey
        self.config = new_config
        self.config.save()
        if new_config.hotkey != old_hotkey:
            if not self._register_hotkey():
                self.tray.notify(f"Couldn't register hotkey '{new_config.hotkey}'.")
        self._apply_autostart()
        self.tray.update()

    # --- autostart ---------------------------------------------------------
    def _apply_autostart(self) -> None:
        try:
            if self.config.start_with_windows:
                autostart.enable_autostart(launch_command())
            else:
                autostart.disable_autostart()
        except Exception:
            pass


def main() -> None:
    if single_instance.already_running():
        log.info("another instance is already running; exiting")
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(
                0,
                "Screenshot Tool is already running.\n"
                "Look for the camera icon in your system tray.",
                "Screenshot Tool",
                0x40,  # MB_ICONINFORMATION
            )
        except Exception:
            pass
        return
    App().start()


if __name__ == "__main__":
    main()
