"""Local Splice integration and sample discovery. No account tokens or network access."""

from __future__ import annotations

import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .paths import default_user_library, latest_preference

_TS = re.compile(r"^\[(\d\d/\d\d/\d\d \d\d:\d\d:\d\d)")


def _appdata() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support"
    return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))


def _localappdata() -> Path:
    if sys.platform == "darwin":
        return _appdata()
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))


def live_destination() -> Path:
    """The configured parent may also hold unrelated audio. Never tag it wholesale."""
    default = default_user_library() / "Samples"
    try:
        path = latest_preference("Library.cfg")
        if not path:
            return default
        root = ET.parse(path)
        custom = root.find(".//CustomSpliceDownloadPathMember")
        mode = root.find(".//SpliceDownloadFolderModeMember")
        if custom is not None and mode is not None and mode.get("Value", "").lower().startswith("custom"):
            target = Path(custom.get("Value", "")).expanduser()
            if target.is_absolute():
                return target
        if not os.environ.get("ABLETON_USER_LIBRARY"):
            parent = root.find(".//UserLibrary/LibraryProject/ProjectPath")
            name = root.find(".//UserLibrary/LibraryProject/ProjectName")
            if parent is not None and name is not None:
                library = Path(parent.get("Value", "")) / name.get("Value", "")
                if library.is_absolute():
                    return library / "Samples"
    except (ET.ParseError, OSError, RuntimeError, ValueError):
        pass
    return default


def sample_roots() -> list[tuple[str, str]]:
    """Use an explicit allowlist when supplied, otherwise discover dedicated directories."""
    candidates = []
    if "SPLICE_SAMPLE_DIRS" in os.environ:
        for value in os.environ["SPLICE_SAMPLE_DIRS"].split(os.pathsep):
            if value and Path(value).expanduser().is_absolute():
                candidates.append((Path(value).expanduser(), "Splice (configured)"))
    else:
        dest = live_destination()
        for directory in ("Splice", "Splice Sounds", "Splice Samples"):
            candidates.append((dest / directory, "Splice in Live"))
        if dest.name.lower() in ("splice", "splice sounds", "splice samples"):
            candidates.append((dest, "Splice in Live"))
        for base in (Path.home(), Path.home() / "Documents", Path.home() / "Music"):
            candidates.append((base / "Splice" / "Samples", "Splice"))
        for folder in sorted((_localappdata() / "Ableton" / "Splice").glob("*/Download")):
            candidates.append((folder, "Splice in Live"))
    roots = {}
    for path, label in sorted(candidates, key=lambda pair: len(pair[0].parts)):
        if path.is_symlink() or not path.is_dir():
            continue
        path = path.resolve()
        if path != path.parent and not any(path.is_relative_to(parent) for parent in roots):
            roots[path] = label
    return [(str(path), label) for path, label in roots.items()]


def _audio(roots):
    from .samples import _walk

    for root, label in roots:
        for path, _ in _walk(root):
            if not Path(path).is_symlink() and not Path(path).name.startswith("."):
                yield Path(path), Path(root), label


def search(query: str, bpm: float | None, tolerance: float, key: str | None,
           loop: bool | None, limit: int, offset: int) -> dict:
    """Walk only Splice folders. Never initiate a whole-library scan or open audio."""
    from .samples import normalize_key, parse_meta

    terms = query.casefold().split()
    wanted = normalize_key(key) if key and key.strip() else None
    matches = []
    for path, root, source in _audio(sample_roots()):
        relative = str(path.relative_to(root)).casefold()
        if any(term not in relative for term in terms):
            continue
        meta = parse_meta(str(path))
        if bpm is not None and (meta["bpm"] is None or abs(meta["bpm"] - bpm) > tolerance):
            continue
        if wanted and meta["key"] != wanted:
            continue
        if loop is not None and bool(meta["is_loop"]) != loop:
            continue
        matches.append({"path": str(path), "name": path.name, "source": source,
                        "bpm": meta["bpm"], "key": meta["key"], "loop": bool(meta["is_loop"])})
    matches.sort(key=lambda row: (row["name"].casefold(), row["path"]))
    return {"total": len(matches), "results": matches[offset:offset + limit],
            "offset": offset, "metadata_source": "filename hints", "scope": "local_only"}


