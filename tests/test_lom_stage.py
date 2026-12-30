"""Check the target-side verifier against the installed CLI in a disposable directory."""
import json
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts/verify_lom_stage.py"


def test_lom_stage(tmp_path):
    stage = tmp_path / "本机 验收" / "LOM API Bridge"
    cli = shutil.which("live-agent-bridge", path=sysconfig.get_path("scripts"))
    assert cli
    command = [cli, "install-max", "--destination", str(stage)]

    def run(cmd, code=0):
        result = subprocess.run(cmd, cwd=tmp_path, capture_output=True, timeout=30)
        assert result.returncode == code, result.stderr
        return json.loads(result.stderr if code else result.stdout) if cmd[0] == sys.executable else None

    run(command)
    check = [sys.executable, str(CHECK), str(stage)]
    verified = run(check)
    assert verified["stage"] == "matched" and len(verified["sha256"]) == 7
    listing = subprocess.check_output([cli, "list"], cwd=tmp_path, timeout=30)
    assert json.loads(listing)["version"] == verified["candidate"]
    run(command)
    assert run(check) == verified
    native = tmp_path / "copy.amxd"
    shutil.copyfile(stage / "LOM_API_Bridge.amxd", native)
    assert "unchanged" in run(check + ["--native", str(native)], 1)["error"]
    # Prove that even a matching transfer digest cannot grant native acceptance.
    native.write_bytes(b"synthetic transfer fixture")
    capture = run(check + ["--native", str(native)])
    assert capture["native_digest"] == "recorded_only"
    compare = check + ["--native", str(native), "--expected-sha256", capture["native_sha256"]]
    assert run(compare)["native_acceptance"] == "pending"
    native.write_bytes(b"different fixture")
    assert "mismatch" in run(compare, 1)["error"]
    (stage / "old.js").write_text("stale")
    assert "extra" in run(check, 1)["error"]
    (stage / "old.js").rename(tmp_path / "old.js")
    panel = stage / "bridge_panel.js"
    panel.write_bytes(b"previous installation")
    assert "bridge_panel.js" in run(check, 1)["error"]
    run(command, 1)
    assert panel.read_bytes() == b"previous installation"
    panel.rename(tmp_path / "saved.js")
    assert "missing" in run(check, 1)["error"]
