# HuaiDJ Live Agent Bridge

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [Download v1.1.0](https://github.com/huaidj/live-agent-bridge/releases/tag/v1.1.0) · [Tool reference](docs/TOOLS.md)

> **Live 13 preview on this branch** · The release links below point to the stable build. For this preview, run `uv venv --python 3.12` and `uv pip install .` from this checkout. Keep its Remote Script and Max files together in an isolated test library. Live 13 host testing is pending.
>
> Inspect `clip_kind` and `notes_supported` before editing. The [Live 13 notes](https://www.ableton.com/en/release-notes/live-13-beta/) document `midi_clip_type`. The provisional values 0 for piano roll and 1 for step sequencer follow a [community implementation](https://github.com/ahujasid/ableton-mcp/blob/main/MCP_Server/server.py). Step sequences and unknown types block note operations. Earlier hosts can use legacy MIDI when the property is absent. Preference discovery favors Live 13. Set `ABLETON_LIVE_MAJOR=12` to read only Live 12 preferences.
>
> The compact Max panel shows the listener port and client count. Keep all seven device files together. The panel still needs a Live host check.

Inspect a Live Set from an agent or terminal. Read tracks and devices, preview a Max for Live change, or find a local Splice kick at the tempo of your project. The MCP server, JSON CLI and Agent Skills share one tool registry.

| Choose a profile | Tools | Start with |
| --- | ---: | --- |
| [Live Agent Bridge](.agents/skills/huaidj-live-agent-bridge/SKILL.md) | 85 | Live session, MIDI, mixing, plug-ins, Max for Live and local Splice files |
| [Splice in Live](.agents/skills/huaidj-splice-in-live/SKILL.md) | 2 | Read-only local installation status and sample search |

The full server includes both Splice tools. Register one profile per host to avoid duplicate tools.

## Try it with Live closed

Use Git and Python 3.11 or later. On macOS or Linux run `python3 -m venv .venv` and `source .venv/bin/activate` after cloning. On Windows PowerShell use `py -3.12 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`.

```sh
git clone --branch v1.1.0 --depth 1 https://github.com/huaidj/live-agent-bridge.git
cd live-agent-bridge
# Create and activate the environment here.
python -m pip install .
live-agent-bridge call lom_catalog --args '{"query":"tempo"}'
python scripts/agent.py
```

The query returns matching Live Object Model members. The final command prints the absolute MCP command and arguments for your host. Use `python scripts/agent.py --splice` for the small profile. Reload the host after registration. The full example defers sample indexing until needed.

Hosts with project Skill discovery read `.agents/skills`. To install a copy into Codex, run `python scripts/agent.py --skills-dir ~/.codex/skills`, adding `--splice` for the small profile. Existing Skill folders are preserved. [Setup prompts for agents](docs/AGENT-SETUP.md)

## Find local Splice samples

```sh
splice-in-live call splice_status
splice-in-live call splice_search --args '{"query":"kick","bpm":124,"limit":5}'
```

Search uses folder and filename hints. It checks dedicated Splice folders, including the integration's Download directory and Splice subfolders of the Live sample destination. For a custom or flat library set `SPLICE_SAMPLE_DIRS` to the exact Splice directories, separated by `:` on macOS/Linux or `;` on Windows. This overrides automatic discovery. Mixed sample folders cannot reliably establish which files came from Splice.

The local profile does not sign in, download sounds, spend credits or control the embedded panel. Activity log hints are opt-in with `SPLICE_ACTIVITY_HINTS=1`. For online search, connect the [official Splice MCP](https://support.splice.com/en/articles/14442749-getting-started-with-the-splice-mcp-server-beta) separately. Review credit costs before downloading.

## Connect Live or Max for Live

On Windows or macOS (Intel or Apple silicon), use a disposable Set. The local endpoints have no built-in authentication. Keep them on loopback and allow trusted clients only.

1. **Live** · Run `live-agent-bridge install --no-reload`. Select **AgentBridge** in an unused Control Surface row with input and output set to None. Check `live-agent-bridge doctor` and `live-agent-bridge call get_session --args '{"fresh":true}'`. The Remote Script uses port 9890.
2. **Max for Live** · Run `live-agent-bridge install-max`. Load one [LOM API Bridge](companion/README.md) MIDI effect into the test Set. Call `live-agent-bridge call m4l_bridge --args '{"action":"status"}'` and check both `connected` and `readiness.bootstrap.runtime_ready`. The device uses port 9878. A different installed version is preserved. Use `--destination` for a separate copy.
3. **Custom library** · Set `ABLETON_USER_LIBRARY` to the User Library folder for setup and runtime. Save your work before any required Live restart.

## CLI and write safeguards

Use `list`, `describe TOOL` and `call TOOL --stdin` for discovery, JSON Schema and UTF-8 input. The `session` command takes one JSON object per line, keeps subscriptions alive and stops on the first error.

```jsonl
{"id":1,"tool":"get_session","arguments":{"fresh":true}}
{"id":2,"tool":"m4l_bridge","arguments":{"action":"get","path":"live_set","object_type":"Song","member":"tempo"}}
```

CLI changes require `--write`. M4L set and call operations preview by default and also require `"write":true` to apply. Verify the exact target before editing and read it back afterwards. An interrupted command may have succeeded. Never automatically repeat an uncertain write.

## Development and testing

Install `python -m pip install ".[dev,audio]"` for development. Run `python -m pytest -q`. After tool changes reinstall the package, then run `python scripts/agent.py --sync` and `python scripts/agent.py --splice --sync` to refresh the Skill indexes.

The [cloud development container](.devcontainer/devcontainer.json) and [four-platform checks](.github/workflows/agent-interfaces.yml) test packaging, real MCP stdio, CLI and simulated devices. Linux supports offline and agent workflows. Native Live verification requires a Live computer. See [previous Windows measurements](docs/VERIFICATION.md), [acceptance steps](docs/ACCEPTANCE.md) and the [MIT license](LICENSE).
