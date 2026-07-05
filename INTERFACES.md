# Module interface contract

Every module lives under the `screenshot_tool/` package and is imported as
`from screenshot_tool.<module> import ...`. Build to these signatures exactly —
other modules and parallel work depend on them. Python 3.10, Windows only.

Shared coordinate space: after `screenshot_tool.dpi.set_dpi_awareness()` runs at
startup, Tk `event.x_root/y_root` and `mss` capture coordinates are the SAME
physical-pixel virtual-desktop coordinates. A monitor left of the primary has
negative x; above the primary has negative y. A capture region is
`(left, top, right, bottom)` in that space; width/height are positive.

## screenshot_tool/config.py  (already written — do not modify)
```python
@dataclass
class Config:
    insert_action: str          # "fullscreen" | "region"
    fullscreen_scope: str       # "cursor" | "all" | "primary"
    target_mode: str            # "last_active" | "pinned"
    pinned_window_title: str | None
    save_folder: str
    hotkey: str                 # keyboard-lib string, default "insert"
    insertion_method: str       # "image" | "path"
    auto_paste: bool
    start_with_windows: bool
    @classmethod
    def load(cls) -> "Config": ...
    def save(self) -> None: ...
    def ensure_save_folder(self) -> Path: ...
```

## screenshot_tool/capture.py
```python
from PIL import Image
def capture_fullscreen(scope: str) -> Image.Image
def capture_region(bbox: tuple[int, int, int, int]) -> Image.Image  # (left, top, right, bottom)
```
- Use `mss`. Return an RGB `PIL.Image.Image` (drop alpha).
- scope "all": whole virtual desktop (`mss.monitors[0]`).
- scope "primary": the monitor at left==0 and top==0.
- scope "cursor": the monitor containing the current cursor
  (`win32api.GetCursorPos()`), matched against `mss.monitors[1:]` rectangles.
- `capture_region`: grab exactly the given box via
  `sct.grab({"left":l,"top":t,"width":r-l,"height":b-t})`. Guard against a
  zero-area box (return None-safe? No — caller guarantees area>0; still clamp
  width/height to >=1).

## screenshot_tool/region_overlay.py
```python
def select_region() -> tuple[int, int, int, int] | None
```
- Full-screen Tk overlay spanning ALL monitors (cover the virtual desktop:
  geometry `f"{vw}x{vh}+{vx}+{vy}"`, `overrideredirect(True)`, `-topmost` on,
  semi-transparent dark via `-alpha 0.25`). Get the virtual bounds from
  `win32api.GetSystemMetrics`: SM_XVIRTUALSCREEN(76), SM_YVIRTUALSCREEN(77),
  SM_CXVIRTUALSCREEN(78), SM_CYVIRTUALSCREEN(79).
- Crosshair cursor. On left-press record start; on drag draw a rubber-band
  rectangle (a Canvas rectangle with a visible outline); on release compute the
  normalized box. Esc or right-click cancels → return None. A click with no drag
  (area < a few px) → return None.
- Return `(left, top, right, bottom)` in virtual-desktop physical pixels using
  `event.x_root/event.y_root` (NOT widget-local coords).
- Assume `screenshot_tool.dpi.set_dpi_awareness()` already ran; call it defensively
  at the top of `select_region` too so the module is testable standalone.
- Must fully destroy the Tk window before returning (no lingering root).

## screenshot_tool/clipboard.py
```python
from PIL import Image
def copy_image(img: Image.Image) -> None    # put the bitmap on the clipboard (CF_DIB)
def copy_text(text: str) -> None            # put unicode text on the clipboard
```
- `copy_image`: convert to RGB, save to an in-memory BMP, strip the 14-byte
  BMPFILEHEADER, and `SetClipboardData(win32con.CF_DIB, data)`. Open/empty/close
  the clipboard correctly with a try/finally.
- `copy_text`: `SetClipboardData(win32con.CF_UNICODETEXT, text)`.
- Add small retry (a few attempts) around OpenClipboard since it can transiently
  fail when another app holds the clipboard.

## screenshot_tool/targeting.py
```python
from dataclasses import dataclass
@dataclass
class TerminalWindow:
    hwnd: int
    title: str

def list_terminals() -> list[TerminalWindow]     # visible Windows Terminal windows
def is_terminal_window(hwnd: int) -> bool
def focus_window(hwnd: int) -> bool               # reliably bring to foreground
def send_paste() -> None                          # send Ctrl+V to the foreground window

class ForegroundTracker:
    """Background thread polling GetForegroundWindow(); remembers the most recent
    Windows Terminal window that had focus."""
    def start(self) -> None
    def stop(self) -> None
    def last_active_hwnd(self) -> int | None
    def last_active_title(self) -> str | None
```
- A window is a terminal if its class is `CASCADIA_HOSTING_WINDOW_CLASS` OR its
  process image name is `WindowsTerminal.exe`
  (`win32process.GetWindowThreadProcessId` → open process → exe name; wrap in
  try/except and fall back to class-name check).
- `list_terminals`: EnumWindows, keep visible windows (`IsWindowVisible`) with a
  non-empty title that pass `is_terminal_window`.
- `focus_window`: if minimized `ShowWindow(SW_RESTORE)`; use the
  AttachThreadInput + SetForegroundWindow trick to defeat foreground lock; return
  True on success.
- `send_paste`: `win32api.keybd_event` Ctrl down, V down, V up, Ctrl up with a
  tiny sleep between.
- `ForegroundTracker`: daemon thread, poll every ~0.3s, thread-safe getters via a
  lock. Never raise out of the loop.

## screenshot_tool/settings_window.py
```python
from screenshot_tool.config import Config
from typing import Callable
def open_settings(config: Config, on_save: Callable[[Config], None]) -> None
```
- A single Tk `Toplevel`/`Tk` modal-ish dialog exposing every Config field with
  sensible widgets: radios/combos for the enum fields, a folder entry + "Browse…"
  (`tkinter.filedialog.askdirectory`) for `save_folder`, an Entry for `hotkey`,
  checkboxes for `auto_paste` and `start_with_windows`, and a combobox for the
  pinned window populated from `screenshot_tool.targeting.list_terminals()` (show
  titles; store the chosen title into `pinned_window_title`). The pinned combo is
  only enabled when target_mode == "pinned".
- Save button: write chosen values back into a Config, call `on_save(config)`,
  close. Cancel: close without saving. Must run its own `mainloop()` and be safe
  to call from a background thread (create its own root).
- Keep it plain and readable; no theming dependencies beyond `ttk`.

## screenshot_tool/autostart.py
```python
def enable_autostart(exe_command: str) -> None
def disable_autostart() -> None
def is_autostart_enabled() -> bool
```
- Use the HKCU `Software\Microsoft\Windows\CurrentVersion\Run` registry value
  named `ScreenshotTool` (via `winreg`). `exe_command` is the full command to run
  (already quoted by the caller). Tolerate a missing key in every function.
