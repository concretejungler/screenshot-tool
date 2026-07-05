"""Full-screen rubber-band region-selection overlay.

Presents a dark, semi-transparent overlay spanning the entire virtual desktop
(all monitors). The user drags a rectangle with the left mouse button; the
selection is returned as ``(left, top, right, bottom)`` in physical-pixel
virtual-desktop coordinates. Escape or a right-click cancels.

Coordinates: the rubber-band rectangle is drawn in widget-local canvas
coordinates, but the returned box is computed from ``event.x_root``/
``event.y_root`` so it lives in the shared virtual-desktop coordinate space
described in ``INTERFACES.md``.
"""

from __future__ import annotations

import tkinter as tk

import win32api

from screenshot_tool import dpi

# Virtual-desktop GetSystemMetrics indices.
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

# Minimum drag extent (px) below which a selection counts as a cancel.
_MIN_SIZE = 3


class _Selection:
    """Mutable holder for the in-progress and finished selection state."""

    def __init__(self) -> None:
        # Start point in virtual-desktop coords (from x_root/y_root).
        self.start_vx: int | None = None
        self.start_vy: int | None = None
        # Start point in widget-local coords (for drawing).
        self.start_lx: int = 0
        self.start_ly: int = 0
        # Finished, normalized box in virtual-desktop coords, or None.
        self.box: tuple[int, int, int, int] | None = None


def select_region() -> tuple[int, int, int, int] | None:
    """Show a full-screen overlay and return the selected region.

    Returns ``(left, top, right, bottom)`` in physical-pixel virtual-desktop
    coordinates (left < right, top < bottom), or ``None`` if the user cancels
    or makes a too-small selection.
    """
    # Defensive: ensure coordinate spaces line up even when run standalone.
    dpi.set_dpi_awareness()

    # Virtual desktop bounds (may have negative origin on multi-monitor rigs).
    vx = win32api.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = win32api.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = win32api.GetSystemMetrics(SM_CXVIRTUALSCREEN)
    vh = win32api.GetSystemMetrics(SM_CYVIRTUALSCREEN)

    state = _Selection()

    root = tk.Tk()
    root.overrideredirect(True)
    root.geometry(f"{vw}x{vh}+{vx}+{vy}")
    root.attributes("-topmost", True)
    root.attributes("-alpha", 0.25)
    root.configure(background="#101010")

    canvas = tk.Canvas(
        root,
        highlightthickness=0,
        background="#101010",
        cursor="crosshair",
    )
    canvas.pack(fill="both", expand=True)

    # Rubber-band rectangle, created once and repositioned via coords().
    rect_id = canvas.create_rectangle(
        0, 0, 0, 0, outline="#4aa3ff", width=2, state="hidden"
    )

    root.lift()
    root.focus_force()
    try:
        root.grab_set()
    except tk.TclError:
        pass

    def on_press(event: tk.Event) -> None:
        """Record the drag start in both coordinate spaces."""
        state.start_vx = event.x_root
        state.start_vy = event.y_root
        state.start_lx = event.x
        state.start_ly = event.y
        canvas.coords(rect_id, event.x, event.y, event.x, event.y)
        canvas.itemconfigure(rect_id, state="normal")

    def on_drag(event: tk.Event) -> None:
        """Grow the rubber-band rectangle to the current cursor position."""
        if state.start_vx is None:
            return
        canvas.coords(rect_id, state.start_lx, state.start_ly, event.x, event.y)

    def on_release(event: tk.Event) -> None:
        """Finalize the selection in virtual-desktop coords, then quit."""
        if state.start_vx is not None:
            left, right = sorted((state.start_vx, event.x_root))
            top, bottom = sorted((state.start_vy, event.y_root))
            if (right - left) >= _MIN_SIZE and (bottom - top) >= _MIN_SIZE:
                state.box = (left, top, right, bottom)
        root.quit()

    def on_cancel(event: tk.Event) -> None:
        """Abort selection; result stays None."""
        state.box = None
        root.quit()

    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_drag)
    canvas.bind("<ButtonRelease-1>", on_release)
    root.bind("<ButtonPress-3>", on_cancel)
    root.bind("<Escape>", on_cancel)

    try:
        root.mainloop()
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass

    return state.box


if __name__ == "__main__":
    # Manual test only. Requires the parent of ``screenshot_tool`` on sys.path.
    print(select_region())
