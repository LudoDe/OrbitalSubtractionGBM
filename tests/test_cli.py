"""Tests for the command line front-end (they never open a window)."""
from osv_gui.cli import CommandHandler, main


def test_version_command(capsys):
    assert CommandHandler.handle("ver") is True
    out = capsys.readouterr().out
    assert out.startswith("osv v")
    assert "orbsub" in out


def test_version_aliases(capsys):
    for alias in ("-v", "--version", "version"):
        assert CommandHandler.handle(alias) is True
    assert capsys.readouterr().out.count("osv v") == 3


def test_convert_command(capsys):
    assert CommandHandler.handle("convert", ["2023-05-15"]) is True
    out = capsys.readouterr().out
    assert "Fermi MET: 705801600.0" in out


def test_convert_usage(capsys):
    CommandHandler.convert([])
    out = capsys.readouterr().out
    assert "Usage:" in out


def test_convert_bad_date(capsys):
    CommandHandler.convert(["not-a-date"])
    assert "Error:" in capsys.readouterr().out


def test_unknown_command_is_not_handled():
    assert CommandHandler.handle("definitely-not-a-command") is False


def test_main_version_does_not_start_gui(capsys):
    assert main(["ver"]) == 0
    assert "osv v" in capsys.readouterr().out


def test_check_versions(capsys):
    CommandHandler.handle("checkvers")
    out = capsys.readouterr().out
    assert "matplotlib:" in out
    assert "numpy:" in out
    assert "tkinter:" in out
