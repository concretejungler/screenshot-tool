"""Put an image or unicode text onto the Windows clipboard.

Public interface:
    copy_image(img: Image.Image) -> None   # CF_DIB bitmap
    copy_text(text: str) -> None           # CF_UNICODETEXT
"""
from __future__ import annotations

import io
import time

import win32clipboard
import win32con
from PIL import Image

# BITMAPFILEHEADER is 14 bytes; a packed DIB (CF_DIB) omits it.
_BMP_FILE_HEADER_SIZE = 14


def _open_clipboard(attempts: int = 10, delay: float = 0.05) -> None:
    """Open the clipboard, retrying transient failures.

    ``OpenClipboard`` can fail with a ``pywintypes.error`` while another
    process briefly holds the clipboard. Retry a handful of times before
    giving up and re-raising the last error.
    """
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            win32clipboard.OpenClipboard()
            return
        except Exception as err:  # pragma: no cover - transient contention
            last_error = err
            time.sleep(delay)
    assert last_error is not None
    raise last_error


def copy_image(img: Image.Image) -> None:
    """Copy a PIL image onto the clipboard as a device-independent bitmap."""
    rgb = img.convert("RGB")
    buf = io.BytesIO()
    rgb.save(buf, "BMP")
    data = buf.getvalue()[_BMP_FILE_HEADER_SIZE:]  # strip BITMAPFILEHEADER

    _open_clipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_DIB, data)
    finally:
        win32clipboard.CloseClipboard()


def copy_text(text: str) -> None:
    """Copy unicode text onto the clipboard."""
    _open_clipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, text)
    finally:
        win32clipboard.CloseClipboard()


if __name__ == "__main__":
    test_img = Image.new("RGB", (32, 32), (0, 120, 215))
    copy_image(test_img)
    copy_text("hello")
    print("ok")
