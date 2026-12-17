"""Tests for the options window (require Tk)."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("tkinter")

from osv_gui.options import OptionsView  # noqa: E402

pytestmark = pytest.mark.gui

TZERO = 700000000.0
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def view(tk_root, dummy_app, opts):
    widget = OptionsView(tk_root, dummy_app, opts)
    try:
        yield widget
    finally:
        widget.destroy()


def test_defaults_are_loaded(view, opts):
    assert Path(view.var_dir.get()) == Path(os.path.abspath(opts.data_dir))
    assert view.var_tmin.get() == "-50.0"
    assert view.var_tmax.get() == "200.0"
    assert view.var_offsets.get() == "30"
    assert view.var_spec.get() == "CSPEC"
    # only the detectors present in opts.dets are ticked
    assert view.det_vars["n0"].get()
    assert view.det_vars["b0"].get()
    assert not view.det_vars["n1"].get()


def test_all_none_buttons(view):
    view._set_all_dets(True)
    assert all(var.get() for var in view.det_vars.values())
    view._set_all_dets(False)
    assert not any(var.get() for var in view.det_vars.values())


def test_convert_date(view):
    view.var_date.set("2023-05-15 14:30:22.5")
    view.convert_date()
    assert float(view.var_met.get()) == pytest.approx(705853822.5)
    assert "Converted" in view.var_date_msg.get()


def test_convert_bad_date(view):
    view.var_date.set("not-a-date")
    view.convert_date()
    assert "Converted" not in view.var_date_msg.get()


def test_validation_rejects_bad_time(view, dummy_app, silent_dialogs):
    view.var_met.set("not-a-number")
    view.start()
    assert dummy_app.started is None
    assert silent_dialogs["error"]


def test_validation_rejects_missing_directory(view, dummy_app, silent_dialogs):
    view.var_met.set(str(TZERO))
    view.var_dir.set(str(ROOT / "does-not-exist"))
    view.start()
    assert dummy_app.started is None
    assert any("Data directory" in str(call) for call in silent_dialogs["error"])


def test_valid_options_start_the_analysis(view, dummy_app, opts):
    view.var_met.set(str(TZERO))
    view.var_tmin.set("-50")
    view.var_tmax.set("200")
    view.var_offsets.set("30")
    view.var_ra.set("")
    view.var_dec.set("")
    for det, var in view.det_vars.items():
        var.set(det in ("n0", "b0"))
    view.start()

    assert dummy_app.started is opts
    assert opts._raw_tRange == [-50.0, 200.0]
    assert opts.tRange[0] < 0 < opts.tRange[1]
    assert opts.name
    assert opts.dets == ["n0", "b0"]
    assert opts.doGeom is False
    assert opts._checked is True


def test_reset_restores_defaults(view):
    view.var_met.set("123")
    view.reset()
    assert view.var_met.get() == ""
    assert all(var.get() for var in view.det_vars.values())


def test_browse_directory(view, workdir, monkeypatch):
    from tkinter import filedialog

    monkeypatch.setattr(filedialog, "askdirectory", lambda **kwargs: str(workdir))
    view.browse_dir()
    assert Path(view.var_dir.get()) == workdir
