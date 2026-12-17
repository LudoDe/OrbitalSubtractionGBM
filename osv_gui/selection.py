"""Region selection and .lu look-up table handling."""
from __future__ import annotations

import os
import pickle
from tkinter import filedialog, messagebox

from lib.config.lookupConfig import getLUCfg

from .theme import pairs


def normalise_lu(lu, dets):
    """Return ``{det: {"lc": [...], "spec": [...], "gti": [...]}}``."""
    clean = {}
    for det in dets:
        entry = lu.get(det, {}) if hasattr(lu, "get") else {}
        clean[det] = {}
        for key in ("lc", "spec", "gti"):
            values = entry.get(key, []) if hasattr(entry, "get") else []
            numbers = []
            for value in values or []:
                try:
                    numbers.append(float(value))
                except (TypeError, ValueError):
                    continue
            clean[det][key] = numbers
    return clean


class SelectionMixin:
    def _init_lu(self):
        loaded = False
        if getattr(self.opts, "autoLoadLU", False):
            path = os.path.join(os.getcwd(), f"{self.opts.name}_OSV_V00.lu")
            if os.path.isfile(path):
                try:
                    with open(path, "rb") as handle:
                        lu = pickle.load(handle)
                    loaded = True
                    self.log.update(f"Loaded selections from {path}")
                except Exception as exc:
                    self.log.update(f"Could not load {path}: {exc}")
        if not loaded:
            lu = getLUCfg(self.opts.autoLoadLU, False)
        self._LU = self._normalise_lu(lu)

    def _normalise_lu(self, lu):
        return normalise_lu(lu, self.dets)

    def _selection_count(self):
        lu = self._LU.get(self.curDet, {})
        return (len(lu.get("lc", [])) // 2 + len(lu.get("spec", [])) // 2)

    # -- menu --------------------------------------------------------------
    def toggle_selection(self):
        if self._selecting:
            self.finish_selection()
        else:
            self.start_selection()

    def start_selection(self):
        if self._selecting:
            return
        self._selecting = True
        self._sel = {"lc": [], "spec": []}
        self._clear_vlines()
        self._cid = self.canvas.mpl_connect("button_press_event", self._on_click)
        self.btn_select.configure(text="Finish selection")
        self._set_status(
            "Click the light curve and/or the spectrum to mark the edges of the "
            "region you want to keep.  Click outside the plots, right-click or "
            "press Enter to apply; Escape cancels.")

    def _on_click(self, event):
        if not self._selecting:
            return
        if event.button == 3 or event.inaxes is None:
            self.finish_selection()
            return
        if event.xdata is None:
            return
        if event.inaxes is self.ax_lc:
            label = "lc"
        elif event.inaxes is self.ax_spec:
            label = "spec"
        else:
            return
        self._sel[label].append(float(event.xdata))
        line = event.inaxes.axvline(event.xdata, color="#222222",
                                    linewidth=1.0, linestyle="--")
        self._vlines.append(line)
        self.canvas.draw_idle()
        self._set_status(
            f"{len(self._sel[label])} edge(s) marked on the "
            f"{'light curve' if label == 'lc' else 'spectrum'}. "
            "Click outside the plots or press Enter when done.")

    def finish_selection(self):
        if not self._selecting:
            return
        self._selecting = False
        if self._cid is not None:
            try:
                self.canvas.mpl_disconnect(self._cid)
            except (ValueError, tk.TclError):
                pass
            self._cid = None
        self._clear_vlines()
        self.btn_select.configure(text="Select region")

        added = []
        for label in ("lc", "spec"):
            values = self._sel.get(label, [])
            if len(values) % 2:
                values = values[:-1]
            if not values:
                continue
            try:
                edges = self.orbsub.data[self.curDet].getNearestBinEdges(
                    values, label, self.opts.tzero)
            except Exception as exc:
                self.log.update(f"Could not snap {label} selection to bins: {exc}")
                continue
            if edges:
                self._LU[self.curDet][label].extend(float(edge) for edge in edges)
                pretty = ", ".join(f"{start:.2f}-{stop:.2f} s"
                                   if label == "lc" else
                                   f"{start:.2f}-{stop:.2f} keV"
                                   for start, stop in pairs(edges))
                added.append(f"{label}: {pretty}")

        self._sel = {"lc": [], "spec": []}
        if added:
            message = "Selection added - " + "; ".join(added)
            self.log.update(message)
            self._set_status(message)
        else:
            self._set_status("No complete selection was made.")
        self.plot()
        self._update_header()

    def cancel_selection(self):
        if not self._selecting:
            return
        self._selecting = False
        if self._cid is not None:
            try:
                self.canvas.mpl_disconnect(self._cid)
            except (ValueError, tk.TclError):
                pass
            self._cid = None
        self._clear_vlines()
        self._sel = {"lc": [], "spec": []}
        self.btn_select.configure(text="Select region")
        self.canvas.draw_idle()
        self._set_status("Selection cancelled.")

    def _clear_vlines(self):
        for line in self._vlines:
            try:
                line.remove()
            except Exception:
                pass
        self._vlines = []

    def clear_selections(self):
        self._LU[self.curDet]["lc"] = []
        self._LU[self.curDet]["spec"] = []
        self.log.update(f"Cleared selections for {self.curDet}")
        self.plot()
        self._update_header()
        self._set_status("Selections cleared.")

    def save_lu(self):
        default = f"{self.opts.name}_OSV_V00.lu"
        path = filedialog.asksaveasfilename(
            parent=self, title="Save selections", initialdir=os.getcwd(),
            initialfile=default, defaultextension=".lu",
            filetypes=[("OSV selection files", "*.lu"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "wb") as handle:
                pickle.dump(self._LU, handle)
        except OSError as exc:
            messagebox.showerror("Save selections",
                                 f"Could not write the file:\n{exc}", parent=self)
            return
        self.log.update(f"Selections saved to {path}")
        self._set_status(f"Selections saved to {path}")

    def load_lu(self):
        default = f"{self.opts.name}_OSV_V00.lu"
        path = filedialog.askopenfilename(
            parent=self, title="Load selections", initialdir=os.getcwd(),
            initialfile=default,
            filetypes=[("OSV selection files", "*.lu"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "rb") as handle:
                lu = pickle.load(handle)
        except Exception as exc:
            messagebox.showerror("Load selections",
                                 f"Could not read the file:\n{exc}", parent=self)
            return
        self._LU = self._normalise_lu(lu)
        self.log.update(f"Selections loaded from {path}")
        self.plot()
        self._update_header()
        self._set_status(f"Selections loaded from {path}")

    # -- rebin -------------------------------------------------------------
