"""Where bundled files live, both from source and inside a PyInstaller exe."""
import os
import sys


def resource_path(*parts: str) -> str:
    """A read-only file shipped with the app (the database lives elsewhere, see db.py)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, *parts)
