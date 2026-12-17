"""Shared look-and-feel constants and Tk style helpers.

This module deliberately does not import Tkinter at module level, so the
pure helpers can be used (and tested) on headless machines.
"""
from __future__ import annotations

import sys

ACCENT = "#1d4e89"
ACCENT_DARK = "#163b68"
MUTED = "#5b6570"

if sys.platform.startswith("win"):
    FONT_UI = "Segoe UI"
    FONT_MONO = "Consolas"
elif sys.platform == "darwin":
    FONT_UI = "Helvetica Neue"
    FONT_MONO = "Menlo"
else:
    FONT_UI = "DejaVu Sans"
    FONT_MONO = "DejaVu Sans Mono"

DET_ORDER = ["n0", "n1", "n2", "n3", "n4", "n5", "n6", "n7",
             "n8", "n9", "na", "nb", "b0", "b1"]
DET_LABELS = {
    "n0": "NaI 0", "n1": "NaI 1", "n2": "NaI 2", "n3": "NaI 3",
    "n4": "NaI 4", "n5": "NaI 5", "n6": "NaI 6", "n7": "NaI 7",
    "n8": "NaI 8", "n9": "NaI 9", "na": "NaI A", "nb": "NaI B",
    "b0": "BGO 0", "b1": "BGO 1",
}


def init_style(root):
    """Apply the ttk theme and a little padding to the application."""
    from tkinter import ttk

    style = ttk.Style(root)
    for theme_name in ("vista", "aqua", "clam", "default"):
        if theme_name in style.theme_names():
            style.theme_use(theme_name)
            break
    style.configure("TButton", padding=(7, 4))
    style.configure("TLabelframe.Label", font=(FONT_UI, 9, "bold"))
    style.configure("TCheckbutton", padding=(0, 1))
    style.configure("TRadiobutton", padding=(0, 2))


def pairs(values):
    """Yield consecutive (start, stop) pairs from a flat edge list."""
    for index in range(0, len(values) - 1, 2):
        yield values[index], values[index + 1]


def fmt_float(value, digits=6):
    """Format a float without trailing zeros."""
    try:
        text = f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return str(value)
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def fmt_energy(value):
    """Energy label using a thousands separator, e.g. 1000 -> '1,000'."""
    if value >= 1000:
        return f"{value:,.0f}"
    return f"{value:.0f}"


def enable_dpi_awareness():
    """Sharper text on high-DPI Windows displays."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


__all__ = [
    "ACCENT", "ACCENT_DARK", "MUTED", "FONT_UI", "FONT_MONO",
    "DET_ORDER", "DET_LABELS", "init_style", "enable_dpi_awareness",
    "pairs", "fmt_float", "fmt_energy",
]
