"""Shared Live locations for the Remote Script, sample browser and Max device."""

import os
import sys
from pathlib import Path


def default_user_library() -> Path:
    override = os.getenv("ABLETON_USER_LIBRARY")
    if override:
        return Path(override).expanduser().absolute()
    return Path.home() / ("Music" if sys.platform == "darwin" else "Documents") / "Ableton" / "User Library"


def latest_preference(name: str) -> Path | None:
    if sys.platform == "darwin":
        paths = (Path.home() / "Library/Preferences/Ableton").glob(f"Live */{name}")
    elif os.environ.get("APPDATA"):
        paths = (Path(os.environ["APPDATA"]) / "Ableton").glob(f"Live */Preferences/{name}")
    else:
        return None
    return max(paths, key=lambda p: p.stat().st_mtime, default=None)
