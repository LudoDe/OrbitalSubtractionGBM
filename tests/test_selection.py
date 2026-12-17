"""Tests for the look-up table normalisation helper."""
from osv_gui.selection import normalise_lu


def test_normalise_coerces_numbers_and_filters_detectors():
    lu = {
        "n0": {"lc": ["1.5", 2], "spec": [], "gti": ["bad", 3]},
        "b0": {"lc": [-1, -2]},
        "n1": {"lc": [9]},
    }
    clean = normalise_lu(lu, ["n0", "b0"])
    assert set(clean) == {"n0", "b0"}
    assert clean["n0"]["lc"] == [1.5, 2.0]
    assert clean["n0"]["spec"] == []
    assert clean["n0"]["gti"] == [3.0]
    assert clean["b0"]["spec"] == []
    assert clean["b0"]["gti"] == []


def test_normalise_handles_plain_and_missing_entries():
    assert normalise_lu({}, ["n0"]) == {
        "n0": {"lc": [], "spec": [], "gti": []},
    }
