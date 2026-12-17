"""Tests for the reusable widgets."""
from __future__ import annotations

import pytest

pytest.importorskip("tkinter")

from tkinter import ttk  # noqa: E402

pytestmark = pytest.mark.gui


def test_scroll_frame_contains_body(tk_root):
    from osv_gui.widgets import ScrollFrame

    frame = ScrollFrame(tk_root, width=200)
    frame.pack(fill="both", expand=True)
    label = ttk.Label(frame.body, text="content")
    label.pack()
    tk_root.update()
    assert frame.canvas.winfo_exists()
    assert frame.scrollbar.winfo_exists()


def test_figure_window(tk_root):
    from osv_gui.widgets import FigureWindow

    window = FigureWindow(tk_root, "test figure", figsize=(3.0, 2.0))
    try:
        tk_root.update()
        assert window.figure is not None
        assert window.canvas.get_tk_widget().winfo_exists()
    finally:
        window.destroy()
