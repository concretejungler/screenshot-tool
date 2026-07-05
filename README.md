# Screenshot Tool

A lightweight Windows **system-tray app** that captures a screenshot, saves it,
and copies the saved file's **path to your clipboard** — so you can paste that
path into a terminal (or anywhere) with a single `Ctrl+V`.

It was built for a specific annoyance: getting screenshots into
[Claude Code](https://claude.com/claude-code) running in **Windows Terminal**.
Instead of *snip → save → find the file → attach it*, you press one key and the
path is ready to paste.

---

## What it does

Press the hotkey (**Insert** by default) and the tool:

1. **Captures** the screen — the monitor under your cursor by default, or a
   region you drag out.
2. **Saves** a timestamped PNG (`shot_YYYYMMDD_HHMMSS.png`) to a folder you choose.
3. **Copies the file path** to the clipboard and shows a small confirmation.

Then you paste the path wherever you need it (e.g. into Claude Code, which reads
the image from that path).

It lives quietly in the system tray, starts with Windows, and only ever runs one
copy of itself at a time.

---

## Why it copies a *path* instead of the image

Windows Terminal's `Ctrl+V` pastes **text only** — it does **not** hand a
clipboard *image* to the program running inside it. So "copy the screenshot as an
image and paste it into the terminal" silently does nothing. Copying the **file
path** as text works everywhere and lets the receiving app (like Claude Code)
open the image itself.

If you're pasting into an app that *does* accept clipboard images, you can switch
to image mode and enable auto-paste in Settings (see below).

---

## Install & run

### Option A — run the pre-built app

Build it once (see below) and double-click **`dist\Screenshot Tool.exe`**. It
appears as a camera icon in your system tray. With **Start with Windows** enabled
(the default), it relaunches automatically at login.

### Option B — run from source

Requires **Python 3.10+** on **Windows**.

```bash
pip install -r requirements.txt
```

Then double-click **`Start Screenshot Tool.bat`** (runs with no console window),
or:

```bash
python run.py
```

### Build the standalone .exe

```bash
build.bat
```

This runs PyInstaller and produces **`dist\Screenshot Tool.exe`** — a single
windowed executable with no console. (PyInstaller is included in
`requirements.txt`.)

---

## Usage

- **Hotkey** (default **Insert**) — capture now.
- **Tray menu** (right-click the camera icon):
  - **Capture now** — same as the hotkey
  - **Settings…** — open the settings window
  - **Pause hotkey** — temporarily disable the hotkey
  - **Quit**

After a capture, the path is on your clipboard — click into your terminal and
press `Ctrl+V`.

---

## Settings

Open **Settings…** from the tray menu. Everything is saved to
`%APPDATA%\ScreenshotTool\config.json`.

| Setting | What it does |
|---|---|
| **On hotkey** | Capture the **full screen**, or drag-select a **region** |
| **Full-screen scope** | Monitor under cursor (default) · All monitors · Primary monitor |
| **Screenshot key** | Pick a common key from the dropdown (Insert, Print Screen, F6–F12, `ctrl+shift+s`, …) or type any [`keyboard`](https://github.com/boppreh/keyboard)-library hotkey string |
| **Save folder** | Where PNGs are written (default `Pictures\ClaudeScreenshots`) |
| **Insertion method** | **Paste file path** (default) or **Paste image** |
| **Focus terminal and paste automatically** | Off by default. When on, the tool focuses your target Windows Terminal window and sends `Ctrl+V` for you |
| **Target terminal** | Only used when auto-paste is on: the *last-active* Windows Terminal, or a specific *pinned* window |
| **Start with Windows** | Launch at login (registry `Run` entry) |

---

## How it works (internals)

Small, single-purpose modules under `screenshot_tool/`:

| Module | Responsibility |
|---|---|
| `config` | Settings dataclass + JSON persistence |
| `dpi` | Per-monitor DPI awareness so capture and the overlay share one coordinate space |
| `capture` | Full-screen / region screenshots via [`mss`](https://github.com/BoboTiG/python-mss) → PIL image |
| `region_overlay` | Full-screen rubber-band selection UI (Tkinter) |
| `clipboard` | Put an image (CF_DIB) or text on the Windows clipboard |
| `targeting` | Enumerate/focus Windows Terminal windows; track the last-active one; send paste |
| `insert` | Orchestrates capture → save → clipboard → (optional) paste |
| `hotkey` | Global hotkey registration |
| `tray` | System-tray icon + menu (`pystray`) |
| `settings_window` | Settings dialog (Tkinter) |
| `autostart` | Start-with-Windows via the HKCU `Run` key |
| `single_instance` | Named-mutex lock so only one copy runs |
| `main` | Wires it all together |

Built into a single `.exe` with PyInstaller (`screenshot_tool.spec`).

---

## Troubleshooting

- **Nothing seems to happen** — the screenshot is still saved and its path is on
  your clipboard; just press `Ctrl+V`. Check your save folder to confirm captures
  are being written.
- **Logs** — every capture is logged to `%APPDATA%\ScreenshotTool\app.log` with a
  step-by-step trace. This is the fastest way to see what happened.
- **"Screenshot Tool is already running"** — that's the single-instance lock; the
  app is already in your tray.
- **Hotkey didn't register** — another app may own that key. Open Settings and
  choose a different one.

---

## Requirements

Windows 10/11, Python 3.10+, and the packages in `requirements.txt`:
`Pillow`, `mss`, `pystray`, `keyboard`, `pywin32`, `pyinstaller`.

## License

[MIT](LICENSE)
