"""Exercise the agent CLI via its real parser, including a socket-backed Max companion."""

import asyncio
import io
import json
import os
import sys

import pytest
from test_m4l_bridge import FakeMaxDevice

from live_agent_bridge import cli, cli_tools, m4l, paths, server
from live_agent_bridge.companion import FILES, install_max


def test_discovery_and_call(capsys):
    assert cli.main(["list"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["result"] == sorted(t.name for t in asyncio.run(server.mcp.list_tools()))
    for name, mode in (("get_session", "read"), ("create_track", "write"), ("observe", "session"),
                       ("preview", "write"), ("m4l_bridge", "preview")):
        assert cli.main(["describe", name]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["cliPolicy"] == mode and out["result"]["inputSchema"]["type"] == "object"
    assert cli.main(["call", "lom_catalog", "--args", '{"query":"tempo"}']) == 0
    assert "Song" in json.loads(capsys.readouterr().out)["result"]


@pytest.mark.parametrize("name,raw", [
    ("get_session", "null"), ("get_session", '{"fresh":0}'), ("bad", "{}"),
    ("get_session", '{"extra":1}'), ("get_session", '{"fresh":true,"fresh":false}'),
    ("create_track", "{}"), ("batch", '{"ops":[]}'), ("preview", "{}"),
    ("m4l_bridge", '{"action":"set","write":true}'), ("m4l_bridge", '{"action":"set","write":"false"}'),
    ("m4l_bridge", '{"action":"call","write":true}'), ("m4l_bridge", '{"action":"observe"}'),
    ("m4l_bridge", '{"action":"poll"}'), ("m4l_bridge", '{"action":"set","value":1e500}'),
    ("m4l_bridge", '{"action":"set","value":NaN}'), ("poll_events", "{}"),
])
def test_reject_before_dispatch(name, raw, capsys, monkeypatch):
    monkeypatch.setattr(server.mcp, "call_tool", lambda *_: pytest.fail("unexpected dispatch"))
    assert cli.main(["call", name, "--args", raw]) == 2
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "invalid_request"


def test_no_abbreviated_write(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["call", "create_track", "--wr"])
    assert exc.value.code == 2
    assert not json.loads(capsys.readouterr().out)["ok"]


@pytest.mark.parametrize("failure", ["batch", "partial", "lost"])
def test_fail_stop_without_replay(capsys, monkeypatch, failure):
    calls = []

    async def dispatch(name, args):
        calls.append(name)
        if failure == "lost":
            raise OSError("lost reply")
        return [], ({"completed": 0, "total": 1} if failure == "batch" else {"status": "partial"})

    monkeypatch.setattr(server.mcp, "call_tool", dispatch)
    line = '{"tool":"batch","arguments":{"ops":[{"op":"track.create"}]}}\n'
    monkeypatch.setattr(sys, "stdin", io.StringIO(line + line))
    assert cli.main(["session", "--write"]) == 1
    assert not json.loads(capsys.readouterr().out)["ok"]
    assert calls == ["batch"]


async def test_max_session_and_write(monkeypatch, capsys):
    device = FakeMaxDevice()
    await device.start()
    monkeypatch.setenv("ABLETON_MAX_PORT", str(device.port))
    target = {"path": "live_set", "object_type": "Song", "member": "tempo"}

    def request(action, **fields):
        return json.dumps({"id": action, "tool": "m4l_bridge", "arguments": {"action": action, **fields}})

    try:
        stream = "\n".join([request("set", **target, value=125), request("observe", **target),
                            request("poll", subscription_id="sub1"), request("unobserve", subscription_id="sub1")])
        monkeypatch.setattr(sys, "stdin", io.StringIO(stream))
        assert await cli_tools.run(cli_tools.argparse.Namespace(cmd="session", write=False)) == 0
        rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        assert rows[0]["result"]["status"] == "preview"
        assert rows[2]["id"] == "poll" and rows[2]["result"]["events"][0]["value"] == 111
        assert not device.writes and not device.subs
        stream = request("set", **target, value=125, write=True) + "\n" + request("get", **target)
        monkeypatch.setattr(sys, "stdin", io.StringIO(stream))
        assert await cli_tools.run(cli_tools.argparse.Namespace(cmd="session", write=True)) == 0
        assert json.loads(capsys.readouterr().out.splitlines()[-1])["result"]["value"] == 125
        assert len(device.writes) == 1
    finally:
        await device.stop()


def test_install_max_isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("ABLETON_USER_LIBRARY", str(tmp_path))
    folder = install_max()
    assert folder == m4l.device_folder() == install_max()
    assert set(p.name for p in folder.iterdir()) == set(FILES)
    assert m4l.install_status()["installed"]
    (folder / "node_bridge.js").write_bytes(b"custom")
    with pytest.raises(ValueError, match="differs"):
        install_max()
    assert (folder / "node_bridge.js").read_bytes() == b"custom"
    assert install_max(destination=tmp_path / "第二个版本") != folder


def test_platform_library(monkeypatch):
    monkeypatch.delenv("ABLETON_USER_LIBRARY", raising=False)
    expected = "Music" if sys.platform == "darwin" else "Documents"
    assert paths.default_user_library().parts[-3:] == (expected, "Ableton", "User Library")
    assert os.path.isabs(m4l.device_folder())


def test_install_max_unicode_path_on_legacy_pipe(tmp_path):
    import subprocess

    from mcp.client.stdio import get_default_environment

    dest = tmp_path / "测试设备"
    result = subprocess.run(
        [sys.executable, "-m", "live_agent_bridge.cli", "install-max", "--destination", str(dest)],
        env={**get_default_environment(), "PYTHONIOENCODING": "cp1252"},
        cwd=tmp_path, timeout=30, capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.decode("utf-8").strip() == str(dest / "LOM_API_Bridge.amxd")
    assert sorted(p.name for p in dest.iterdir()) == sorted(FILES)
