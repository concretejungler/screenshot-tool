"""Process-wide DPI awareness.

Call :func:`set_dpi_awareness` ONCE, as early as possible, before any Tk window
is created or any screen coordinate is read. With per-monitor-v2 awareness, Tk
event ``x_root``/``y_root`` and ``mss`` capture coordinates share one physical-
pixel virtual-desktop coordinate space, so a selection rectangle maps directly
to a capture region.
"""

from __future__ import annotations

import ctypes


def set_dpi_awareness() -> None:
    # Try the newest API first, falling back to older ones.
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 == -4
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
