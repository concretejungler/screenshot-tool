"""Tkinter settings dialog for the screenshot tray app.

Exposes a single public function, :func:`open_settings`, which builds a small
``ttk`` dialog exposing every :class:`~screenshot_tool.config.Config` field. The
dialog owns its own ``tk.Tk()`` root and runs its own ``mainloop()`` so it is
safe to call from a background thread.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, filedialog
from typing import Callable

from screenshot_tool.config import Config


# --- Combobox display <-> stored-value mappings -----------------------------
# Each dict maps the human-readable label shown in the combobox to the value
# stored on the Config. We translate on load (value -> label) and on save
# (label -> value).
SCOPE_LABELS = {
    "Monitor under cursor": "cursor",
    "All monitors": "all",
    "Primary monitor": "primary",
}
METHOD_LABELS = {
    "Paste file path (default)": "path",
    "Paste image": "image",
}

# Common hotkey choices offered in the editable dropdown. Any string the
# `keyboard` library understands also works if typed directly.
HOTKEY_SUGGESTIONS = [
    "insert",
    "print screen",
    "f6",
    "f7",
    "f8",
    "f9",
    "f10",
    "f12",
    "ctrl+shift+s",
    "ctrl+shift+2",
]


def _label_for(mapping: dict[str, str], value: str, default_label: str) -> str:
    """Return the display label whose mapped value equals ``value``."""
    for label, val in mapping.items():
        if val == value:
            return label
    return default_label


def open_settings(config: Config, on_save: Callable[[Config], None]) -> None:
    """Open the settings dialog and block until it is closed.

    Creates its own Tk root (usable from a background thread), builds the
    dialog, runs ``mainloop()`` and returns once the window is gone. On Save a
    fresh :class:`Config` is built from the widgets and passed to ``on_save``;
    on Cancel nothing is called. All exceptions are swallowed so a misbehaving
    dialog never crashes the caller.
    """
    try:
        _run_dialog(config, on_save)
    except Exception:
        # Never let a UI failure propagate into the tray app / hotkey thread.
        import traceback

        traceback.print_exc()


def _run_dialog(config: Config, on_save: Callable[[Config], None]) -> None:
    """Build and run the dialog. Separated so :func:`open_settings` can guard it."""
    root = tk.Tk()
    root.title("Screenshot Tool — Settings")
    root.resizable(False, False)

    # --- Tk variables bound to the widgets ---------------------------------
    insert_action_var = tk.StringVar(value=config.insert_action)
    scope_var = tk.StringVar(
        value=_label_for(SCOPE_LABELS, config.fullscreen_scope, "Monitor under cursor")
    )
    target_mode_var = tk.StringVar(value=config.target_mode)
    pinned_var = tk.StringVar(value=config.pinned_window_title or "")
    save_folder_var = tk.StringVar(value=config.save_folder)
    hotkey_var = tk.StringVar(value=config.hotkey)
    method_var = tk.StringVar(
        value=_label_for(METHOD_LABELS, config.insertion_method, "Paste file path (default)")
    )
    auto_paste_var = tk.BooleanVar(value=config.auto_paste)
    startup_var = tk.BooleanVar(value=config.start_with_windows)

    outer = ttk.Frame(root, padding=12)
    outer.grid(row=0, column=0, sticky="nsew")

    # --- Capture -----------------------------------------------------------
    capture = ttk.LabelFrame(outer, text="Capture", padding=12)
    capture.grid(row=0, column=0, sticky="ew", pady=(0, 8))
    capture.columnconfigure(1, weight=1)

    ttk.Label(capture, text="On hotkey:").grid(row=0, column=0, sticky="w", pady=2)
    action_box = ttk.Frame(capture)
    action_box.grid(row=0, column=1, sticky="w", pady=2)
    ttk.Radiobutton(
        action_box, text="Full screen", value="fullscreen", variable=insert_action_var
    ).grid(row=0, column=0, sticky="w", padx=(0, 12))
    ttk.Radiobutton(
        action_box, text="Select region", value="region", variable=insert_action_var
    ).grid(row=0, column=1, sticky="w")

    ttk.Label(capture, text="Full-screen scope:").grid(row=1, column=0, sticky="w", pady=2)
    scope_combo = ttk.Combobox(
        capture,
        textvariable=scope_var,
        values=list(SCOPE_LABELS.keys()),
        state="readonly",
        width=24,
    )
    scope_combo.grid(row=1, column=1, sticky="w", pady=2)

    # --- Target terminal ---------------------------------------------------
    target = ttk.LabelFrame(outer, text="Target terminal", padding=12)
    target.grid(row=1, column=0, sticky="ew", pady=(0, 8))
    target.columnconfigure(1, weight=1)

    ttk.Label(target, text="Choose window:").grid(row=0, column=0, sticky="w", pady=2)
    mode_box = ttk.Frame(target)
    mode_box.grid(row=0, column=1, sticky="w", pady=2)
    ttk.Radiobutton(
        mode_box,
        text="Last-active terminal",
        value="last_active",
        variable=target_mode_var,
    ).grid(row=0, column=0, sticky="w", padx=(0, 12))
    ttk.Radiobutton(
        mode_box, text="Pinned window", value="pinned", variable=target_mode_var
    ).grid(row=0, column=1, sticky="w")

    ttk.Label(target, text="Pinned window:").grid(row=1, column=0, sticky="w", pady=2)
    pinned_row = ttk.Frame(target)
    pinned_row.grid(row=1, column=1, sticky="ew", pady=2)
    pinned_row.columnconfigure(0, weight=1)
    pinned_combo = ttk.Combobox(pinned_row, textvariable=pinned_var, state="disabled")
    pinned_combo.grid(row=0, column=0, sticky="ew", padx=(0, 6))

    def list_titles() -> list[str]:
        """Query available terminal titles, tolerating any lookup failure."""
        try:
            from screenshot_tool.targeting import list_terminals

            return [t.title for t in list_terminals()]
        except Exception:
            return []

    def refresh_pinned() -> None:
        """Re-query terminals and repopulate the pinned combobox."""
        titles = list_titles()
        pinned_combo["values"] = titles

    def sync_pinned_state(*_args) -> None:
        """Enable the pinned combo only when 'Pinned window' is selected."""
        if target_mode_var.get() == "pinned":
            pinned_combo.configure(state="readonly")
        else:
            pinned_combo.configure(state="disabled")

    ttk.Button(pinned_row, text="Refresh", command=refresh_pinned).grid(
        row=0, column=1, sticky="e"
    )

    # Populate once and keep the pre-selected title (even if not in the live
    # list, StringVar preserves it). Then wire live enable/disable.
    refresh_pinned()
    target_mode_var.trace_add("write", sync_pinned_state)
    sync_pinned_state()

    # --- Output ------------------------------------------------------------
    output = ttk.LabelFrame(outer, text="Output", padding=12)
    output.grid(row=2, column=0, sticky="ew", pady=(0, 8))
    output.columnconfigure(1, weight=1)

    ttk.Label(output, text="Save folder:").grid(row=0, column=0, sticky="w", pady=2)
    folder_row = ttk.Frame(output)
    folder_row.grid(row=0, column=1, sticky="ew", pady=2)
    folder_row.columnconfigure(0, weight=1)
    folder_entry = ttk.Entry(folder_row, textvariable=save_folder_var, width=40)
    folder_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))

    def browse_folder() -> None:
        """Pick a save folder via the standard directory chooser."""
        chosen = filedialog.askdirectory(
            parent=root,
            title="Choose save folder",
            initialdir=save_folder_var.get() or None,
        )
        if chosen:
            save_folder_var.set(chosen)

    ttk.Button(folder_row, text="Browse…", command=browse_folder).grid(
        row=0, column=1, sticky="e"
    )

    ttk.Label(output, text="Screenshot key:").grid(row=1, column=0, sticky="w", pady=2)
    hotkey_row = ttk.Frame(output)
    hotkey_row.grid(row=1, column=1, sticky="ew", pady=2)
    # Editable combobox: pick a common key from the list, or type any hotkey
    # string the `keyboard` library understands.
    ttk.Combobox(
        hotkey_row,
        textvariable=hotkey_var,
        values=HOTKEY_SUGGESTIONS,
        width=16,
    ).grid(row=0, column=0, sticky="w")
    ttk.Label(hotkey_row, text="(pick one or type, e.g. ctrl+shift+s)").grid(
        row=0, column=1, sticky="w", padx=(6, 0)
    )

    ttk.Label(output, text="Insertion method:").grid(row=2, column=0, sticky="w", pady=2)
    method_combo = ttk.Combobox(
        output,
        textvariable=method_var,
        values=list(METHOD_LABELS.keys()),
        state="readonly",
        width=24,
    )
    method_combo.grid(row=2, column=1, sticky="w", pady=2)

    ttk.Checkbutton(
        output,
        text="Focus terminal and paste automatically",
        variable=auto_paste_var,
    ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))

    # --- Startup -----------------------------------------------------------
    startup = ttk.LabelFrame(outer, text="Startup", padding=12)
    startup.grid(row=3, column=0, sticky="ew", pady=(0, 8))
    ttk.Checkbutton(
        startup, text="Start with Windows", variable=startup_var
    ).grid(row=0, column=0, sticky="w")

    # --- Buttons -----------------------------------------------------------
    buttons = ttk.Frame(outer)
    buttons.grid(row=4, column=0, sticky="e", pady=(4, 0))

    def do_save() -> None:
        """Read every widget back into a new Config, then save and close."""
        new_config = Config(
            insert_action=insert_action_var.get(),
            fullscreen_scope=SCOPE_LABELS.get(scope_var.get(), config.fullscreen_scope),
            target_mode=target_mode_var.get(),
            pinned_window_title=(pinned_var.get() or None),
            save_folder=save_folder_var.get(),
            hotkey=hotkey_var.get(),
            insertion_method=METHOD_LABELS.get(method_var.get(), config.insertion_method),
            auto_paste=bool(auto_paste_var.get()),
            start_with_windows=bool(startup_var.get()),
        )
        try:
            on_save(new_config)
        finally:
            root.destroy()

    def do_cancel() -> None:
        """Close the dialog without saving."""
        root.destroy()

    ttk.Button(buttons, text="Cancel", command=do_cancel).grid(
        row=0, column=0, padx=(0, 6)
    )
    ttk.Button(buttons, text="Save", command=do_save).grid(row=0, column=1)

    root.protocol("WM_DELETE_WINDOW", do_cancel)

    # Center-ish the window; harmless if the Tcl helper is unavailable.
    try:
        root.eval("tk::PlaceWindow . center")
    except Exception:
        pass

    root.mainloop()


if __name__ == "__main__":  # pragma: no cover - manual, interactive test only
    open_settings(Config.load(), lambda c: print("saved", c))
