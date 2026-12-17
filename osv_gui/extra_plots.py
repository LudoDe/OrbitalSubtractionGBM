"""Detector-angle, pointing, background-subtracted LC and residual plots."""
from __future__ import annotations

import numpy as np
from tkinter import messagebox

from .widgets import FigureWindow


class ExtraPlotsMixin:
    def _open_window(self, key, title, figsize, note=""):
        old = self._windows.get(key)
        if old is not None:
            try:
                if old.winfo_exists():
                    old.destroy()
            except tk.TclError:
                pass
        window = FigureWindow(self, title, figsize=figsize, note=note)
        self._windows[key] = window
        return window

    def _style_small_axis(self, axis):
        axis.set_facecolor(self.pstyle["bg"])
        axis.set_axisbelow(True)
        axis.grid(True, color=self.pstyle["grid"], linewidth=0.6)
        for spine in axis.spines.values():
            spine.set_color(self.pstyle["fg"])
        axis.tick_params(labelsize=8, colors=self.pstyle["fg"])

    def _check_position(self):
        if getattr(self.orbsub, "pos", None) is None:
            messagebox.showinfo(
                "Source coordinates needed",
                "This plot needs the spacecraft pointing, which is only "
                "computed when source RA/Dec are given.\n\nRestart OSV and "
                "enter the source coordinates in the options window.",
                parent=self)
            return False
        return True

    def show_angles(self):
        if not self._check_position():
            return
        position = self.orbsub.pos
        times = np.asarray(position.times["src"], dtype=float) - self.opts.tzero
        angles = position.det_angles
        detectors = sorted(angles)
        columns = 2
        rows = (len(detectors) + columns - 1) // columns

        window = self._open_window("angles", "Detector angles", (9.5, 9.0))
        figure = window.figure
        axes = figure.subplots(rows, columns, sharex=True, squeeze=False)
        for axis, det in zip(axes.flat, detectors):
            values = np.asarray(angles[det], dtype=float)
            limit = 90.0 if det.startswith("b") else 60.0
            axis.plot(times, values, color=self.pstyle["src"], linewidth=0.9)
            axis.fill_between(times, 0.0, values, where=values <= limit,
                              color=self.pstyle["fill"], alpha=0.25,
                              linewidth=0)
            axis.set_ylim(0, 180)
            axis.set_yticks([0, 90, 180])
            axis.text(0.03, 0.80, self._det_label(det), transform=axis.transAxes,
                      fontsize=8)
            axis.tick_params(labelbottom=False)
            self._style_small_axis(axis)
        for axis in axes[-1, :]:
            axis.tick_params(labelbottom=True)
        figure.supxlabel("Time since tZero (s)", fontsize=9)
        figure.supylabel("Angular separation (deg)", fontsize=9)
        figure.subplots_adjust(left=0.075, right=0.98, top=0.975, bottom=0.055,
                               hspace=0.08, wspace=0.18)
        window.canvas.draw_idle()

    def show_pointing(self):
        if not self._check_position():
            return
        position = self.orbsub.pos
        times = position.times
        pointing = position.pointing

        window = self._open_window("pointing", "Spacecraft pointing", (9.0, 5.0))
        axis = window.figure.add_subplot(111)

        src_times = np.asarray(times["src"], dtype=float)
        style_cycle = ["--", "-.", ":"]
        index = 0
        for key in sorted(pointing):
            if key == "src" or key not in times:
                continue
            region_times = np.asarray(times[key], dtype=float)
            if region_times.size == 0:
                continue
            shifted = region_times + (src_times[0] - region_times[0]) - self.opts.tzero
            colour = self.pstyle["pre"] if "pre" in key else self.pstyle["pos"]
            axis.plot(shifted, np.asarray(pointing[key], dtype=float),
                      label=key, color=colour,
                      linestyle=style_cycle[index % len(style_cycle)],
                      linewidth=1.0)
            index += 1
        axis.plot(src_times - self.opts.tzero,
                  np.asarray(pointing["src"], dtype=float),
                  label="source", color=self.pstyle["src"], linewidth=1.4)

        axis.set_xlabel("Time since tZero (s)", fontsize=9)
        axis.set_ylabel("Angular separation from source (deg)", fontsize=9)
        axis.legend(loc="best", fontsize=8, framealpha=0.8)
        self._style_small_axis(axis)
        window.figure.subplots_adjust(left=0.10, right=0.98, top=0.96, bottom=0.11)
        window.canvas.draw_idle()

    def _net_rates(self):
        spec_mask = self.specMask
        with np.errstate(divide="ignore", invalid="ignore"):
            src_counts = np.asarray(self.src[:, spec_mask].sum(axis=1), dtype=float)
            bkg_counts = np.asarray(self.bkg[:, spec_mask].sum(axis=1), dtype=float)
            src_rate = src_counts / self.srcExp
            bkg_rate = bkg_counts / self.bkgExp
            src_err = np.sqrt(src_counts) / self.srcExp
            bkg_err = np.sqrt(bkg_counts) / self.bkgExp
        net = src_rate - bkg_rate
        err = np.sqrt(src_err ** 2 + bkg_err ** 2)
        return net, err, src_rate, bkg_rate, src_err, bkg_err

    @staticmethod
    def _set_time_axis(axis, x):
        left, right = float(x[0]), float(x[-1])
        if right <= left:            # a single selected bin
            left, right = left - 1.0, right + 1.0
        axis.set_xlim(left, right)

    def show_bkgsub(self):
        net, err, _, _, _, _ = self._net_rates()
        mask = self.lcMask
        x = self.t[mask]
        if not x.size:
            return

        window = self._open_window(
            "bkgsub", f"Background-subtracted light curve - {self.curDet}",
            (9.0, 5.0), note=self._energy_text())
        axis = window.figure.add_subplot(111)

        axis.step(x, net[mask], where="mid", color=self.pstyle["src"],
                  linewidth=1.2, label="Net rate")
        axis.errorbar(x, net[mask], yerr=err[mask], fmt="none",
                      ecolor=self.pstyle["src"], alpha=0.5, capsize=0)
        axis.axhline(0.0, color="#444444", linewidth=0.9, linestyle="-")
        positive_err = err[mask][np.isfinite(err[mask]) & (err[mask] > 0)]
        if positive_err.size:
            sigma = 3.0 * float(np.median(positive_err))
            axis.axhline(sigma, color="#c0392b", linewidth=0.9, linestyle="--",
                         label="3 sigma")
            axis.axhline(-sigma, color="#c0392b", linewidth=0.9, linestyle="--")

        self._set_time_axis(axis, x)
        axis.set_xlabel("Time since tZero (s)", fontsize=9)
        axis.set_ylabel("Rate (counts / s)", fontsize=9)
        axis.legend(loc="upper right", fontsize=8, framealpha=0.8)
        self._style_small_axis(axis)
        window.figure.subplots_adjust(left=0.11, right=0.98, top=0.94, bottom=0.12)
        window.canvas.draw_idle()

    def show_residuals(self):
        net, _, _, bkg_rate, _, _ = self._net_rates()
        with np.errstate(divide="ignore", invalid="ignore"):
            residuals = net / np.sqrt(bkg_rate)
        residuals[~np.isfinite(residuals)] = 0.0
        mask = self.lcMask
        x = self.t[mask]
        if not x.size:
            return

        window = self._open_window(
            "residuals", f"Residuals - {self.curDet}", (9.0, 5.0),
            note=self._energy_text())
        axis = window.figure.add_subplot(111)

        axis.step(x, residuals[mask], where="mid", color=self.pstyle["src"],
                  linewidth=1.2, label="(s - b) / sqrt(b)")
        axis.axhline(0.0, color="#444444", linewidth=0.9)
        axis.axhline(3.0, color="#c0392b", linewidth=0.9, linestyle="--")
        axis.axhline(-3.0, color="#c0392b", linewidth=0.9, linestyle="--")
        self._set_time_axis(axis, x)
        axis.set_xlabel("Time since tZero (s)", fontsize=9)
        axis.set_ylabel("(source - background) / sqrt(background)", fontsize=9)
        axis.legend(loc="upper right", fontsize=8, framealpha=0.8)
        self._style_small_axis(axis)
        window.figure.subplots_adjust(left=0.11, right=0.98, top=0.94, bottom=0.12)
        window.canvas.draw_idle()

    # -- export ------------------------------------------------------------
