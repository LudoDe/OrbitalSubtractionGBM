"""Tests for the main window and its mixins (require Tk)."""
from __future__ import annotations

import types
from pathlib import Path

import pytest

pytest.importorskip("tkinter")

pytestmark = pytest.mark.gui


def click(view, axis, xdata, button=1):
    view._on_click(types.SimpleNamespace(button=button, inaxes=axis,
                                         xdata=xdata))


def test_initial_state(main_view):
    assert main_view.dets == ["n0", "b0"]
    assert main_view.curDet == "n0"
    assert list(main_view.cbo_det["values"])[0] == "n0 - NaI 0"
    assert main_view.ax_lc.get_title(loc="left").startswith("n0 - NaI 0")
    assert len(main_view.ax_lc.lines) >= 2
    assert len(main_view.ax_spec.lines) >= 2


def test_detector_navigation(main_view):
    main_view.next_det()
    assert main_view.curDet == "b0"
    assert main_view.var_det.get() == "b0 - BGO 0"
    main_view.next_det()
    assert main_view.curDet == "n0"          # wraps around
    main_view.prev_det()
    assert main_view.curDet == "b0"


def test_selection_roundtrip(main_view):
    main_view.start_selection()
    click(main_view, main_view.ax_lc, -20.0)
    click(main_view, main_view.ax_lc, 60.0)
    click(main_view, main_view.ax_spec, 20.0)
    click(main_view, main_view.ax_spec, 300.0)
    main_view.finish_selection()

    det = main_view.curDet
    assert len(main_view._LU[det]["lc"]) == 2
    assert len(main_view._LU[det]["spec"]) == 2
    assert main_view._LU[det]["lc"][0] < main_view._LU[det]["lc"][1]

    main_view.clear_selections()
    assert main_view._LU[det]["lc"] == []
    assert main_view._LU[det]["spec"] == []


def test_cancel_selection_discards(main_view):
    main_view.start_selection()
    click(main_view, main_view.ax_lc, 0.0)
    main_view.cancel_selection()
    assert main_view._LU[main_view.curDet]["lc"] == []
    assert main_view.btn_select.cget("text") == "Select region"


def test_rebin_and_native(main_view):
    main_view.var_res.set("10.24")
    main_view.apply_rebin()
    assert main_view.resolution == pytest.approx(10.24)
    assert len(main_view.t) < 60

    main_view.native_rebin()
    assert main_view.resolution is None
    assert len(main_view.t) == 60


def test_background_and_log_toggles(main_view):
    main_view.var_bkg_all.set(True)
    main_view.plot()
    assert len(main_view.ax_lc.lines) == 4
    main_view.var_bkg_all.set(False)
    main_view.plot()
    assert len(main_view.ax_lc.lines) == 2

    main_view.var_log_counts.set(True)
    main_view.plot()
    assert main_view.ax_lc.get_yscale() == "log"
    main_view.var_log_counts.set(False)
    main_view.plot()
    assert main_view.ax_lc.get_yscale() == "linear"


def test_save_and_load_selections(main_view, workdir, monkeypatch):
    from tkinter import filedialog

    path = workdir / "test.lu"
    monkeypatch.setattr(filedialog, "asksaveasfilename", lambda **k: str(path))
    monkeypatch.setattr(filedialog, "askopenfilename", lambda **k: str(path))

    det = main_view.curDet
    main_view._LU[det]["lc"] = [-10.0, 10.0]
    main_view.save_lu()
    assert path.exists()

    main_view._LU[det]["lc"] = []
    main_view.load_lu()
    assert main_view._LU[det]["lc"] == pytest.approx([-10.0, 10.0])


def test_ascii_export(main_view, workdir, monkeypatch):
    from tkinter import filedialog

    names = iter([workdir / "src.txt", workdir / "bkg.txt"])
    monkeypatch.setattr(filedialog, "asksaveasfilename",
                        lambda **k: str(next(names)))
    main_view.export("ascii")

    assert (workdir / "src.txt").exists()
    assert (workdir / "bkg.txt").exists()
    text = (workdir / "src.txt").read_text(encoding="utf-8")
    assert text.startswith("T_i")
    assert "Rate (Counts/s)" in text


def test_export_error_mentions_astropy(main_view, workdir, monkeypatch,
                                       silent_dialogs):
    from tkinter import filedialog

    names = iter([workdir / "src.txt", workdir / "bkg.txt"])
    monkeypatch.setattr(filedialog, "asksaveasfilename",
                        lambda **k: str(next(names)))

    det = main_view.curDet
    data = main_view.orbsub.data[det]

    def boom(*args, **kwargs):
        raise ValueError("module 'numpy' has no attribute 'in1d'")

    monkeypatch.setattr(data, "write_ascii", boom)
    main_view.export("ascii")

    assert silent_dialogs["error"]
    message = str(silent_dialogs["error"][-1])
    assert "astropy" in message.lower()


def test_extra_plot_windows(main_view):
    main_view.show_bkgsub()
    main_view.show_residuals()
    main_view.show_angles()
    main_view.show_pointing()
    for key in ("bkgsub", "residuals", "angles", "pointing"):
        assert key in main_view._windows
        assert main_view._windows[key].winfo_exists()


def test_missing_background_raises_clear_error(main_view):
    data = main_view.orbsub.data[main_view.curDet]
    saved = data.background
    data.background = {}
    try:
        with pytest.raises(RuntimeError, match="background estimate"):
            main_view._load_det()
    finally:
        data.background = saved


def test_log_window(main_view):
    main_view.show_log()
    assert main_view._log_window is not None
    assert main_view._log_window.winfo_exists()
    main_view.log.update("a new log line")
    main_view._log_window.destroy()


def test_status_message(main_view):
    main_view._set_status("hello")
    assert main_view.var_status.get() == "hello"


def test_energy_text(main_view):
    main_view.plot()
    assert "keV" in main_view._energy_text()
