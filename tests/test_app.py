"""Tests for the application-shell helpers that do not need a window."""
from __future__ import annotations

import types

import pytest

pytest.importorskip("tkinter")

from osv_gui.app import OSVApp, launcher_path  # noqa: E402


def test_launcher_path_points_at_the_repository_script():
    path = launcher_path()
    assert path.name == "osv.py"
    assert path.is_file()


def test_handle_missing_writes_download_script(workdir, monkeypatch,
                                               silent_dialogs):
    app = object.__new__(OSVApp)
    app.root = None
    app.last_opts = types.SimpleNamespace(spec_type="CSPEC",
                                          data_dir=str(workdir))
    files = types.SimpleNamespace(missingFiles={
        "pos": ["261207"],
        "cspec": {"261207": ["b0"]},
        "ctime": {},
    })
    result = types.SimpleNamespace(
        orbsub=types.SimpleNamespace(files=files))

    monkeypatch.chdir(workdir)
    app._handle_missing(result)

    script = workdir / "download.py"
    assert script.exists()
    text = script.read_text(encoding="utf-8")
    assert "getdata" in text
    assert "261207" in text
    assert repr(str(launcher_path())) in text
    assert silent_dialogs["ask"]           # offered to create the script
    assert silent_dialogs["info"]          # told the user where it is
