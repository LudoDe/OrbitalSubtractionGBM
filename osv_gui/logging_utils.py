"""Logging helpers: the text log and its viewer window."""
from __future__ import annotations

import platform
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from .theme import FONT_MONO, MUTED


class Logger:
    """Plain-text log shared by the worker thread and the GUI.

    ``update`` may be called from a background thread: it only appends to a
    string and hands the message to sinks.  The sinks used by the GUI push the
    message into a queue, they never touch Tk widgets directly.
    """

    def __init__(self, prog_ver=""):
        self._sinks = []
        self.text = ""
        self.text += f"Programme: {prog_ver}\n"
        self.text += "Log started at: %s\n" % time.strftime("%Y-%m-%d %H:%M:%S")
        self.text += "Platform: %s\n" % platform.platform()
        self.text += "Python: %s\n" % sys.version.replace("\n", " ")
        self.text += "Tk: %s\n\n" % tk.TkVersion

    # -- sinks -------------------------------------------------------------
    def add_sink(self, function):
        if function not in self._sinks:
            self._sinks.append(function)

    def remove_sink(self, function):
        try:
            self._sinks.remove(function)
        except ValueError:
            pass

    # -- logging -----------------------------------------------------------
    def update(self, message):
        if not message:
            return
        message = str(message)
        if not message.endswith("\n"):
            message += "\n"
        self.text += message
        for sink in list(self._sinks):
            try:
                sink(message)
            except Exception:
                pass


# --------------------------------------------------------------------------
# Analysis pipeline (no GUI objects in here, so it can run in a thread)
# --------------------------------------------------------------------------


class LogWindow(tk.Toplevel):
    """Read-only view of the log with a 'Save log' button."""

    def __init__(self, master, log, title="OSV log"):
        super().__init__(master)
        self.title(title)
        self.geometry("820x600")
        self.minsize(520, 320)
        self.log = log

        bar = ttk.Frame(self, padding=(8, 6))
        bar.pack(side="top", fill="x")
        ttk.Button(bar, text="Save log...", command=self.save).pack(side="left")
        ttk.Button(bar, text="Close", command=self.destroy).pack(side="right")

        body = ttk.Frame(self, padding=(8, 0, 8, 8))
        body.pack(fill="both", expand=True)
        self.text = scrolledtext.ScrolledText(
            body, wrap="word", relief="flat", background="#ffffff",
            font=(FONT_MONO, 9), padx=6, pady=6,
        )
        self.text.pack(fill="both", expand=True)
        self.text.insert("1.0", log.text)
        self.text.see("end")
        self.text.configure(state="disabled")
        log.add_sink(self._append)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        self.update_idletasks()
        px = master.winfo_rootx() + 60
        py = master.winfo_rooty() + 60
        self.geometry(f"+{px}+{py}")

    def _append(self, message):
        if not self.winfo_exists():
            return
        self.text.configure(state="normal")
        self.text.insert("end", message)
        self.text.see("end")
        self.text.configure(state="disabled")

    def destroy(self):
        self.log.remove_sink(self._append)
        super().destroy()

    def save(self):
        default = f"osv_log_{time.strftime('%Y%m%d_%H%M%S')}.txt"
        path = filedialog.asksaveasfilename(
            parent=self, title="Save log", initialfile=default,
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(self.log.text)
        except OSError as exc:
            messagebox.showerror("Save log", f"Could not write the file:\n{exc}",
                                 parent=self)
            return
        self.log.update(f"Log saved to {path}")


# --------------------------------------------------------------------------
# Main analysis window
# --------------------------------------------------------------------------
