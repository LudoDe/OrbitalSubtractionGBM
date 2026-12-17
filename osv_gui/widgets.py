"""Reusable Tk widgets (figure window and a scrollable container)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import (
    FigureCanvasTkAgg,
    NavigationToolbar2Tk,
)
from matplotlib.figure import Figure

from .theme import MUTED


class FigureWindow(tk.Toplevel):
    """A Toplevel holding one matplotlib figure and its navigation toolbar."""

    def __init__(self, master, title, figsize=(9.0, 5.0), note=""):
        super().__init__(master)
        self.title(title)
        self.configure(bg="#ffffff")
        self.minsize(560, 380)

        bar = ttk.Frame(self, padding=(6, 4))
        bar.pack(side="top", fill="x")

        self.figure = Figure(figsize=figsize, dpi=100)
        self.figure.patch.set_facecolor("#ffffff")
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)

        self.toolbar = NavigationToolbar2Tk(self.canvas, bar, pack_toolbar=False)
        self.toolbar.update()
        self.toolbar.pack(side="left")
        if note:
            ttk.Label(bar, text=note, foreground=MUTED).pack(side="right", padx=8)

        self.canvas.get_tk_widget().pack(side="top", fill="both", expand=True)

        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        width = min(max(self.winfo_reqwidth(), 620), screen_w - 60)
        height = min(max(self.winfo_reqheight(), 430), screen_h - 120)
        px = min(master.winfo_rootx() + 50, max(0, screen_w - width - 30))
        py = min(master.winfo_rooty() + 40, max(0, screen_h - height - 70))
        self.geometry(f"{width}x{height}+{px}+{py}")


class ScrollFrame(ttk.Frame):
    """A vertically scrollable container; the scrollbar appears when needed."""

    def __init__(self, master, width=240, **kwargs):
        super().__init__(master, **kwargs)
        background = ttk.Style().lookup("TFrame", "background") or \
            self.winfo_toplevel().cget("background")
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0,
                                background=background, width=width)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical",
                                       command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.body = ttk.Frame(self.canvas)
        self._window = self.canvas.create_window((0, 0), window=self.body,
                                                 anchor="nw")
        self.body.bind("<Configure>", self._body_changed)
        self.canvas.bind("<Configure>", self._canvas_changed)
        for widget in (self.canvas, self.body):
            for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                widget.bind(sequence, self._on_mousewheel)
        self._update_scrollbar()

    def enable_wheel(self):
        """Bind the mouse wheel on every child currently in the container."""
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind(sequence, self._on_mousewheel)
            self.body.bind(sequence, self._on_mousewheel)

        def walk(widget):
            for child in widget.winfo_children():
                if not isinstance(child, (ttk.Combobox, ttk.Scrollbar)):
                    for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                        child.bind(sequence, self._on_mousewheel, add="+")
                walk(child)

        walk(self.body)

    def _on_mousewheel(self, event):
        try:
            first, last = self.canvas.yview()
        except tk.TclError:
            return None
        if first <= 0.0 and last >= 1.0:
            return None
        if getattr(event, "num", None) == 4:
            step = -1
        elif getattr(event, "num", None) == 5:
            step = 1
        else:
            step = -1 if getattr(event, "delta", 0) > 0 else 1
        self.canvas.yview_scroll(step, "units")
        return "break"

    def _body_changed(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._update_scrollbar()

    def _canvas_changed(self, event):
        self.canvas.itemconfigure(self._window, width=event.width)
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._update_scrollbar()

    def _update_scrollbar(self):
        try:
            first, last = self.canvas.yview()
        except tk.TclError:
            return
        if first <= 0.0 and last >= 1.0:
            self.scrollbar.grid_remove()
        else:
            self.scrollbar.grid()
