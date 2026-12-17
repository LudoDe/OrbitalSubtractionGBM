"""Progress window that runs the analysis in a background thread."""
from __future__ import annotations

import queue
import threading
import traceback
import tkinter as tk
from tkinter import scrolledtext, ttk

from .analysis import run_analysis
from .theme import FONT_MONO, FONT_UI, MUTED


class ProgressView(ttk.Frame):
    def __init__(self, master, app, opts):
        super().__init__(master, padding=24)
        self.app = app
        self.opts = opts
        self.log = app.log
        self.queue = queue.Queue()
        self._finished = False

        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        ttk.Label(self, text="Running the orbital subtraction",
                  font=(FONT_UI, 15, "bold")).grid(row=0, column=0, sticky="w")
        self.var_stage = tk.StringVar(
            value="Searching for the daily GBM files and reading the spectra...")
        ttk.Label(self, textvariable=self.var_stage,
                  foreground=MUTED).grid(row=1, column=0, sticky="w",
                                         pady=(4, 12))

        self.bar = ttk.Progressbar(self, mode="indeterminate")
        self.bar.grid(row=2, column=0, sticky="ew")
        self.bar.start(12)

        self.text = scrolledtext.ScrolledText(
            self, height=18, wrap="word", relief="flat", background="#ffffff",
            font=(FONT_MONO, 9), padx=6, pady=6)
        self.text.grid(row=3, column=0, sticky="nsew", pady=(14, 12))
        self.text.configure(state="disabled")

        footer = ttk.Frame(self)
        footer.grid(row=4, column=0, sticky="ew")
        ttk.Label(footer, text="This can take a minute or two for long "
                               "observations.", foreground=MUTED).pack(side="left")
        ttk.Button(footer, text="Quit", command=self.app.force_quit).pack(
            side="right")

        self.log.add_sink(self._enqueue)
        self._append(self.log.text)

        threading.Thread(target=self._work, daemon=True).start()
        self.after(150, self._poll)

    # -- worker thread -----------------------------------------------------
    def _enqueue(self, message):
        self.queue.put(("log", message))

    def _work(self):
        try:
            result = run_analysis(self.opts, self.log)
        except Exception:
            self.queue.put(("error", traceback.format_exc()))
        else:
            self.queue.put(("done", result))

    # -- UI thread ---------------------------------------------------------
    def _append(self, message):
        if not self.winfo_exists():
            return
        self.text.configure(state="normal")
        self.text.insert("end", message)
        self.text.see("end")
        self.text.configure(state="disabled")

    def _poll(self):
        if not self.winfo_exists() or self._finished:
            return
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "log":
                    self._append(payload)
                elif kind == "done":
                    self._finished = True
                    self.bar.stop()
                    self.app.analysis_finished(payload)
                    return
                elif kind == "error":
                    self._finished = True
                    self.bar.stop()
                    self.app.analysis_failed(payload)
                    return
        except queue.Empty:
            pass
        self.after(120, self._poll)

    def destroy(self):
        self.log.remove_sink(self._enqueue)
        super().destroy()


# --------------------------------------------------------------------------
# Application shell
# --------------------------------------------------------------------------
