"""Start-up options window (time, data, detectors, coordinates, output)."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import lib.util.util as util
from lib import options as osv_options

from . import __version__
from .theme import (ACCENT, ACCENT_DARK, DET_LABELS, DET_ORDER, FONT_UI,
                    MUTED, fmt_float)
from .widgets import ScrollFrame


class OptionsView(ttk.Frame):
    """The start-up dialog: time, data, detectors, coordinates, output name."""

    def __init__(self, master, app, opts=None):
        super().__init__(master)
        self.root = master
        self.app = app
        self.opts = opts if opts is not None else osv_options.OSV_Args()
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._build_banner()
        self._build_body()
        self._load(self.opts)

    # -- layout ------------------------------------------------------------
    def _build_banner(self):
        banner = tk.Frame(self, bg=ACCENT)
        banner.grid(row=0, column=0, sticky="ew")
        tk.Label(banner, text="OSV", bg=ACCENT, fg="white",
                 font=(FONT_UI, 20, "bold")).pack(side="left", padx=(18, 10),
                                                  pady=12)
        tk.Label(banner, text="Orbital background subtraction for Fermi/GBM",
                 bg=ACCENT, fg="#d7e6f5",
                 font=(FONT_UI, 10)).pack(side="left", pady=12)
        tk.Label(banner, text=f"v{__version__}", bg=ACCENT, fg="#a9c6e2",
                 font=(FONT_UI, 9)).pack(side="right", padx=18)

    def _build_body(self):
        scroller = ScrollFrame(self, width=700)
        scroller.grid(row=1, column=0, sticky="nsew")

        body = ttk.Frame(scroller.body, padding=(18, 14, 18, 6))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)

        self._build_time_section(body).grid(row=0, column=0, sticky="ew",
                                            pady=(0, 10))
        self._build_data_section(body).grid(row=1, column=0, sticky="ew",
                                            pady=(0, 10))
        self._build_detector_section(body).grid(row=2, column=0, sticky="ew",
                                                pady=(0, 10))
        self._build_source_section(body).grid(row=3, column=0, sticky="ew")

        hint = ("OSV reads glg_cspec_<det>_<YYMMDD>*.pha, glg_ctime_<det>_<YYMMDD>*.pha "
                "and glg_poshist_all_<YYMMDD>*.fit from <directory>/<YYMMDD>/.")
        ttk.Label(body, text=hint, foreground=MUTED, wraplength=700).grid(
            row=4, column=0, sticky="w", pady=(14, 0))

        self._build_footer(self).grid(row=2, column=0, sticky="ew", padx=18,
                                      pady=(0, 12))
        scroller.enable_wheel()

    def _build_time_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Time centre", padding=12)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="tZero (MET s)").grid(row=0, column=0, sticky="w")
        self.var_met = tk.StringVar()
        ttk.Entry(frame, textvariable=self.var_met).grid(
            row=0, column=1, sticky="ew", padx=(8, 14))

        ttk.Label(frame, text="or UT date").grid(row=0, column=2, sticky="w")
        self.var_date = tk.StringVar()
        ttk.Entry(frame, textvariable=self.var_date, width=20).grid(
            row=0, column=3, sticky="w", padx=(8, 8))
        ttk.Button(frame, text="Convert", width=9,
                   command=self.convert_date).grid(row=0, column=4, sticky="e")

        self.var_date_msg = tk.StringVar(
            value="Accepted: YYYY-MM-DD, YYYY-MM-DD hh:mm, hh:mm:ss or hh:mm:ss.f")
        self.lbl_date_msg = ttk.Label(frame, textvariable=self.var_date_msg,
                                      foreground=MUTED)
        self.lbl_date_msg.grid(row=1, column=1, columnspan=4, sticky="w",
                               pady=(4, 10))

        ttk.Label(frame, text="Negative offset (s)").grid(row=2, column=0,
                                                          sticky="w")
        self.var_tmin = tk.StringVar()
        ttk.Entry(frame, textvariable=self.var_tmin, width=12).grid(
            row=2, column=1, sticky="w", padx=(8, 0))

        ttk.Label(frame, text="Positive offset (s)").grid(row=2, column=2,
                                                          sticky="w",
                                                          padx=(18, 0))
        self.var_tmax = tk.StringVar()
        ttk.Entry(frame, textvariable=self.var_tmax, width=12).grid(
            row=2, column=3, sticky="w", padx=(8, 0))

        ttk.Label(frame, text="seconds relative to tZero", foreground=MUTED).grid(
            row=3, column=1, columnspan=3, sticky="w", pady=(4, 0))
        return frame

    def _build_data_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Data", padding=12)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Directory").grid(row=0, column=0, sticky="w")
        self.var_dir = tk.StringVar()
        ttk.Entry(frame, textvariable=self.var_dir).grid(
            row=0, column=1, sticky="ew", padx=8)
        ttk.Button(frame, text="Browse...", width=10,
                   command=self.browse_dir).grid(row=0, column=2, sticky="e")

        ttk.Label(frame, text="Data type").grid(row=1, column=0, sticky="w",
                                                pady=(10, 0))
        type_row = ttk.Frame(frame)
        type_row.grid(row=1, column=1, columnspan=2, sticky="w", pady=(10, 0))
        self.var_spec = tk.StringVar(value="CSPEC")
        ttk.Radiobutton(type_row, text="CSPEC (128 channels)", value="CSPEC",
                        variable=self.var_spec).pack(side="left")
        ttk.Radiobutton(type_row, text="CTIME (8 channels)", value="CTIME",
                        variable=self.var_spec).pack(side="left", padx=(16, 0))

        ttk.Label(frame, text="Background orbit offsets").grid(
            row=2, column=0, sticky="w", pady=(10, 0))
        self.var_offsets = tk.StringVar()
        ttk.Entry(frame, textvariable=self.var_offsets, width=22).grid(
            row=2, column=1, sticky="w", padx=8, pady=(10, 0))
        ttk.Label(frame, text="space separated, e.g. 30 31 32",
                  foreground=MUTED).grid(row=2, column=2, sticky="w",
                                         pady=(10, 0))
        return frame

    def _build_detector_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Detectors", padding=12)
        self.det_vars = {}
        for index, det in enumerate(DET_ORDER):
            row, column = divmod(index, 4)
            var = tk.BooleanVar(value=True)
            ttk.Checkbutton(frame, text=DET_LABELS[det], variable=var).grid(
                row=row, column=column, sticky="w", padx=(0, 20), pady=2)
            self.det_vars[det] = var

        buttons = ttk.Frame(frame)
        buttons.grid(row=4, column=0, columnspan=4, sticky="e", pady=(6, 0))
        ttk.Button(buttons, text="All", width=6,
                   command=lambda: self._set_all_dets(True)).pack(side="left",
                                                                  padx=(0, 6))
        ttk.Button(buttons, text="None", width=6,
                   command=lambda: self._set_all_dets(False)).pack(side="left")
        return frame

    def _build_source_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Source and output", padding=12)
        frame.columnconfigure(1, weight=1)
        frame.columnconfigure(3, weight=1)

        ttk.Label(frame, text="RA (deg)").grid(row=0, column=0, sticky="w")
        self.var_ra = tk.StringVar()
        ttk.Entry(frame, textvariable=self.var_ra, width=14).grid(
            row=0, column=1, sticky="w", padx=(8, 18))
        ttk.Label(frame, text="Dec (deg)").grid(row=0, column=2, sticky="w")
        self.var_dec = tk.StringVar()
        ttk.Entry(frame, textvariable=self.var_dec, width=14).grid(
            row=0, column=3, sticky="w", padx=(8, 0))

        ttk.Label(frame, text="Optional: enabling them adds GTI / occultation "
                              "steps to the plots.", foreground=MUTED).grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(4, 10))

        ttk.Label(frame, text="Output name stem").grid(row=2, column=0,
                                                       sticky="w")
        self.var_name = tk.StringVar()
        ttk.Entry(frame, textvariable=self.var_name).grid(
            row=2, column=1, columnspan=3, sticky="ew", padx=8)
        ttk.Label(frame, text="Leave blank to use the GBM date string.",
                  foreground=MUTED).grid(row=3, column=0, columnspan=4,
                                         sticky="w", pady=(4, 0))
        return frame

    def _build_footer(self, parent):
        footer = ttk.Frame(parent)
        footer.columnconfigure(0, weight=1)

        if self.app.last_log is not None:
            ttk.Button(footer, text="View last log...",
                       command=self.app.show_last_log).grid(row=0, column=0,
                                                            sticky="w")

        self.btn_start = tk.Button(
            footer, text="Start  >", command=self.start,
            bg=ACCENT, fg="white", activebackground=ACCENT_DARK,
            activeforeground="white", relief="flat", bd=0,
            font=(FONT_UI, 11, "bold"), padx=22, pady=7, cursor="hand2",
        )
        self.btn_start.grid(row=0, column=1, padx=(8, 0))
        ttk.Button(footer, text="Reset defaults", command=self.reset).grid(
            row=0, column=2, padx=(8, 0))
        ttk.Button(footer, text="Quit", command=self.app.quit).grid(
            row=0, column=3, padx=(8, 0))
        return footer

    # -- state -------------------------------------------------------------
    def _load(self, opts):
        met = getattr(opts, "tzero", "")
        self.var_met.set("" if met == "" else fmt_float(met, 3))
        self.var_date.set("")
        self.var_date_msg.set("Accepted: YYYY-MM-DD, YYYY-MM-DD hh:mm, "
                              "hh:mm:ss or hh:mm:ss.f")
        self.lbl_date_msg.configure(foreground=MUTED)

        raw_range = getattr(opts, "_raw_tRange", opts.tRange)
        self.var_tmin.set(str(raw_range[0]))
        self.var_tmax.set(str(raw_range[1]))

        self.var_dir.set(os.path.abspath(
            os.path.expanduser(str(getattr(opts, "data_dir", "./")))))
        self.var_spec.set("CTIME" if str(opts.spec_type).upper() == "CTIME"
                          else "CSPEC")
        self.var_offsets.set(" ".join(
            str(value) for value in opts.offset
            if str(value).lower() != "src"))

        coords = getattr(opts, "coords", ["", ""])
        self.var_ra.set("" if coords[0] == "" else str(coords[0]))
        self.var_dec.set("" if coords[1] == "" else str(coords[1]))
        self.var_name.set(str(getattr(opts, "name", "")))

        chosen = set(opts.dets) if getattr(opts, "dets", None) else set(DET_ORDER)
        for det, var in self.det_vars.items():
            var.set(det in chosen)

    def _set_all_dets(self, value):
        for var in self.det_vars.values():
            var.set(bool(value))

    def reset(self):
        self.opts = osv_options.OSV_Args()
        self._load(self.opts)
        self.var_date_msg.set("Defaults restored from the config file.")

    def browse_dir(self):
        initial = self.var_dir.get().strip() or os.getcwd()
        path = filedialog.askdirectory(parent=self, title="Choose the data directory",
                                       initialdir=initial)
        if path:
            self.var_dir.set(path)

    def convert_date(self):
        text = self.var_date.get().strip()
        if not text:
            self.var_date_msg.set("Type a date first, for example 2023-05-15 14:30")
            return
        try:
            met = util.date_to_met(text)
        except ValueError as exc:
            self.var_date_msg.set(str(exc))
            self.lbl_date_msg.configure(foreground="#b3261e")
            return
        self.var_met.set(fmt_float(met, 3))
        self.var_date_msg.set("Converted to MET = " + fmt_float(met, 3))
        self.lbl_date_msg.configure(foreground="#1e6b34")

    # -- validation --------------------------------------------------------
    def _collect(self):
        errors = []

        met_text = self.var_met.get().strip()
        date_text = self.var_date.get().strip()
        if not met_text and date_text:
            try:
                met_text = fmt_float(util.date_to_met(date_text), 3)
            except ValueError as exc:
                errors.append(str(exc))
            else:
                self.var_met.set(met_text)
        if not met_text:
            errors.append("Enter tZero in MET seconds, or a UT date to convert.")

        tzero = None
        if met_text:
            try:
                tzero = float(met_text)
            except ValueError:
                errors.append("tZero must be a number (Fermi MET seconds).")

        tmin = tmax = None
        try:
            tmin = float(self.var_tmin.get())
            tmax = float(self.var_tmax.get())
        except ValueError:
            errors.append("The negative and positive time offsets must be numbers.")
        else:
            if tmin >= 0:
                errors.append("The negative offset must be below zero.")
            if tmax <= 0:
                errors.append("The positive offset must be above zero.")
            if tmin is not None and tmax is not None and tmax <= tmin:
                errors.append("The positive offset must be larger than the "
                              "negative one.")

        data_dir = os.path.abspath(
            os.path.expanduser(self.var_dir.get().strip() or "."))
        if not os.path.isdir(data_dir):
            errors.append(f"Data directory not found: {data_dir}")

        raw_offsets = [token for token in self.var_offsets.get().split()
                       if token.lower() != "src"]
        offsets = []
        if not raw_offsets:
            errors.append("Give at least one background orbit offset (e.g. 30).")
        for token in raw_offsets:
            try:
                value = int(token)
            except ValueError:
                errors.append(f"'{token}' is not a whole number of orbits.")
                break
            else:
                if value <= 0:
                    errors.append("Orbit offsets must be positive whole numbers.")
                    break
                offsets.append(value)

        ra_text = self.var_ra.get().strip()
        dec_text = self.var_dec.get().strip()
        coords = ["", ""]
        if ra_text or dec_text:
            if not (ra_text and dec_text):
                errors.append("Give both RA and Dec, or leave both blank.")
            else:
                try:
                    ra = float(ra_text)
                    dec = float(dec_text)
                except ValueError:
                    errors.append("RA and Dec must be numbers in degrees.")
                else:
                    if not (0.0 <= ra <= 360.0):
                        errors.append("RA should be between 0 and 360 degrees.")
                    if not (-90.0 <= dec <= 90.0):
                        errors.append("Dec should be between -90 and +90 degrees.")
                    coords = [ra, dec]

        detectors = [det for det in DET_ORDER if self.det_vars[det].get()]
        if not detectors:
            errors.append("Select at least one detector.")

        if errors:
            messagebox.showerror(
                "Check the options",
                "Please fix the following:\n\n" +
                "\n".join(f"  - {error}" for error in errors),
                parent=self)
            return False

        opts = self.opts
        opts.tzero = tzero
        opts._raw_tRange = [tmin, tmax]
        opts.tRange = [tmin, tmax]
        opts.offset = [str(value) for value in offsets]
        opts.spec_type = self.var_spec.get()
        opts.dets = detectors
        opts.data_dir = data_dir
        opts.coords = coords
        opts.name = self.var_name.get().strip()
        opts.doGeom = bool(coords[0] != "" and coords[1] != "")
        # On a retry the instance-level no-op installed by start_analysis()
        # is still present; drop it so the real validation runs again.
        opts.__dict__.pop("check", None)
        opts.check()
        opts._checked = True

        if opts.error:
            messagebox.showerror("Invalid options", opts.err_mes, parent=self)
            return False
        if opts.warning and getattr(opts, "warnAll", True):
            messagebox.showwarning("Warnings", opts.warning_mes, parent=self)
        return True

    def start(self):
        if not self._collect():
            return
        self.btn_start.configure(state="disabled")
        self.app.start_analysis(self.opts)


# --------------------------------------------------------------------------
# Progress window (runs the analysis in a background thread)
# --------------------------------------------------------------------------
