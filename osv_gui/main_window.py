"""The main analysis window: layout, detector navigation and actions."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import (
    FigureCanvasTkAgg,
    NavigationToolbar2Tk,
)
from matplotlib.figure import Figure

from lib.config.plotConfig import getPltCfg
from lib.orbsub import __version__ as ORBSUB_VERSION

from . import APP_TITLE, __version__
from .exports import ExportMixin
from .extra_plots import ExtraPlotsMixin
from .logging_utils import LogWindow
from .plotting import PlottingMixin
from .selection import SelectionMixin
from .theme import DET_LABELS, DET_ORDER, MUTED
from .widgets import ScrollFrame


class MainView(PlottingMixin, SelectionMixin, ExtraPlotsMixin, ExportMixin,
               ttk.Frame):
    """Detector browser, light curve / spectrum plots and all actions."""

    def __init__(self, master, app, orbsub, log):
        super().__init__(master)
        self.root = master
        self.app = app
        self.orbsub = orbsub
        self.opts = orbsub.opts
        self.log = log

        self.dets = sorted(orbsub.data.keys())
        if not self.dets:
            raise RuntimeError("No detector data was loaded.")
        # Present the detectors in the physical order (NaI 0..B, BGO 0..1)
        # instead of the alphabetical order used by the old GUI.
        available = set(self.dets)
        ordered = [det for det in DET_ORDER if det in available]
        self.dets = ordered + sorted(available - set(ordered))
        self.curDet = self.dets[0]

        self.pltCfg = getPltCfg()
        self.pstyle = self._plot_style()
        self.resolution = None

        # plotted data (filled by _load_det)
        self.t = None
        self.src = self.bkg = self.srcErr = self.bkgErr = None
        self.srcExp = self.bkgExp = None
        self.bkgExpPre = self.bkgExpPos = None
        self.bkgAll = {}
        self.e = self.eExp = self.eEdgeMin = self.eEdgeMax = None
        self.lcMask = self.specMask = None
        self.gti = None
        self.occTI = None

        # selection state
        self._selecting = False
        self._cid = None
        self._sel = {"lc": [], "spec": []}
        self._vlines = []
        self._bindings = []
        self._windows = {}
        self._log_window = None

        # Tk variables are created before the menu, which references them.
        self.var_bkg_all = tk.BooleanVar(value=False)
        self.var_log_counts = tk.BooleanVar(value=False)
        self.var_det = tk.StringVar()
        self.var_res = tk.StringVar()
        self.var_xy = tk.StringVar(value="")
        self.var_status = tk.StringVar(value="Ready")
        self.var_detinfo = tk.StringVar(value="")
        self._det_var_menu = tk.IntVar(value=0)

        self._init_lu()
        self._build_menu()
        self._build_ui()
        self._bind_keys()
        self._refresh()

    # -- look --------------------------------------------------------------
    def _det_label(self, det):
        return f"{det} - {DET_LABELS.get(det, det)}"

    def _native_resolution(self):
        try:
            channels = int(self.orbsub.data[self.curDet].eEdgeMin.size)
        except Exception:
            channels = 128
        return 4.096 if channels >= 128 else 1.024

    # -- look-up tables ----------------------------------------------------
    def _build_menu(self):
        menubar = tk.Menu(self.root)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Load selections...", accelerator="Ctrl+O",
                              command=self.load_lu)
        file_menu.add_command(label="Save selections...", accelerator="Ctrl+S",
                              command=self.save_lu)
        file_menu.add_separator()
        export_menu = tk.Menu(file_menu, tearoff=0)
        export_menu.add_command(label="PHAII...", command=lambda: self.export("phaii"))
        export_menu.add_command(label="PHA...", command=lambda: self.export("pha"))
        export_menu.add_command(label="ASCII light curve...",
                                command=lambda: self.export("ascii"))
        export_menu.add_command(label="Occultation times...",
                                command=self.export_occultation)
        file_menu.add_cascade(label="Export", menu=export_menu)
        file_menu.add_separator()
        file_menu.add_command(label="New analysis...", accelerator="Ctrl+N",
                              command=self.app.restart_options)
        file_menu.add_command(label="Show log", accelerator="Ctrl+L",
                              command=self.show_log)
        file_menu.add_command(label="Quit", accelerator="Ctrl+Q",
                              command=self.app.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        det_menu = tk.Menu(menubar, tearoff=0)
        det_menu.add_command(label="Previous detector", accelerator="Ctrl+Left",
                             command=self.prev_det)
        det_menu.add_command(label="Next detector", accelerator="Ctrl+Right",
                             command=self.next_det)
        det_menu.add_separator()
        for index, det in enumerate(self.dets):
            det_menu.add_radiobutton(
                label=self._det_label(det), value=index,
                variable=self._det_var_menu,
                command=lambda d=det: self.set_detector(d),
            )
        menubar.add_cascade(label="Detector", menu=det_menu)

        display_menu = tk.Menu(menubar, tearoff=0)
        display_menu.add_checkbutton(label="Separate pre/post backgrounds",
                                     variable=self.var_bkg_all, command=self.plot)
        display_menu.add_command(label="Background-subtracted light curve",
                                 command=self.show_bkgsub)
        display_menu.add_command(label="Residuals", command=self.show_residuals)
        display_menu.add_separator()
        display_menu.add_command(label="Detector angles", command=self.show_angles)
        display_menu.add_command(label="Spacecraft pointing", command=self.show_pointing)
        display_menu.add_separator()
        display_menu.add_checkbutton(label="Logarithmic counts axis",
                                     variable=self.var_log_counts, command=self.plot)
        menubar.add_cascade(label="Display", menu=display_menu)

        rebin_menu = tk.Menu(menubar, tearoff=0)
        rebin_menu.add_command(label="Apply bin width...", command=self.apply_rebin)
        rebin_menu.add_command(label="Native bin width", command=self.native_rebin)
        menubar.add_cascade(label="Rebin", menu=rebin_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Show log", command=self.show_log)
        help_menu.add_command(label="About OSV", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menubar)

    # -- widgets -----------------------------------------------------------
    def _build_ui(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_plot_area()
        self._build_status_bar()

    def _section(self, parent, title):
        frame = ttk.LabelFrame(parent, text=title, padding=8)
        frame.pack(fill="x", pady=(0, 8))
        return frame

    def _build_sidebar(self):
        scroller = ScrollFrame(self, width=252)
        scroller.grid(row=0, column=0, sticky="nsew")
        side = ttk.Frame(scroller.body, padding=(10, 10, 8, 10))
        side.pack(fill="both", expand=True)

        # Detector ---------------------------------------------------------
        box = self._section(side, "Detector")
        self.cbo_det = ttk.Combobox(box, textvariable=self.var_det,
                                    state="readonly", width=20,
                                    values=[self._det_label(det)
                                            for det in self.dets])
        self.cbo_det.pack(fill="x")
        self.cbo_det.bind("<<ComboboxSelected>>", self._on_det_combo)
        nav = ttk.Frame(box)
        nav.pack(fill="x", pady=(6, 0))
        nav.columnconfigure(0, weight=1)
        nav.columnconfigure(1, weight=1)
        ttk.Button(nav, text="< Prev", command=self.prev_det).grid(
            row=0, column=0, sticky="ew", padx=(0, 3))
        ttk.Button(nav, text="Next >", command=self.next_det).grid(
            row=0, column=1, sticky="ew", padx=(3, 0))
        self.lbl_detpos = ttk.Label(box, text="", foreground=MUTED)
        self.lbl_detpos.pack(anchor="w", pady=(6, 0))

        # Selections -------------------------------------------------------
        box = self._section(side, "Selections")
        self.btn_select = ttk.Button(box, text="Select region",
                                     command=self.toggle_selection)
        self.btn_select.pack(fill="x")
        row = ttk.Frame(box)
        row.pack(fill="x", pady=(6, 0))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)
        ttk.Button(row, text="Clear", command=self.clear_selections).grid(
            row=0, column=0, sticky="ew", padx=(0, 3))
        ttk.Button(row, text="Save...", command=self.save_lu).grid(
            row=0, column=1, sticky="ew", padx=(3, 0))
        ttk.Button(box, text="Load...", command=self.load_lu).pack(
            fill="x", pady=(6, 0))

        # Display ----------------------------------------------------------
        box = self._section(side, "Display")
        ttk.Checkbutton(box, text="Separate pre/post backgrounds",
                        variable=self.var_bkg_all,
                        command=self.plot).pack(anchor="w")
        row = ttk.Frame(box)
        row.pack(fill="x", pady=(6, 0))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)
        ttk.Button(row, text="Bkg-sub LC",
                   command=self.show_bkgsub).grid(row=0, column=0, sticky="ew",
                                                  padx=(0, 3))
        ttk.Button(row, text="Residuals",
                   command=self.show_residuals).grid(row=0, column=1, sticky="ew",
                                                     padx=(3, 0))
        row2 = ttk.Frame(box)
        row2.pack(fill="x", pady=(6, 0))
        row2.columnconfigure(0, weight=1)
        row2.columnconfigure(1, weight=1)
        has_pos = getattr(self.orbsub, "pos", None) is not None
        self.btn_angles = ttk.Button(row2, text="Angles", command=self.show_angles)
        self.btn_angles.grid(row=0, column=0, sticky="ew", padx=(0, 3))
        self.btn_pointing = ttk.Button(row2, text="Pointing",
                                       command=self.show_pointing)
        self.btn_pointing.grid(row=0, column=1, sticky="ew", padx=(3, 0))
        if not has_pos:
            self.btn_angles.state(["disabled"])
            self.btn_pointing.state(["disabled"])

        # Rebin ------------------------------------------------------------
        box = self._section(side, "Rebin")
        row = ttk.Frame(box)
        row.pack(fill="x")
        ttk.Label(row, text="Bin (s)").pack(side="left")
        self.ent_res = ttk.Entry(row, textvariable=self.var_res, width=8)
        self.ent_res.pack(side="left", padx=6)
        self.ent_res.bind("<Return>", lambda _event: self.apply_rebin())
        ttk.Button(row, text="Apply", width=7,
                   command=self.apply_rebin).pack(side="left")
        ttk.Button(box, text="Native bins", command=self.native_rebin).pack(
            fill="x", pady=(6, 0))
        ttk.Checkbutton(box, text="Log counts axis",
                        variable=self.var_log_counts,
                        command=self.plot).pack(anchor="w", pady=(6, 0))

        # Export -----------------------------------------------------------
        box = self._section(side, "Export")
        box.columnconfigure(0, weight=1)
        box.columnconfigure(1, weight=1)
        ttk.Button(box, text="PHAII...",
                   command=lambda: self.export("phaii")).grid(
            row=0, column=0, sticky="ew", padx=(0, 3), pady=(0, 4))
        ttk.Button(box, text="PHA...",
                   command=lambda: self.export("pha")).grid(
            row=0, column=1, sticky="ew", padx=(3, 0), pady=(0, 4))
        ttk.Button(box, text="ASCII LC...",
                   command=lambda: self.export("ascii")).grid(
            row=1, column=0, sticky="ew", padx=(0, 3))
        ttk.Button(box, text="Occ. times...",
                   command=self.export_occultation).grid(
            row=1, column=1, sticky="ew", padx=(3, 0))

        # Footer -----------------------------------------------------------
        row = ttk.Frame(side)
        row.pack(fill="x", pady=(10, 0))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)
        ttk.Button(row, text="Log", command=self.show_log).grid(
            row=0, column=0, sticky="ew", padx=(0, 3))
        ttk.Button(row, text="About", command=self.show_about).grid(
            row=0, column=1, sticky="ew", padx=(3, 0))
        scroller.enable_wheel()

    def _build_plot_area(self):
        right = ttk.Frame(self, padding=(0, 8, 10, 4))
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        bar = ttk.Frame(right)
        bar.grid(row=0, column=0, sticky="ew")

        self.figure = Figure(figsize=(8.6, 6.4), dpi=100)
        self.figure.patch.set_facecolor("#ffffff")
        self.canvas = FigureCanvasTkAgg(self.figure, master=right)
        self.toolbar = NavigationToolbar2Tk(self.canvas, bar, pack_toolbar=False)
        self.toolbar.update()
        self.toolbar.pack(side="left")

        ttk.Label(bar, textvariable=self.var_xy, foreground=MUTED,
                  width=32).pack(side="right", padx=(6, 0))
        ttk.Label(bar, text="cursor", foreground=MUTED).pack(side="right")

        self.canvas.get_tk_widget().grid(row=1, column=0, sticky="nsew",
                                         pady=(4, 0))

        self.ax_lc = self.figure.add_subplot(2, 1, 1)
        self.ax_spec = self.figure.add_subplot(2, 1, 2)
        self.figure.subplots_adjust(left=0.085, right=0.975, top=0.925,
                                    bottom=0.085, hspace=0.28)

        self.canvas.mpl_connect("motion_notify_event", self._on_motion)

    def _build_status_bar(self):
        status = ttk.Frame(self)
        status.grid(row=1, column=0, columnspan=2, sticky="ew")
        ttk.Separator(status, orient="horizontal").pack(fill="x")
        inner = ttk.Frame(status, padding=(12, 4))
        inner.pack(fill="x")
        ttk.Label(inner, textvariable=self.var_status).pack(side="left")
        ttk.Label(inner, textvariable=self.var_detinfo,
                  foreground=MUTED).pack(side="right")

    def _bind_keys(self):
        bindings = [
            ("<Control-n>", lambda event: self.app.restart_options()),
            ("<Control-s>", lambda event: self.save_lu()),
            ("<Control-o>", lambda event: self.load_lu()),
            ("<Control-l>", lambda event: self.show_log()),
            ("<Control-q>", lambda event: self.app.quit()),
            ("<Control-Left>", lambda event: self.prev_det()),
            ("<Control-Right>", lambda event: self.next_det()),
            ("<Escape>", lambda event: self.cancel_selection()),
            ("<Return>", lambda event: self.finish_selection()),
        ]
        for sequence, handler in bindings:
            self.root.bind(sequence, handler)
            self._bindings.append(sequence)

    def destroy(self):
        for sequence in self._bindings:
            try:
                self.root.unbind(sequence)
            except tk.TclError:
                pass
        super().destroy()

    # -- data --------------------------------------------------------------
    def _refresh(self):
        if self._selecting:
            self.cancel_selection()
        self._load_det()
        self.plot()
        self._update_header()

    def _update_header(self):
        self.root.title(f"{APP_TITLE} - {self.opts.name}")
        bins = self.resolution or self._native_resolution()
        self.var_detinfo.set(
            f"{self._det_label(self.curDet)}   |   {bins:.3f} s bins   |   "
            f"{self._selection_count()} selection(s)"
        )
        self.lbl_detpos.configure(
            text=f"{self.dets.index(self.curDet) + 1} of {len(self.dets)} detectors")
        if self.dets:
            index = self.dets.index(self.curDet)
            self.cbo_det.current(index)
            self.var_det.set(self._det_label(self.curDet))
            self._det_var_menu.set(index)
        self.var_res.set(f"{bins:.3f}")

    def _on_det_combo(self, _event=None):
        index = self.cbo_det.current()
        if 0 <= index < len(self.dets):
            self.set_detector(self.dets[index])

    def set_detector(self, det):
        if det not in self.dets or det == self.curDet:
            return
        self.curDet = det
        self._refresh()
        self._set_status(f"Showing {self._det_label(det)}")

    def prev_det(self):
        index = self.dets.index(self.curDet)
        self.set_detector(self.dets[index - 1])

    def next_det(self):
        index = self.dets.index(self.curDet)
        self.set_detector(self.dets[(index + 1) % len(self.dets)])

    # -- cursor read-out ---------------------------------------------------
    def _on_motion(self, event):
        if event.inaxes is None or event.xdata is None or event.ydata is None:
            self.var_xy.set("")
            return
        self.var_xy.set(f"x = {event.xdata:,.3f}    y = {event.ydata:,.4g}")

    # -- selections --------------------------------------------------------
    def apply_rebin(self):
        text = self.var_res.get().strip()
        try:
            resolution = float(text)
        except ValueError:
            messagebox.showerror("Rebin", "Enter a bin width in seconds, "
                                          "for example 4.096.", parent=self)
            return
        if resolution <= 0:
            messagebox.showerror("Rebin", "The bin width must be positive.",
                                 parent=self)
            return
        native = self._native_resolution()
        if resolution < native:
            if not messagebox.askyesno(
                    "Rebin",
                    f"{resolution:g} s is smaller than the native "
                    f"{native:g} s bin width.\nThe data would be interpolated. "
                    "Continue anyway?", parent=self):
                return
        self.resolution = resolution
        self._refresh()
        self._set_status(f"Rebinned {self._det_label(self.curDet)} to "
                         f"{resolution:g} s bins.")

    def native_rebin(self):
        self.resolution = None
        self._refresh()
        self._set_status("Using the native bin width.")

    # -- extra plots -------------------------------------------------------
    def _set_status(self, message):
        self.var_status.set(message)

    def show_log(self):
        if self._log_window is not None:
            try:
                if self._log_window.winfo_exists():
                    self._log_window.lift()
                    return
            except tk.TclError:
                pass
        self._log_window = LogWindow(self, self.log)

    def show_about(self):
        messagebox.showinfo(
            "About OSV",
            f"{APP_TITLE}\n"
            f"osv v{__version__}  (orbsub {ORBSUB_VERSION})\n\n"
            "Background estimation for Fermi/GBM using the orbital "
            "subtraction technique.\n\n"
            "GUI: Python Tkinter + matplotlib (TkAgg).\n"
            "Science code: lib.orbsub and friends, unchanged.\n\n"
            "Orbsub is free software distributed under the GNU General Public "
            "License (v2 or later).\n\n"
            "If you use this code please cite De Santis, A. L. (2024), "
            "GBM Orbital Subtraction Tool, Zenodo,\n"
            "doi:10.5281/zenodo.17831671\n\n"
            "Original method: Fitzpatrick et al. (2011), arXiv:1111.3779.",
            parent=self)


# --------------------------------------------------------------------------
# Options window
# --------------------------------------------------------------------------
