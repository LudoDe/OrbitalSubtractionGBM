"""Plotting mixin for the main window."""
from __future__ import annotations

import numpy as np

import lib.util.util as util

from .theme import fmt_energy, pairs


class PlottingMixin:
    def _plot_style(self):
        cfg = self.pltCfg
        return {
            "src": cfg.get("srcLine", "green"),
            "bkg": cfg.get("bkgLine", "darkred"),
            "pre": cfg.get("preCol", "blue"),
            "pos": cfg.get("posCol", "orange"),
            "fill": cfg.get("srcFill", "blue"),
            "occ": cfg.get("occFill", "red"),
            "gti": cfg.get("gtiFill", "green"),
            "bg": "#ffffff",
            "fg": "#33373d",
            "grid": "#e3e6ea",
        }

    def _load_det(self):
        data = self.orbsub.data[self.curDet]
        background = getattr(data, "background", None)
        if not background or "all" not in background:
            raise RuntimeError(
                f"The background estimate for detector {self.curDet} is not "
                "available.  The orbital subtraction did not produce a "
                "background for this detector - check the log for the "
                "'No data found' messages and the selected tZero/offsets.")
        tzero = self.opts.tzero
        edges = np.asarray(data.data["src"][0], dtype=float) - tzero

        if self.resolution:
            resolution = float(self.resolution)
            x, self.src, self.srcExp, self.srcErr = util.rebin_gbm(
                edges, data.data["src"][1], data.data["src"][2],
                resolution=resolution)
            _, self.bkg, self.bkgExp, self.bkgErr = util.rebin_gbm(
                edges, data.background["all"], data.bkgExp["all"],
                resolution=resolution)
            _, bkg_pre, exp_pre, err_pre = util.rebin_gbm(
                edges, data.background["pre"], data.bkgExp["pre"],
                resolution=resolution)
            _, bkg_pos, exp_pos, err_pos = util.rebin_gbm(
                edges, data.background["pos"], data.bkgExp["pos"],
                resolution=resolution)
            self.t = (x[:, 1] - x[:, 0]) / 2.0 + x[:, 0]
            self.bkgAll = {"pre": bkg_pre, "preerr": err_pre,
                           "pos": bkg_pos, "poserr": err_pos}
            self.bkgExpPre, self.bkgExpPos = exp_pre, exp_pos
        else:
            self.t = (edges[:, 1] - edges[:, 0]) / 2.0 + edges[:, 0]
            self.src = data.data["src"][1]
            self.srcExp = data.data["src"][2]
            self.srcErr = data.data["src"][3]
            self.bkg = data.background["all"]
            self.bkgErr = data.background["allerr"]
            self.bkgExp = data.bkgExp["all"]
            self.bkgAll = data.background
            self.bkgExpPre = data.bkgExp["pre"]
            self.bkgExpPos = data.bkgExp["pos"]

        self.eEdgeMin = data.eEdgeMin
        self.eEdgeMax = data.eEdgeMax
        self.e, _, self.eExp = util.counts_spec(self.src, self.eEdgeMin,
                                                self.eEdgeMax)

        self.gti = None
        self.occTI = None
        position = getattr(self.orbsub, "pos", None)
        if getattr(self.opts, "doGTI", False) and position is not None:
            gtis = getattr(position, "gti", None) or {}
            if hasattr(gtis, "get"):
                self.gti = gtis.get(self.curDet)
            self.occTI = getattr(position, "occTI", None)

    # -- masks & plotting --------------------------------------------------
    def _update_masks(self):
        lu = self._LU.get(self.curDet, {"lc": [], "spec": []})
        lc_edges = list(pairs(lu.get("lc", [])))
        spec_edges = list(pairs(lu.get("spec", [])))

        if lc_edges:
            lc_mask = np.zeros(self.t.size, dtype=bool)
            for start, stop in lc_edges:
                lc_mask |= (self.t > start) & (self.t < stop)
            if not lc_mask.any():
                self._set_status("The light-curve selection contains no bins; "
                                 "using all data.")
                lc_mask = np.ones(self.t.size, dtype=bool)
        else:
            lc_mask = np.ones(self.t.size, dtype=bool)

        if spec_edges:
            spec_mask = np.zeros(self.eEdgeMin.size, dtype=bool)
            for start, stop in spec_edges:
                spec_mask |= (self.eEdgeMin >= start) & (self.eEdgeMax <= stop)
            if not spec_mask.any():
                self._set_status("The spectral selection contains no channels; "
                                 "using all channels.")
                spec_mask = np.ones(self.eEdgeMin.size, dtype=bool)
        else:
            spec_mask = np.ones(self.eEdgeMin.size, dtype=bool)

        self.lcMask = lc_mask
        self.specMask = spec_mask

    def _energy_text(self):
        if self.specMask is None or not self.specMask.any():
            return "all channels"
        low = self.eEdgeMin[self.specMask][0]
        high = self.eEdgeMax[self.specMask][-1]
        return f"{fmt_energy(low)}-{fmt_energy(high)} keV"

    def _style_axes(self):
        for axis in (self.ax_lc, self.ax_spec):
            axis.set_facecolor(self.pstyle["bg"])
            axis.set_axisbelow(True)
            axis.grid(True, color=self.pstyle["grid"], linewidth=0.6)
            for spine in axis.spines.values():
                spine.set_color(self.pstyle["fg"])
            axis.tick_params(labelsize=9, colors=self.pstyle["fg"])
        self.ax_spec.set_xscale("log")
        self.ax_spec.set_yscale("log")
        if self.var_log_counts.get():
            self.ax_lc.set_yscale("log")
        else:
            self.ax_lc.set_yscale("linear")

    def plot(self):
        """Redraw both panels for the current detector and selections."""
        if self.t is None:
            return
        self._update_masks()
        self.ax_lc.clear()
        self.ax_spec.clear()
        self._style_axes()

        style = self.pstyle
        spec_mask = self.specMask
        lc_mask = self.lcMask

        with np.errstate(divide="ignore", invalid="ignore"):
            lc_src = self.src[:, spec_mask].sum(axis=1) / self.srcExp
            lc_bkg = self.bkg[:, spec_mask].sum(axis=1) / self.bkgExp

        line_src, = self.ax_lc.step(self.t, lc_src, where="mid",
                                    color=style["src"], linewidth=1.3,
                                    label="Source")
        line_bkg, = self.ax_lc.step(self.t, lc_bkg, where="mid",
                                    color=style["bkg"], linewidth=1.3,
                                    label="Background")
        handles = [line_src, line_bkg]

        if self.var_bkg_all.get():
            with np.errstate(divide="ignore", invalid="ignore"):
                pre = self.bkgAll["pre"][:, spec_mask].sum(axis=1) / self.bkgExpPre
                post = self.bkgAll["pos"][:, spec_mask].sum(axis=1) / self.bkgExpPos
            line_pre, = self.ax_lc.step(self.t, pre, where="mid",
                                        color=style["pre"], linewidth=1.0,
                                        label="Pre-orbit background")
            line_post, = self.ax_lc.step(self.t, post, where="mid",
                                         color=style["pos"], linewidth=1.0,
                                         label="Post-orbit background")
            handles += [line_pre, line_post]

        # Spectrum: pad the curves by half a bin so the step plot covers the
        # full energy range (same trick as the wx version).
        exp_sum = float(self.srcExp[lc_mask].sum()) or 1.0
        exp_sum_bkg = float(self.bkgExp[lc_mask].sum()) or 1.0
        with np.errstate(divide="ignore", invalid="ignore"):
            spec_src = self.src[lc_mask, :].sum(axis=0) / self.eExp / exp_sum
            spec_bkg = self.bkg[lc_mask, :].sum(axis=0) / self.eExp / exp_sum_bkg

        x = np.concatenate(([self.eEdgeMin[0]], np.asarray(self.e, float),
                            [self.eEdgeMax[-1]]))
        y_src = np.concatenate(([spec_src[0]], spec_src, [spec_src[-1]]))
        y_bkg = np.concatenate(([spec_bkg[0]], spec_bkg, [spec_bkg[-1]]))
        spec_line_src, = self.ax_spec.step(x, y_src, where="mid",
                                           color=style["src"], linewidth=1.3,
                                           label="Source")
        spec_line_bkg, = self.ax_spec.step(x, y_bkg, where="mid",
                                           color=style["bkg"], linewidth=1.3,
                                           label="Background")
        spec_handles = [spec_line_src, spec_line_bkg]

        # Axis limits -------------------------------------------------------
        low = float(self.opts.tRange[0]) - 150.0
        high = float(self.opts.tRange[1]) + 150.0
        self.ax_lc.set_xlim(low, high)

        values = np.concatenate([lc_src[np.isfinite(lc_src)],
                                 lc_bkg[np.isfinite(lc_bkg)]])
        if values.size:
            y_min = float(values.min())
            y_max = float(values.max())
            if self.var_log_counts.get():
                positive = values[values > 0]
                y_min = max(float(positive.min()) * 0.7, 1e-3) if positive.size else 1e-3
                y_max = max(y_max * 1.25, y_min * 10.0)
            else:
                span = (y_max - y_min) or 1.0
                y_min -= 0.1 * span
                y_max += 0.1 * span
            self.ax_lc.set_ylim(y_min, y_max)

        self.ax_spec.set_xlim(self.eEdgeMin[spec_mask][0],
                              self.eEdgeMax[spec_mask][-1])
        spec_values = np.concatenate([
            y_src[np.isfinite(y_src) & (y_src > 0)],
            y_bkg[np.isfinite(y_bkg) & (y_bkg > 0)],
        ])
        if spec_values.size:
            self.ax_spec.set_ylim(float(spec_values.min()) * 0.5,
                                  float(spec_values.max()) * 2.0)

        # Highlighted selections -------------------------------------------
        for label, axis in (("lc", self.ax_lc), ("spec", self.ax_spec)):
            for start, stop in pairs(self._LU[self.curDet].get(label, [])):
                axis.axvspan(start, stop, color=style["fill"], alpha=0.16,
                             linewidth=0, zorder=0)

        self._draw_time_intervals()

        # Labels and legends -----------------------------------------------
        self.ax_lc.set_ylabel("Counts / s", fontsize=9, color=style["fg"])
        self.ax_lc.set_xlabel("Time since tZero (s)", fontsize=9,
                              color=style["fg"])
        self.ax_spec.set_ylabel("Counts / s / keV", fontsize=9, color=style["fg"])
        self.ax_spec.set_xlabel("Energy (keV)", fontsize=9, color=style["fg"])

        self.ax_lc.legend(handles=handles, loc="upper right", fontsize=8,
                          framealpha=0.8)
        self.ax_spec.legend(handles=spec_handles, loc="upper right", fontsize=8,
                            framealpha=0.8)

        bins = self.resolution or self._native_resolution()
        title = (f"{self._det_label(self.curDet)}   |   {bins:.3f} s bins   |   "
                 f"{self._energy_text()}")
        self.ax_lc.set_title(title, loc="left", fontsize=10.5,
                             fontweight="bold", color=style["fg"])

        self.canvas.draw_idle()

    def _draw_time_intervals(self):
        position = getattr(self.orbsub, "pos", None)
        if position is None:
            return
        tzero = float(self.opts.tzero)
        low, high = float(self.opts.tRange[0]), float(self.opts.tRange[1])

        intervals = []
        if self.occTI:
            intervals.append((self.occTI, self.pstyle["occ"]))
        if self.gti:
            intervals.append((self.gti, self.pstyle["gti"]))

        for interval, colour in intervals:
            try:
                starts = np.asarray(interval[0], dtype=float)
                stops = np.asarray(interval[1], dtype=float)
            except (TypeError, ValueError, IndexError):
                continue
            for start, stop in zip(starts, stops):
                start -= tzero
                stop -= tzero
                if stop < low or start > high:
                    continue
                self.ax_lc.axvspan(max(start, low), min(stop, high),
                                   color=colour, alpha=0.18, linewidth=0)

    # -- detector handling -------------------------------------------------
