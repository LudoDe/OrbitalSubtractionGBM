"""OSV - orbital background subtraction for Fermi/GBM.

The package is split by concern:

``osv_gui.analysis``
    file search, orbital subtraction and download-script generation (no GUI)
``osv_gui.options``
    start-up options window
``osv_gui.main_window``
    the detector browser / light curve / spectrum window
``osv_gui.plotting``, ``osv_gui.selection``, ``osv_gui.extra_plots``,
``osv_gui.exports``
    mixins used by the main window
``osv_gui.progress`` and ``osv_gui.app``
    the application shell and the analysis progress window
``osv_gui.cli``
    command line entry point
"""

__version__ = "2.1"
APP_TITLE = "OSV - Orbital Subtraction"
