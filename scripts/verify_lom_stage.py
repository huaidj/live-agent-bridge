"""Read-only verification of a staged companion. No Max, Live, MCP or network."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "docs/bridge-payload.json"


def digest(file):
    if file.is_symlink() or not file.is_file():
        raise ValueError(f"missing or linked file: {file.name}")
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(folder, native=None, expected=None):
    reference = json.loads(MANIFEST.read_bytes())
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("expected a standalone staging folder")
    files = reference["sha256"]
    actual = {name: digest(folder / name) for name in files}
    changed = [name for name in files if actual[name] != files[name]]
    extra = sorted(p.name for p in folder.iterdir() if p.name not in files and p.name != ".DS_Store")
    if changed or extra:
        raise ValueError(f"stage mismatch: changed={changed}, extra={extra}")

    # Only the repository's known, unfrozen container is checked this way.
    # A native freeze must be checked independently, never decoded as this fixture.
    raw = (folder / "LOM_API_Bridge.amxd").read_bytes()
    if json.loads(raw[32:].rstrip(b"\0")) != json.loads((folder / "LOM_API_Bridge.maxpat").read_bytes()):
        raise ValueError("packaged patch graph differs from source")
    report = {"candidate": reference["candidate"], "stage": "matched", "sha256": actual,
              "native_acceptance": "pending"}
    if native:
        if native.suffix.lower() != ".amxd":
            raise ValueError("expected a separately saved .amxd")
        frozen = digest(native)
        if frozen == actual["LOM_API_Bridge.amxd"]:
            raise ValueError("unchanged repository container is not a separate native artifact")
        if expected and frozen != expected.lower():
            raise ValueError("native digest mismatch")
        report.update(native_sha256=frozen, native_digest="matched" if expected else "recorded_only")
    elif expected:
        raise ValueError("--expected-sha256 requires --native")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--expected-sha256")
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.folder, args.native, args.expected_sha256), indent=2))
    except (OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
