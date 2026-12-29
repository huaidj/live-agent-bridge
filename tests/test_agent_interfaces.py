"""Test a packaged CLI, real MCP stdio and installed Skill outside the source tree."""

import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import get_default_environment, stdio_client

ROOT = Path(__file__).resolve().parents[1]
OFFLINE = "lom_catalog"
ARGUMENTS = {"query": "tempo"}


async def probe(config, env, workdir, tool=OFFLINE, arguments=ARGUMENTS):
    params = StdioServerParameters(**{**config, "env": {**env, **config.get("env", {})}}, cwd=workdir)
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = {t.name: t for t in (await session.list_tools()).tools}
            reply = await session.call_tool(tool, arguments)
            assert not reply.isError
            return tools, json.loads(reply.content[0].text)


def test_packaged_interfaces(tmp_path):
    env = get_default_environment()
    env.update(PYTHONUTF8="1")
    env.update(
        ABLETON_MCP_WARMUP="0",
        AGENT_BRIDGE_WARMUP="0",
        AGENT_BRIDGE_DATA_DIR=str(tmp_path / "data"),
        ABLETON_USER_LIBRARY=str(tmp_path),
        ABLETON_PORT="1",
        AGENT_BRIDGE_PORT="1",
        ABLETON_MAX_PORT="1",
    )

    def run(*command):
        return subprocess.run(command, check=True, stdout=subprocess.PIPE, timeout=60, cwd=tmp_path, env=env).stdout

    skills = tmp_path / "Agent Skills"
    setup = [sys.executable, str(ROOT / "scripts/agent.py")]
    config = json.loads(run(*setup, "--skills-dir", str(skills)))["mcpServers"]["LiveAgentBridge"]
    cli = config["command"]
    folder = skills / "huaidj-live-agent-bridge"
    assert "references/tools.md" in (folder / "SKILL.md").read_text(encoding="utf-8")
    index = (folder / "references/tools.md").read_text(encoding="utf-8")
    names = re.findall(r"^- `(\w+)`$", index, re.MULTILINE)
    listed = json.loads(run(cli, "list"))
    tools, result = asyncio.run(probe(config, env, tmp_path))
    assert sorted(names) == listed["result"] == sorted(tools)
    assert len(names) == listed["count"] == 85
    described = json.loads(run(cli, "describe", OFFLINE))
    assert described["result"]["inputSchema"] == tools[OFFLINE].inputSchema
    assert described["cliPolicy"] == "read"
    called = json.loads(run(cli, "call", OFFLINE, "--args", json.dumps(ARGUMENTS)))
    assert called["ok"] and result == called["result"]
    run(cli, "install", "--user-library", str(tmp_path), "--no-reload")
    assert (tmp_path / "Remote Scripts/AgentBridge/__init__.py").is_file()
    run(cli, "install-max", "--user-library", str(tmp_path))
    folder = tmp_path / "Presets/MIDI Effects/LOM API Bridge"
    for name in ("LOM_API_Bridge.amxd", "bridge_panel.js", "node_bridge.js", "lom_schema.json", "max_lom_runtime.js"):
        assert (folder / name).stat().st_size > 0

    sounds = tmp_path / "Splice downloads"
    sounds.mkdir()
    env["SPLICE_SAMPLE_DIRS"] = str(sounds)
    (sounds / "Kick_123bpm_Am.wav").write_bytes(b"RIFF")
    profile = json.loads(run(*setup, "--splice", "--skills-dir", str(skills)))["mcpServers"]["SpliceInLive"]
    args = {"query": "kick", "bpm": 123, "key": "Am"}
    small, result = asyncio.run(probe(profile, env, tmp_path, "splice_search", args))
    assert sorted(small) == ["splice_search", "splice_status"]
    assert all(t.annotations.readOnlyHint for t in small.values())
    assert result["total"] == 1
    assert json.loads(run(profile["command"], "list"))["result"] == sorted(small)
    assert (skills / "huaidj-splice-in-live/SKILL.md").is_file()
    for exe in (cli, profile["command"]):
        assert json.loads(run(exe, "call", "splice_search", "--args", json.dumps(args)))["result"] == result
