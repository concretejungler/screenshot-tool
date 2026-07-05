# Screenshot Tool — Design

Date: 2026-07-05

## Purpose

A lightweight Windows system-tray app that, on a global hotkey (default
`Insert`), captures a screenshot, saves it, and inserts it directly into the
Claude Code session running in a Windows Terminal window — replacing the manual
"snip → save → find the file → attach it" loop.

## Core flow (hotkey pressed)

1. **Record target** — note the terminal to send to *before* capture (so a
   region-select overlay stealing focus doesn't lose it).
2. **Capture** — full screen (monitor under cursor by default) or a drag-selected
   rectangle, per the configured `insert_action`.
3. **Save** — write a timestamped PNG (`shot_YYYYMMDD_HHMMSS.png`) to the
   configured save folder.
4. **Clipboard** — put the image (or, in path mode, the file path) on the
   clipboard.
5. **Target + paste** — focus the target Windows Terminal window and send Ctrl+V.

## Target terminal selection

- **last_active** (default): the most recent Windows Terminal window that had
  focus, tracked by a background `ForegroundTracker`. Lets the user screenshot a
  browser and still have it land in the terminal they were working in.
- **pinned**: a specific Windows Terminal window chosen in Settings.

Limitation: targeting is per top-level *window*; the paste lands in whichever tab
is currently active in that window. Users keep the Claude Code tab active in the
target window.

## Settings (persisted to `%APPDATA%\ScreenshotTool\config.json`)

- `insert_action`: fullscreen | region
- `fullscreen_scope`: cursor | all | primary
- `target_mode`: last_active | pinned  (+ `pinned_window_title`)
- `save_folder`
- `hotkey` (default `insert`, rebindable)
- `insertion_method`: image | path  — the fallback for the risk below
- `auto_paste`
- `start_with_windows`

## Architecture

Small single-purpose modules under `screenshot_tool/` (signatures in
`INTERFACES.md`):

- `config` — dataclass + JSON persistence (shared contract)
- `dpi` — process DPI awareness so Tk and mss share one coordinate space
- `capture` — full-screen / region screenshots via mss → PIL image
- `region_overlay` — full-screen Tk rubber-band selection UI
- `clipboard` — image (CF_DIB) and text to the Windows clipboard
- `targeting` — enumerate/focus Windows Terminal windows; foreground tracker; paste
- `insert` — orchestrates the core flow
- `hotkey` — global hotkey registration (keyboard lib)
- `tray` — pystray tray icon + menu
- `settings_window` — Tk settings dialog
- `autostart` — HKCU Run registry entry
- `main` — DPI, config, wiring, tray + hotkey, run loop

Packaged with PyInstaller into a windowed `Screenshot Tool.exe`; autostart via an
HKCU Run entry pointing at the exe.

## Primary risk & mitigation

Whether Claude Code attaches a **clipboard image** on Ctrl+V in Windows Terminal
is verified first, not assumed. If it doesn't work, `insertion_method: path`
pastes the saved file's path as text (always handled by the terminal). The build
plan's first checkpoint is a manual paste test in the user's real setup, and the
default is chosen from what works.

## Out of scope (YAGNI)

Active-window capture, image annotation/editing, cloud upload, OCR, multi-hotkey
profiles, non–Windows-Terminal targets.
