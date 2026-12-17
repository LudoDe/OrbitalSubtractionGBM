# GBM Orbital Subtraction Tool (OSV)

[![DOI](https://zenodo.org/badge/736409431.svg)](https://doi.org/10.5281/zenodo.17831670)

Estimate the background of Fermi/GBM data with the orbital-subtraction
technique, and inspect the light curve and spectrum in a Tkinter GUI.

The GUI uses **Tkinter** (bundled with Python) and matplotlib's Tk backend.
There is no wxPython, GTK3 or compiler requirement.

## Install

```bash
python -m pip install -e .
```

That installs the dependencies (`numpy`, `matplotlib`, `astropy`, `configobj`)
and the `osv` command. For development and tests:

```bash
python -m pip install -e ".[test]"
```

Tkinter is part of Python on Windows/macOS. On Debian/Ubuntu:

```bash
sudo apt install python3-tk
```

Python 3.11 or newer is required.

## Run

```bash
python osv.py
```

or, after installing, simply:

```bash
osv
```

The start-up window asks for the time centre (Fermi MET or a UT date that can
be converted), the data directory, CSPEC/CTIME, the background orbit offsets,
the detectors and - optionally - the source RA/Dec. The analysis runs in a
background thread with a live log.

The main window shows the light curve and the spectrum of the current
detector and a sidebar with:

| Section | Actions |
|---|---|
| Detector | drop-down list, `< Prev` / `Next >`, `Ctrl+Left/Right` |
| Selections | *Select region* (click edges on either plot, then click outside / right-click / Enter), *Clear*, *Save...*, *Load...* |
| Display | separate pre/post backgrounds, background-subtracted light curve, residuals, detector angles, pointing, log counts axis |
| Rebin | arbitrary bin width in seconds, native bins |
| Export | PHAII, PHA, ASCII light curve, occultation intervals |

`Ctrl+S` saves selections, `Ctrl+O` loads them, `Ctrl+N` reopens the options
window, `Ctrl+L` shows the log and `Ctrl+Q` quits.

Selections are stored as `.lu` pickle files and are compatible with the old
wxPython GUI.

## Command line

```bash
python osv.py ver
python osv.py convert "2023-05-15 14:30:22.5"
python osv.py getdata 261209 --poshist --cspec --dets b0
python osv.py doconfig
python osv.py getconfig
python osv.py checkdeps
python osv.py checkvers
```

Command line data options start the analysis directly:

```bash
python osv.py 705853822.5 --coords 100.0 20.0 --offsets 30 31
```

`python osv.py --help` lists the data options.

## Data layout

```
<data_dir>/
    261207/
        glg_cspec_b0_261207_v00.pha
        glg_poshist_all_261207_v00.fit
    ...
```

Missing days are reported by name; the dialog can write a `download.py` that
fetches exactly the missing files and re-runs `osv.py getdata`:

```bash
python download.py
```

The files are downloaded from HEASARC with FTPS.

## Tests

```bash
python -m pytest
```

The suite builds synthetic GBM spectra (no data download needed) and checks
the analysis pipeline, options validation, plotting, selections, `.lu`
handling, ASCII export, the CLI and the download-script generator. Tests that
create Tk windows are marked `gui`:

```bash
python -m pytest -m "not gui"      # no display required
```

On a headless Linux machine run the full suite under a virtual display:

```bash
xvfb-run -a python -m pytest
```

A GitHub Actions workflow (`.github/workflows/tests.yml`) runs the suite on
Ubuntu, Windows and macOS with Python 3.11 and 3.13.

## Citation

If you use this code, please cite:

```bibtex
@misc{DeSantis_OSV,
  author       = {De Santis, Alessio Ludovico},
  title        = {{GBM Orbital Subtraciton Tool}},
  publisher    = {Zenodo},
  year         = {2024},
  doi          = {10.5281/zenodo.17831671},
  url          = {https://doi.org/10.5281/zenodo.17831671}
}
```

Also acknowledge the developers of the original version:

```bibtex
@ARTICLE{2011arXiv1111.3779F,
       author = {{Fitzpatrick}, Gerard and {Connaughton}, Valerie and {McBreen}, Sheila and {Tierney}, Dave},
        title = "{Uncovering low-level Fermi/GBM emission using orbital background subtraction}",
      journal = {arXiv e-prints},
         year = 2011,
        month = nov,
          eid = {arXiv:1111.3779},
          doi = {10.48550/arXiv.1111.3779},
       adsurl = {https://ui.adsabs.harvard.edu/abs/2011arXiv1111.3779F},
}
```
