"""FITS / ASCII / occultation exports."""
from __future__ import annotations

import copy
import os
import traceback
from tkinter import filedialog, messagebox

import numpy as np


class ExportMixin:
    def _export_opts(self):
        """Return an options object with numeric coordinates for FITS headers."""
        coords = list(getattr(self.opts, "coords", ["", ""]))
        if coords and coords[0] != "" and coords[1] != "":
            return self.opts
        clone = copy.copy(self.opts)
        clone.coords = [0.0, 0.0]
        self.log.update("No source coordinates were given; writing RA=0, DEC=0 "
                        "to the output headers.")
        return clone

    def _ask_names(self, kind):
        extensions = {"phaii": ("PHA", "BAK"),
                      "pha": ("PHA1", "BAK1"),
                      "ascii": ("src", "bkg")}[kind]
        stem = f"glg_osv-{str(self.opts.spec_type).lower()}_{self.opts.name}_{self.curDet}"
        names = []
        for extinction, what in zip(extensions, ("source", "background")):
            path = filedialog.asksaveasfilename(
                parent=self, title=f"Save {what} file", initialdir=os.getcwd(),
                initialfile=f"{stem}.{extinction}",
                defaultextension=f".{extinction}",
                filetypes=[(f"{extinction} files", f"*.{extinction}"),
                           ("All files", "*.*")],
            )
            if not path:
                return None
            names.append(path)
        return names

    def export(self, kind):
        names = self._ask_names(kind)
        if not names:
            return
        opts = self._export_opts()
        data = self.orbsub.data[self.curDet]

        self.config(cursor="watch")
        self.root.config(cursor="watch")
        self.update_idletasks()
        try:
            if kind == "phaii":
                data.write_phaii(opts, names=names)
            elif kind == "pha":
                data.write_pha(opts, names=names, lcMask=self.lcMask)
            else:
                data.write_ascii(opts, names=names, lcMask=self.lcMask,
                                 specMask=self.specMask)
        except Exception as exc:
            message = str(exc)
            advice = ""
            if "numpy" in message.lower() or "astropy" in message.lower():
                advice = (
                    "\n\nThis usually means astropy is too old for the "
                    "installed numpy version.\nUpgrade it with:\n"
                    "    python -m pip install -U astropy\n"
                    "(astropy >= 7 works with both numpy 1.x and 2.x.)"
                )
            messagebox.showerror("Export failed", message + advice, parent=self)
            self.log.update(f"Export failed: {exc}\n{traceback.format_exc()}")
            return
        finally:
            self.config(cursor="")
            self.root.config(cursor="")

        messagebox.showinfo("Export complete",
                            "Wrote:\n  " + "\n  ".join(names), parent=self)
        self.log.update("Wrote " + ", ".join(names))
        self._set_status("Export complete.")

    def export_occultation(self):
        position = getattr(self.orbsub, "pos", None)
        if position is None or not getattr(position, "occTI", None):
            messagebox.showinfo(
                "Occultation times",
                "No occultation intervals are available.  They are computed "
                "only when source RA/Dec are given in the options window.",
                parent=self)
            return
        default = f"glg_osv_occultation_{self.opts.name}.txt"
        path = filedialog.asksaveasfilename(
            parent=self, title="Export occultation intervals",
            initialdir=os.getcwd(), initialfile=default,
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            self._write_occultation_file(path)
        except OSError as exc:
            messagebox.showerror("Export failed", f"{exc}", parent=self)
            return
        self.log.update(f"Occultation intervals written to {path}")
        messagebox.showinfo("Export complete", f"Wrote:\n  {path}", parent=self)

    def _write_occultation_file(self, path):
        starts = np.asarray(self.orbsub.pos.occTI[0], dtype=float)
        stops = np.asarray(self.orbsub.pos.occTI[1], dtype=float)
        coords = getattr(self.opts, "coords", ["", ""])
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("# Occultation Time Intervals\n")
            handle.write(f"# Source: {self.opts.name}\n")
            if coords[0] != "" and coords[1] != "":
                handle.write(f"# Coordinates: RA={float(coords[0]):.6f}, "
                             f"DEC={float(coords[1]):.6f}\n")
            handle.write(f"# Time zero (MET): {float(self.opts.tzero):.6f}\n")
            handle.write("# Columns: Start_Time(MET) End_Time(MET) Duration(s) "
                         "Start_Time(rel_to_tzero) End_Time(rel_to_tzero)\n")
            handle.write("#\n")
            for start, stop in zip(starts, stops):
                handle.write(f"{start:.6f} {stop:.6f} {stop - start:.6f} "
                             f"{start - self.opts.tzero:.6f} "
                             f"{stop - self.opts.tzero:.6f}\n")
            handle.write(f"\n# Total occultation intervals: {starts.size}\n")
            handle.write(f"# Total occultation time: {np.sum(stops - starts):.6f} s\n")

    # -- misc --------------------------------------------------------------