def _ts(line: str) -> datetime | None:
    m = _TS.match(line)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), "%m/%d/%y %H:%M:%S")
    except ValueError:
        return None


def _scan_logs(log_dir: Path) -> dict[str, Any]:
    out = {"signed_in_last_seen": None, "premium_downloads": 0, "premium_download_last": None,
           "fetch_errors_24h": 0, "last_activity": None}
    files = sorted(log_dir.glob("log*.txt"), key=lambda p: p.stat().st_mtime)
    now = datetime.now()
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for line in text.splitlines():
            t = _ts(line)
            if t is None:
                continue
            out["last_activity"] = max(filter(None, [out["last_activity"], t]))
            if "Subscribing to pubnub events for user" in line:
                out["signed_in_last_seen"] = max(filter(None, [out["signed_in_last_seen"], t]))
            elif "premium_sample_dl" in line:
                out["premium_downloads"] += 1
                out["premium_download_last"] = max(filter(None, [out["premium_download_last"], t]))
            elif "Failed to load audio resource" in line and now - t < timedelta(hours=24):
                out["fetch_errors_24h"] += 1
    return out


def status() -> dict[str, Any]:
    base = _appdata() / "Splice" / "Ableton Live"
    plugin = sorted((_localappdata() / "Ableton" / "Splice").glob("*/SpliceAbletonLive.vst3"))
    state = base / "local-state"
    res: dict[str, Any] = {
        "integration_installed": bool(plugin),
        "plugin": str(plugin[-1]) if plugin else None,
        "eula_agreed": (state / "ableton_live_eula_agreed_v0").exists(),
        "onboarding_completed": (state / "ableton_live_integration_onboarding_completed").exists(),
        "splice_desktop_app_folder": (Path.home() / "Documents" / "Splice").is_dir(),
    }
    logs = _scan_logs(base / "logs") if os.getenv("SPLICE_ACTIVITY_HINTS") == "1" else {}
    roots = sample_roots()
    res["live_samples_parent"] = str(live_destination())
    res["downloaded_samples_on_disk"] = sum(1 for _ in _audio(roots))
    res["sample_folders"] = [r for r, _ in roots]

    now = datetime.now()
    signed = logs.get("signed_in_last_seen")
    dl_last = logs.get("premium_download_last")
    if not res["integration_installed"]:
        sub, why = "unavailable", "Splice plugin not found in the checked locations"
    elif os.getenv("SPLICE_ACTIVITY_HINTS") != "1":
        sub, why = "unknown", "local log inspection disabled"
    elif signed is None:
        sub, why = "unknown", "no sign-in evidence in the available logs"
    elif dl_last is not None and now - dl_last < timedelta(days=35):
        sub, why = "likely_active", f"premium sample downloads succeeded, last on {dl_last:%Y-%m-%d}"
    elif dl_last is not None:
        sub, why = "possibly_lapsed", f"signed in, but the last premium download was {dl_last:%Y-%m-%d}"
    else:
        sub, why = "signed_in_plan_unknown", "signed in; no premium download recorded yet"
    res["subscription"] = {
        "status": sub, "evidence": why, "authoritative": False,
        "note": "Inferred from local logs. Check the Splice panel "
                "in Live's browser for the exact plan and credits.",
    }
    res["activity"] = {k: (v.isoformat(sep=" ") if isinstance(v, datetime) else v) for k, v in logs.items()}
    res["capabilities"] = {
        "search_and_load_downloaded_samples": True,
        "search_splice_catalog_or_spend_credits": False,
        "official_mcp_url": "https://mcp.splice.com/mcp",
        "official_mcp_integration": "separate host connection; not authenticated or controlled by this bridge",
        "why_not": "This bridge only handles local downloads. Use Splice's official MCP through your host, "
                   "or the Splice panel in Live, for catalog search. Authorize each credit-spending download.",
    }
    return res
