# Screenshot Tool

A lightweight Windows tray app that captures a screenshot and drops it straight
into the Claude Code session running in your Windows Terminal — no more "snip →
save → find the file → attach it".

Press the hotkey (**Insert** by default) and it captures the screen, saves a
timestamped PNG, and pastes the image into your terminal.

## Quick start

**Run from source (fastest to try):**

```
Double-click  "Start Screenshot Tool.bat"
```

A camera icon appears in your system tray. Press **Insert** to capture.

**Build a standalone .exe:**

```
Double-click  build.bat
```

The app is produced at `dist\Screenshot Tool.exe`. Double-click it to run; it
lives in the tray. Enable **Start with Windows** in Settings (on by default) and
it launches automatically at login.

## Tray menu

- **Capture now** — capture immediately (same as the hotkey)
- **Settings…** — open the settings window
- **Pause hotkey** — temporarily disable the Insert hotkey
- **Quit**

## Settings

| Setting | What it does |
|---|---|
| **On hotkey** | Full screen, or drag-select a **region** |
| **Full-screen scope** | Monitor under cursor (default) / All monitors / Primary |
| **Target terminal** | *Last-active* Windows Terminal, or a *pinned* window you choose |
| **Save folder** | Where PNGs are written (default `Pictures\Claude Screenshots`) |
| **Hotkey** | Rebind from `insert` to anything the `keyboard` library understands |
| **Insertion method** | *Paste image* (default) or *Paste file path* — see below |
| **Focus terminal and paste automatically** | Turn off to just put it on the clipboard |
| **Start with Windows** | Launch at login |

Settings are stored in `%APPDATA%\ScreenshotTool\config.json`.

## How targeting works

- **Last-active** (default): sends to the most recent Windows Terminal window you
  worked in — so you can screenshot a browser and still have it land in your
  terminal.
- **Pinned**: always sends to one specific window you pick in Settings.

Targeting is per *window* — the paste lands in whichever *tab* is active in that
window, so keep your Claude Code tab active in the target window.

## First-run check: image paste

The one thing worth confirming in your setup: press **Insert** while your Claude
Code terminal is focused and check the screenshot attaches. If for some reason
the image doesn't come through, open **Settings** and switch **Insertion method**
to **Paste file path** — that pastes the saved file's path as text instead, which
Windows Terminal always accepts. The PNG is saved to your save folder either way.

## Requirements (running from source)

Python 3.10+ with: `Pillow`, `mss`, `pystray`, `keyboard`, `pywin32`
(`pip install -r requirements.txt`). Windows only.
