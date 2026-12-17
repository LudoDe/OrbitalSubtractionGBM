"""Tests for the GUI-free analysis pipeline and download-script writer."""
from __future__ import annotations

import types

import numpy as np
import pytest

import osv_gui.analysis as analysis
from osv_gui.analysis import (create_download_script, format_missing,
                              run_analysis)

STATE = {}


class RecordingLog:
    """Tk-free stand-in for osv_gui.logging_utils.Logger."""

    def __init__(self):
        self.text = ""

    def update(self, message):
        if message and not message.endswith("\n"):
            message += "\n"
        self.text += message


class FakeOrbSub:
    def __init__(self, opts):
        self.opts = opts
        self.files = types.SimpleNamespace(
            error=STATE.get("missing", False),
            errMes="missing data files",
        )
        self.perMes = "period ok"
        self.perErrMes = "period error"
        self.gtiMes = "gti ok"
        self.gtiErrMes = "gti error"
        self.occMes = "occ ok"
        self.occErrMes = "occ error"
        self.orbErrMes = "orb error"
        self.data = {}

    def find_files(self):
        if STATE.get("raise"):
            raise RuntimeError("boom")

    def calc_period(self):
        return not STATE.get("period_fail", False)

    def get_gti(self):
        return not STATE.get("gti_fail", False)

    def get_steps(self):
        return not STATE.get("occ_fail", False)

    def do_orbsub(self):
        if STATE.get("orb_fail", False):
            return False
        background = {} if STATE.get("no_background") else {"all": np.zeros(2)}
        self.data = {"n0": types.SimpleNamespace(background=background)}
        return True


@pytest.fixture
def fake_orbsub(monkeypatch):
    STATE.clear()
    monkeypatch.setattr(analysis, "OrbSub", FakeOrbSub)
    return STATE


def run(opts):
    log = RecordingLog()
    return run_analysis(opts, log), log


def test_run_analysis_success(opts, fake_orbsub):
    result, log = run(opts)
    assert result.status == "ok"
    assert result.orbsub is not None
    assert "Orbital subtraction finished successfully" in log.text
    assert "period ok" in log.text and "gti ok" in log.text


@pytest.mark.parametrize(
    "state,status,fragment",
    [
        ({"missing": True}, "missing", "missing data files"),
        ({"period_fail": True}, "period", "period error"),
        ({"gti_fail": True}, "gti", "gti error"),
        ({"occ_fail": True}, "occ", "occ error"),
        ({"orb_fail": True}, "orbsub", "orb error"),
        ({"no_background": True}, "orbsub", "background estimate for detector n0"),
    ],
)
def test_run_analysis_failure_modes(opts, fake_orbsub, state, status, fragment):
    fake_orbsub.update(state)
    result, _ = run(opts)
    assert result.status == status
    assert fragment in result.message


def test_run_analysis_unexpected_exception_is_reported(opts, fake_orbsub):
    fake_orbsub["raise"] = True
    result, log = run(opts)
    assert result.status == "error"
    assert "RuntimeError: boom" in result.message
    assert "Traceback" in log.text


def test_run_analysis_without_geometry(opts, fake_orbsub):
    opts.doGeom = False
    result, log = run(opts)
    assert result.status == "ok"
    assert "gti ok" not in log.text
    assert "occ ok" not in log.text


def test_format_missing_cspec():
    files = types.SimpleNamespace(missingFiles={
        "pos": ["261207", "261209"],
        "cspec": {"261207": ["b0"], "261209": ["b0", "b1"]},
        "ctime": {},
    })
    message = format_missing(files, "D:/data", "CSPEC")
    assert "D:/data" in message
    assert "261207" in message and "261209" in message
    assert "b0" in message and "b1" in message
    assert "Missing CSPEC files" in message
    assert "HEASARC" in message


def test_format_missing_ctime():
    files = types.SimpleNamespace(missingFiles={
        "pos": [], "cspec": {}, "ctime": {"261210": ["n0"]},
    })
    message = format_missing(files, "data", "CTIME")
    assert "Missing CTIME files" in message
    assert "261210: n0" in message


def test_create_download_script(workdir):
    files = types.SimpleNamespace(missingFiles={
        "pos": ["261207"],
        "cspec": {"261207": ["b0"], "261208": []},
        "ctime": {},
    })
    entry = workdir / "osv.py"
    script = create_download_script(files, "CSPEC", workdir, entry,
                                    path=workdir / "download.py")
    assert script == (workdir / "download.py").resolve()
    text = script.read_text(encoding="utf-8")
    assert "getdata" in text
    assert "261207" in text
    assert "--poshist" in text
    assert "--cspec" in text
    assert "'b0'" in text
    assert "261208" not in text
    assert "osv.py" in text
    compile(text, str(script), "exec")
    # The generated script refers to the new entry point, not the legacy one.
    assert "proposed" not in text


def test_create_download_script_ctime_only(workdir):
    files = types.SimpleNamespace(missingFiles={
        "pos": [], "cspec": {}, "ctime": {"261210": ["n0"]},
    })
    script = create_download_script(files, "CTIME", workdir,
                                    workdir / "osv.py",
                                    path=workdir / "download.py")
    text = script.read_text(encoding="utf-8")
    assert "--ctime" in text
    assert "--poshist" not in text


def test_calc_background_reports_missing_region():
    """A region without data must raise a clear error (not UnboundLocalError)."""
    from lib.orbsub_classes import Pha_data

    pha = object.__new__(Pha_data)
    pha.detector = "b1"
    pha.data = {
        "src": [np.zeros((2, 2)), np.ones((2, 2)), np.ones(2), np.ones((2, 2))],
        "pre30": False,
        "pos30": False,
    }
    with pytest.raises(ValueError, match="pre-orbit background region"):
        pha.calc_background(["30"])

