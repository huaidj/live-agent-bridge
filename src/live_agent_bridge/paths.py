"""Shared Live locations for the Remote Script, sample browser and Max device."""

import os
import re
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
    # Prefer Live 13 even if Live 12 was opened more recently. An explicit
    # host pin must never borrow another release's preferences.
    pin = os.getenv("ABLETON_LIVE_MAJOR")
    if pin and not re.fullmatch(r"[1-9][0-9]*", pin):
        raise ValueError("ABLETON_LIVE_MAJOR must be a positive major version")
    candidates = []
    for path in paths:
        folder = path.parent if sys.platform == "darwin" else path.parent.parent
        version = re.match(r"Live (\d+)(?:\.|$)", folder.name)
        major = version.group(1) if version else None
        if not pin or major == pin:
            candidates.append((major == "13", path.stat().st_mtime, path))
    return max(candidates)[2] if candidates else None
