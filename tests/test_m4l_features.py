"""Host capability checks through the MCP entry point. No Live or Max process."""
from unittest.mock import AsyncMock

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from live_agent_bridge import m4l, server, server_m4l

PATH = "live_set tracks 0 clip_slots 0 clip"


def probe(member, exposed):
    return {"status": "ok", "members": [{"name": member, "access": ["get", "observe"], "exposed": exposed}]}


@pytest.mark.parametrize("member", ["root_note", "scale_name", "scale_mode", "scale_intervals"])
async def test_scale_checks_current_target_and_never_guesses(monkeypatch, member):
    client = AsyncMock(spec=m4l.M4LClient)
    client.port = m4l.port()
    client.capabilities.side_effect = [
        probe(member, True), probe(member, None), probe(member, False),
        {"status": "ok", "members": []}, probe("other", True),
        {"status": "error", "code": "object_unavailable"},
    ]
    client.get.return_value = {"status": "ok", "value": "fixture"}
    monkeypatch.setattr(server_m4l, "_client", client)
    args = dict(action="get", path=PATH, object_type="Clip", member=member)
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as session:
        assert not (await session.call_tool("m4l_bridge", args)).isError
        for code in ["unsupported"] * 4 + ["object_unavailable"]:
            result = await session.call_tool("m4l_bridge", args)
            assert result.isError and code in result.content[0].text
    assert client.capabilities.await_count == 6
    client.get.assert_awaited_once_with(PATH, "Clip", member, None, None)
    client.set.assert_not_called()
    client.call.assert_not_called()
    client.observe.assert_not_called()


async def test_scale_denies_unsupported_actions_before_dispatch(monkeypatch):
    client = AsyncMock(spec=m4l.M4LClient)
    client.port = m4l.port()
    client.capabilities.return_value = probe("scale_intervals", True)
    monkeypatch.setattr(server_m4l, "_client", client)
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as session:
        for action in ["set", "call"]:
            args = dict(action=action, path=PATH, object_type="Clip", member="scale_intervals")
            result = await session.call_tool("m4l_bridge", args)
            assert result.isError and "operation_not_permitted" in result.content[0].text
    client.set.assert_not_called()
    client.call.assert_not_called()
