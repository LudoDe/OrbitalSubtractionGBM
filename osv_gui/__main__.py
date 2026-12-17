"""Allow ``python -m osv_gui`` to behave like ``python osv.py``."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
