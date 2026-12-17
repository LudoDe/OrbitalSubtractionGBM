"""Import smoke tests: every module must be importable without a display."""
import importlib
import re

import pytest

MODULES = [
    "osv_gui",
    "osv_gui.analysis",
    "osv_gui.cli",
    "osv_gui.exports",
    "osv_gui.extra_plots",
    "osv_gui.logging_utils",
    "osv_gui.main_window",
    "osv_gui.options",
    "osv_gui.plotting",
    "osv_gui.progress",
    "osv_gui.selection",
    "osv_gui.theme",
    "osv_gui.widgets",
]

TK_MODULES = {
    "osv_gui.app",
    "osv_gui.exports",
    "osv_gui.extra_plots",
    "osv_gui.logging_utils",
    "osv_gui.main_window",
    "osv_gui.options",
    "osv_gui.progress",
    "osv_gui.widgets",
}


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name):
    if name in TK_MODULES:
        pytest.importorskip("tkinter")
    module = importlib.import_module(name)
    assert module is not None


def test_package_version():
    from osv_gui import __version__

    assert re.fullmatch(r"\d+\.\d+", __version__)


def test_main_window_is_split_into_mixins():
    pytest.importorskip("tkinter")
    from osv_gui.main_window import MainView

    for mixin in ("PlottingMixin", "SelectionMixin", "ExtraPlotsMixin",
                  "ExportMixin"):
        assert any(base.__name__ == mixin for base in MainView.__mro__)

