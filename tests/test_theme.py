"""Tests for the pure helper functions in osv_gui.theme."""
from osv_gui.theme import (DET_LABELS, DET_ORDER, fmt_energy, fmt_float,
                           pairs)


def test_detector_tables_are_consistent():
    assert len(DET_ORDER) == 14
    assert set(DET_LABELS) == set(DET_ORDER)
    assert DET_LABELS["b0"] == "BGO 0"


def test_pairs():
    assert list(pairs([1, 2, 3, 4])) == [(1, 2), (3, 4)]
    assert list(pairs([1, 2, 3])) == [(1, 2)]
    assert list(pairs([])) == []


def test_fmt_float():
    assert fmt_float(1.500) == "1.5"
    assert fmt_float(-100.0) == "-100"
    assert fmt_float(0.0) == "0"
    assert fmt_float("abc") == "abc"


def test_fmt_energy():
    assert fmt_energy(500.4) == "500"
    assert fmt_energy(1000) == "1,000"
    assert fmt_energy(50000) == "50,000"
