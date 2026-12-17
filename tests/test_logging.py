"""Tests for the Logger and the log window."""
from __future__ import annotations

import pytest

pytest.importorskip("tkinter")

from osv_gui.logging_utils import Logger  # noqa: E402


def test_logger_header_and_update():
    log = Logger("prog v1")
    assert "prog v1" in log.text
    assert "Log started at:" in log.text
    log.update("hello")
    assert log.text.endswith("hello\n")


def test_logger_sinks():
    log = Logger("prog")
    seen = []

    def sink(message):
        seen.append(message)

    log.add_sink(sink)
    log.update("one")
    assert seen == ["one\n"]

    log.remove_sink(sink)
    log.update("two")
    assert seen == ["one\n"]
    assert "two" in log.text


@pytest.mark.gui
def test_log_window_appends_live(tk_root):
    from osv_gui.logging_utils import LogWindow

    log = Logger("prog")
    window = LogWindow(tk_root, log)
    try:
        log.update("live line")
        tk_root.update()
        content = window.text.get("1.0", "end")
        assert "live line" in content
    finally:
        window.destroy()
