"""The CLI, MCP and Node host share the same port policy, without probing configured ports."""
import asyncio
import json
from pathlib import Path

import pytest
from mcp.server.fastmcp.exceptions import ToolError

from live_agent_bridge import cli, m4l, server_m4l


def test_configured_ports(monkeypatch):
    cases = json.loads(Path(__file__).with_name("m4l_ports.json").read_text(encoding="utf-8"))
    for value, expected in cases:
        if value is None:
            monkeypatch.delenv("ABLETON_MAX_PORT", raising=False)
        else:
            monkeypatch.setenv("ABLETON_MAX_PORT", value)
        if expected is None:
            with pytest.raises(m4l.M4LError, match="ABLETON_MAX_PORT"):
                m4l.M4LClient()
        else:
            assert m4l.M4LClient().port == expected
    for invalid in (0, -1, 65536, True, 1.5, "1"):
        with pytest.raises(ValueError, match="port"):
            m4l.M4LClient(port_=invalid)


def test_invalid_config_rejected_before_cli_connection(monkeypatch, capsys):
    monkeypatch.setattr(asyncio, "open_connection", lambda *_a, **_kw: pytest.fail("unexpected network access"))
    monkeypatch.setattr(server_m4l, "_client", None)
    monkeypatch.setenv("ABLETON_MAX_PORT", "")
    assert cli.main(["call", "m4l_bridge", "--args", '{"action":"status"}']) == 1
    error = json.loads(capsys.readouterr().out)
    assert not error["ok"] and "ABLETON_MAX_PORT" in json.dumps(error["error"])
    assert server_m4l._client is None


async def test_existing_session_cannot_silently_use_another_port(monkeypatch):
    monkeypatch.setattr(asyncio, "open_connection", lambda *_a, **_kw: pytest.fail("unexpected network access"))
    monkeypatch.setattr(server_m4l, "_client", m4l.M4LClient(port_=12345))
    for value in ("65536", "12346"):
        monkeypatch.setenv("ABLETON_MAX_PORT", value)
        for action in ("status", "resolve"):
            with pytest.raises(ToolError, match="ABLETON_MAX_PORT"):
                await server_m4l.m4l_bridge(action, path="live_set", object_type="Song")
