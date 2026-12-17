"""Shared pytest fixtures: synthetic GBM data, a Tk root and quiet dialogs."""
from __future__ import annotations

import sys
import tempfile
import types
import uuid
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import options as osv_options  # noqa: E402
from lib.orbsub_classes import Pha_data  # noqa: E402

TZERO = 700000000.0
NBINS = 60
NCHAN = 128


class FakePos:
    """Minimal stand-in for lib.orbsub_classes.Poshist_data."""

    def __init__(self, nbin=NBINS):
        times = TZERO - 50 + np.arange(nbin) * 4.096
        self.times = {
            "src": times,
            "pre30": times - 5000,
            "pos30": times + 5000,
        }
        self.pointing = {
            "src": 20 + 5 * np.sin(np.linspace(0, 6, nbin)),
            "pre30": 15 + 5 * np.cos(np.linspace(0, 6, nbin)),
            "pos30": 25 + 5 * np.sin(np.linspace(0, 3, nbin)),
        }
        self.det_angles = {
            det: 30 + 100 * np.abs(np.sin(np.linspace(0.1 * i, 4 + 0.1 * i, nbin)))
            for i, det in enumerate(
                ["n0", "n1", "n2", "n3", "n4", "n5", "n6", "n7",
                 "n8", "n9", "na", "nb", "b0", "b1"])
        }
        self.gti = {det: ([times[0], times[30]], [times[10], times[40]])
                    for det in self.det_angles}
        self.occTI = ([times[20]], [times[25]])


def make_pha(det="n0", seed=0, bump=False, nbins=NBINS, nchan=NCHAN):
    """Build a Pha_data-like object with a known background."""
    pha = object.__new__(Pha_data)
    pha.detector = det
    edges = np.logspace(1, 3, nchan + 1)
    pha.eEdgeMin = edges[:-1]
    pha.eEdgeMax = edges[1:]

    t0 = TZERO - 50
    edges_t = np.column_stack((t0 + np.arange(nbins) * 4.096,
                               t0 + np.arange(nbins) * 4.096 + 4.096))
    rng = np.random.default_rng(seed)
    counts = rng.poisson(40.0, size=(nbins, nchan)).astype(float)
    if bump:
        counts[20:30, 10:40] *= 4.0
    err = np.sqrt(counts)
    exp = np.full(nbins, 4.096)

    pha.data = {
        "src": [edges_t.copy(), counts, exp.copy(), err],
        "pre30": [edges_t.copy(), counts * 0.5, exp.copy(), np.sqrt(counts * 0.5)],
        "pos30": [edges_t.copy(), counts * 0.5, exp.copy(), np.sqrt(counts * 0.5)],
    }
    pha.background = {
        "pre": counts * 0.5,
        "preerr": np.sqrt(counts * 0.5),
        "pos": counts * 0.5,
        "poserr": np.sqrt(counts * 0.5),
        "all": counts * 0.5,
        "allerr": np.sqrt(counts * 0.5),
    }
    pha.bkgExp = {"all": exp.copy(), "pre": exp.copy(), "pos": exp.copy()}
    pha.quality = np.zeros(nbins)
    return pha


@pytest.fixture
def pha_factory():
    return make_pha


@pytest.fixture
def opts():
    """Raw options for a synthetic analysis (not yet validated)."""
    options = osv_options.OSV_Args()
    options.tzero = TZERO
    options.tRange = [-50.0, 200.0]
    options.offset = ["30"]
    options.spec_type = "CSPEC"
    options.dets = ["n0", "b0"]
    options.data_dir = str(ROOT)
    options.coords = [100.0, 20.0]
    options.name = "TEST"
    options.doGeom = True
    options.autoLoadLU = False
    options.reCalcOrbit = True
    return options


@pytest.fixture
def orbsub(opts, pha_factory):
    """An object with the attributes MainView expects from OrbSub."""
    data = {
        "n0": pha_factory("n0", seed=1, bump=True),
        "b0": pha_factory("b0", seed=2),
    }
    return types.SimpleNamespace(data=data, opts=opts, pos=FakePos(),
                                 regions=None, files=None)


@pytest.fixture
def workdir():
    """A writable scratch directory.

    pytest's ``tmp_path`` needs a fully writable system temp directory; some
    restricted environments (and the DSH sandbox) deny that, so fall back to a
    directory inside the repository.
    """
    try:
        base = Path(tempfile.gettempdir())
        path = base / f"osv-test-{uuid.uuid4().hex[:12]}"
        path.mkdir()
    except OSError:
        path = ROOT / ".pytest_work" / uuid.uuid4().hex[:12]
        path.mkdir(parents=True)
    return path


@pytest.fixture(scope="session")
def tk_session():
    """One Tk root for the whole session (destroying/creating Tk repeatedly
    is unreliable on some Tcl builds)."""
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except Exception as exc:  # pragma: no cover - depends on the display
        pytest.skip(f"Tk display unavailable: {exc}")
    root.withdraw()
    try:
        yield root
    finally:
        try:
            root.destroy()
        except Exception:
            pass


@pytest.fixture
def tk_root(tk_session):
    """A clean Tk root for one test."""
    for child in list(tk_session.winfo_children()):
        try:
            child.destroy()
        except Exception:
            pass
    try:
        tk_session.config(menu="")
    except Exception:
        pass
    yield tk_session


@pytest.fixture(autouse=True)
def silent_dialogs(monkeypatch):
    """Record message boxes instead of showing (blocking) dialogs."""
    calls = {"info": [], "error": [], "warning": [], "ask": [], "files": []}
    try:
        from tkinter import filedialog, messagebox
    except ImportError:   # pragma: no cover - Tk not installed
        return calls

    monkeypatch.setattr(messagebox, "showinfo",
                        lambda *a, **k: calls["info"].append(a))
    monkeypatch.setattr(messagebox, "showwarning",
                        lambda *a, **k: calls["warning"].append(a))
    monkeypatch.setattr(messagebox, "showerror",
                        lambda *a, **k: calls["error"].append(a))
    monkeypatch.setattr(messagebox, "askyesno",
                        lambda *a, **k: calls["ask"].append(a) or True)
    monkeypatch.setattr(filedialog, "askdirectory",
                        lambda *a, **k: "")
    return calls


class DummyApp:
    """Stand-in for OSVApp used by the views in tests."""

    def __init__(self, log=None):
        self.last_log = log
        self.started = None
        self.quit_called = False

    def start_analysis(self, options):
        self.started = options

    def quit(self):
        self.quit_called = True

    def show_last_log(self):
        pass

    def restart_options(self):
        pass


@pytest.fixture
def dummy_app():
    return DummyApp()


@pytest.fixture
def main_view(tk_root, dummy_app, orbsub):
    from osv_gui.logging_utils import Logger
    from osv_gui.main_window import MainView

    log = Logger("test")
    view = MainView(tk_root, dummy_app, orbsub, log)
    view.pack(fill="both", expand=True)
    tk_root.update_idletasks()
    try:
        yield view
    finally:
        try:
            view.destroy()
        except Exception:
            pass
