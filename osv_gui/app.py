"""Application shell: window switching, analysis lifecycle, dialogs."""
from __future__ import annotations

import copy
import os
import sys
import traceback
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

import lib.util.util as util
from lib.orbsub import __version__ as ORBSUB_VERSION

from . import APP_TITLE, __version__
from .analysis import create_download_script, format_missing
from .logging_utils import Logger, LogWindow
from .main_window import MainView
from .options import OptionsView
from .progress import ProgressView
from .theme import enable_dpi_awareness, init_style


def launcher_path():
    """Path of the script that the generated download.py should call."""
    candidate = Path(__file__).resolve().parent.parent / "osv.py"
    if candidate.is_file():
        return candidate
    argv0 = Path(sys.argv[0]).resolve()
    return argv0 if argv0.is_file() else candidate


class OSVApp:
    def __init__(self):
        enable_dpi_awareness()
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.option_add("*tearOff", False)
        init_style(self.root)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)

        self.log = None
        self.last_log = None
        self.last_opts = None
        self.main_view = None
        self.options_view = None
        self.progress_view = None

    # -- helpers -----------------------------------------------------------
    def _clear_root(self):
        for child in self.root.winfo_children():
            try:
                child.destroy()
            except tk.TclError:
                pass
        try:
            self.root.config(menu="")
        except tk.TclError:
            pass

    def _centre(self, width, height):
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        width = min(width, screen_w - 40)
        height = min(height, screen_h - 80)
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 3)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _new_log(self):
        self.log = Logger(f"osv v{__version__} "
                          f"(orbsub {ORBSUB_VERSION})")
        self.last_log = self.log

    # -- windows -----------------------------------------------------------
    def show_options(self, opts=None):
        self._clear_root()
        self.root.title(APP_TITLE)
        self.root.minsize(720, 640)
        self._centre(800, 860)
        self.options_view = OptionsView(self.root, self, opts)
        self.options_view.pack(fill="both", expand=True)
        self.main_view = None
        self.progress_view = None

    def start_analysis(self, opts):
        opts.data_dir = os.path.abspath(os.path.expanduser(str(opts.data_dir)))
        if not getattr(opts, "_checked", False):
            # Remember the un-quantised range so a retry can restore it.
            if "_raw_tRange" not in opts.__dict__:
                try:
                    opts._raw_tRange = [float(opts.tRange[0]),
                                        float(opts.tRange[1])]
                except (TypeError, ValueError):
                    pass
            opts.check()
            opts._checked = True
            if opts.error:
                messagebox.showerror("Invalid options", opts.err_mes,
                                     parent=self.root)
                return
            if opts.warning and getattr(opts, "warnAll", True):
                messagebox.showwarning("Warnings", opts.warning_mes,
                                       parent=self.root)

        # OrbSub.find_files() calls opts.check() again.  The second call would
        # quantise tRange a second time and shift the time window; make the
        # instance's check a no-op so the user's values are used verbatim.
        opts.check = lambda: None

        self.last_opts = opts
        self._new_log()
        self._clear_root()
        self.root.title(f"{APP_TITLE} - loading {opts.name}")
        self.root.minsize(720, 560)
        self._centre(920, 720)
        self.progress_view = ProgressView(self.root, self, opts)
        self.progress_view.pack(fill="both", expand=True)

    def analysis_finished(self, result):
        self._clear_root()
        if result.status == "ok" and result.orbsub is not None:
            self.show_main(result.orbsub)
            return

        if result.status == "missing":
            self._handle_missing(result)
        else:
            messagebox.showerror(
                "OSV",
                (result.message or "The analysis failed.") +
                "\n\nThe full log is available with 'View last log...'.",
                parent=self.root)
        self.show_options(self.last_opts)

    def analysis_failed(self, details):
        self.log.update("Unexpected error while running the analysis:\n"
                        + details)
        self._clear_root()
        lines = [line for line in details.strip().splitlines() if line.strip()]
        summary = lines[-1] if lines else "unknown error"
        excerpt = "\n".join(lines[-6:])
        messagebox.showerror(
            "Unexpected error",
            f"The analysis stopped with an unexpected error:\n\n{summary}\n\n"
            f"Last lines:\n{excerpt}\n\n"
            "The full traceback is in the log ('View last log...').",
            parent=self.root)
        self.show_options(self.last_opts)

    def _handle_missing(self, result):
        files = getattr(result.orbsub, "files", None)
        spec_type = getattr(self.last_opts, "spec_type", "CSPEC")
        data_dir = getattr(self.last_opts, "data_dir", "./")
        message = format_missing(files, data_dir, spec_type)
        create = messagebox.askyesno(
            "Data files missing",
            message + "\n\nCreate a download.py script for these files now?",
            parent=self.root)
        if not create:
            return
        try:
            script = create_download_script(
                files, spec_type, data_dir, launcher_path())
        except OSError as exc:
            messagebox.showerror("Download script",
                                 f"Could not create the download script:\n{exc}",
                                 parent=self.root)
            return
        messagebox.showinfo(
            "Download script",
            f"Created:\n  {script}\n\nRun it with the same Python:\n"
            f'  python "{script}"\n\nThen start OSV again.',
            parent=self.root)

    def show_main(self, orbsub):
        self._clear_root()
        self.root.minsize(1000, 640)
        self._centre(1360, 880)
        try:
            self.main_view = MainView(self.root, self, orbsub, self.log)
        except Exception:
            details = traceback.format_exc()
            self.log.update("Could not open the results window:\n" + details)
            messagebox.showerror(
                "Could not open the results",
                "The analysis finished but the results window could not be "
                "built:\n\n"
                + details.strip().splitlines()[-1]
                + "\n\nThe full traceback is in the log "
                  "('View last log...').",
                parent=self.root)
            self.show_options(self.last_opts)
            return
        self.main_view.pack(fill="both", expand=True)
        self.options_view = None
        self.progress_view = None

    def show_last_log(self):
        if self.last_log is not None:
            LogWindow(self.root, self.last_log, title="Last log")

    def restart_options(self):
        """Go back to the options window, keeping the previous values."""
        opts = None
        if self.last_opts is not None:
            opts = copy.copy(self.last_opts)
            try:
                # If the name was auto-generated from the old tZero, clear it
                # so a new time produces a new name.
                if opts.name and opts.name == util.met_grb(float(opts.tzero)):
                    opts.name = ""
            except (TypeError, ValueError):
                pass
        self.show_options(opts)

    # -- lifecycle ---------------------------------------------------------
    def quit(self):
        if messagebox.askyesno("Quit OSV", "Quit OSV?", parent=self.root):
            self.root.destroy()

    def force_quit(self):
        self.root.destroy()

    def run(self, opts=None):
        self.root.deiconify()
        if opts is None:
            self.show_options()
        else:
            self.start_analysis(opts)
        self.root.mainloop()


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------
