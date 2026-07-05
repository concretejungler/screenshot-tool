"""Screen capture backed by :mod:`mss`.

All coordinates are physical pixels on the virtual desktop: a monitor left of
or above the primary contributes negative ``left``/``top`` values. This matches
the coordinate space :mod:`mss` reports and the space Tk uses after
``screenshot_tool.dpi.set_dpi_awareness()`` has run.

Each public call creates and closes its own ``mss.mss()`` via a context manager
because mss instances are not safe to share across threads.
"""

from __future__ import annotations

import mss
import win32api
from PIL import Image


def _grab_to_image(sct: "mss.base.MSSBase", monitor: dict) -> Image.Image:
    """Grab ``monitor`` with ``sct`` and return it as an RGB ``PIL.Image``."""
    shot = sct.grab(monitor)
    return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")


def capture_fullscreen(scope: str) -> Image.Image:
    """Capture a whole screen selected by ``scope``.

    - ``"all"``: the full virtual-desktop bounding box.
    - ``"primary"``: the monitor anchored at ``left == 0 and top == 0``.
    - ``"cursor"``: the monitor currently containing the mouse cursor.

    Any unknown scope is treated as ``"cursor"``.
    """
    with mss.mss() as sct:
        monitors = sct.monitors

        if scope == "all":
            return _grab_to_image(sct, monitors[0])

        if scope == "primary":
            for mon in monitors[1:]:
                if mon["left"] == 0 and mon["top"] == 0:
                    return _grab_to_image(sct, mon)
            fallback = monitors[1] if len(monitors) > 1 else monitors[0]
            return _grab_to_image(sct, fallback)

        # "cursor" and any unknown scope.
        x, y = win32api.GetCursorPos()
        for mon in monitors[1:]:
            if (
                mon["left"] <= x < mon["left"] + mon["width"]
                and mon["top"] <= y < mon["top"] + mon["height"]
            ):
                return _grab_to_image(sct, mon)
        return _grab_to_image(sct, monitors[0])


def capture_region(bbox: tuple[int, int, int, int]) -> Image.Image:
    """Capture the rectangle ``bbox = (left, top, right, bottom)``.

    Coordinates are normalized so ``left < right`` and ``top < bottom`` (values
    are swapped if needed) and the resulting width and height are clamped to at
    least one pixel.
    """
    left, top, right, bottom = bbox
    if left > right:
        left, right = right, left
    if top > bottom:
        top, bottom = bottom, top

    width = max(1, right - left)
    height = max(1, bottom - top)

    with mss.mss() as sct:
        return _grab_to_image(
            sct, {"left": left, "top": top, "width": width, "height": height}
        )


if __name__ == "__main__":
    import os

    img = capture_fullscreen("cursor")
    print(f"captured image size: {img.size}")
    out_path = os.path.join(os.environ.get("TEMP", "."), "capture_test.png")
    img.save(out_path)
    print(f"saved to: {out_path}")
