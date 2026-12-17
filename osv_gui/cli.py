"""Command line entry point for OSV.

The GUI and the scientific stack are imported lazily, so ``ver``, ``convert``
and ``getdata`` work even before matplotlib/Tk have been loaded.
"""
from __future__ import annotations

import sys

from . import __version__


def _orb_version():
    try:
        from lib.orbsub import __version__ as version
    except Exception:
        return "unknown"
    return version


def _check_deps():
    print("Checking for required Python modules ...")
    missing = []
    for name in ("tkinter", "numpy", "matplotlib", "astropy", "configobj"):
        try:
            __import__(name)
        except ImportError:
            print(f"*** {name} not found - install it with pip")
            missing.append(name)
    if missing:
        print(f"\nMissing {len(missing)} module(s): {', '.join(missing)}")
    else:
        print("Done - all required modules found")

    # astropy 6 and numpy >= 2.5 cannot be imported together, and that only
    # shows up when writing FITS files.
    if "astropy" not in missing:
        try:
            import astropy.table
            import astropy.units  # noqa: F401
        except Exception as exc:
            print("\n*** astropy is installed but incompatible with this numpy:")
            print(f"    {exc}")
            print("    Fix it with:  python -m pip install -U astropy")


def _check_versions():
    rows = []
    for name in ("matplotlib", "astropy", "numpy", "configobj", "tkinter"):
        try:
            module = __import__(name)
        except ImportError:
            rows.append((name, "not installed"))
        else:
            rows.append((name, getattr(module, "__version__",
                                       getattr(module, "TkVersion", "unknown"))))
    print(f"osv: {__version__} (orbsub {_orb_version()})")
    for name, version in rows:
        print(f"{name}: {version}")


class CommandHandler:
    """Small command line front-end (same commands as the old OSV)."""

    @staticmethod
    def convert(args):
        args = list(args)
        if not args:
            print("Usage: python osv.py convert YYYY-MM-DD [hh:mm:ss[.f]]")
            print("Examples:")
            print("  python osv.py convert 2023-05-15")
            print('  python osv.py convert "2023-05-15 14:30:22.500"')
            return
        from lib.util.util import date_to_met

        try:
            met = date_to_met(args[0])
        except ValueError as exc:
            print(f"Error: {exc}")
        else:
            print(f"Date: {args[0]}")
            print(f"Fermi MET: {met}")

    @classmethod
    def handle(cls, command, args=()):
        """Execute ``command`` with the remaining arguments.

        Returns ``True`` when the command was recognised.
        """
        command = command.lower()
        command = {"ver": "version", "-v": "version",
                   "--version": "version"}.get(command, command)

        if command == "version":
            print(f"osv v{__version__} (orbsub {_orb_version()})")
            return True
        if command == "convert":
            cls.convert(args)
            return True
        if command == "checkdeps":
            _check_deps()
            return True
        if command == "checkvers":
            _check_versions()
            return True
        if command == "getdata":
            import lib
            lib.getData.main(argv=list(args))
            return True
        if command == "doconfig":
            from lib.dep_ver_checker import doConfig
            doConfig()
            return True
        if command == "getconfig":
            from lib.dep_ver_checker import getConfig
            getConfig(printflag=True)
            return True
        return False


def main(argv=None):
    """Run OSV.

    ``argv`` defaults to ``sys.argv[1:]``; it is accepted explicitly so the
    command line can be tested without spawning a process.
    """
    args = list(sys.argv[1:] if argv is None else argv)

    if args and CommandHandler.handle(args[0], args[1:]):
        return 0

    opts = None
    if args:
        from lib import options as osv_options

        previous = sys.argv
        sys.argv = [previous[0], *args]
        try:
            opts = osv_options.cmdLineOptions()
        finally:
            sys.argv = previous

    from .app import OSVApp

    app = OSVApp()
    app.run(opts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
