---
name: huaidj-live-agent-bridge
description: Connect to HuaiDJ AgentBridge and the Max for Live LOM API Bridge, inspect LiveAPI objects, preview M4L changes, observe properties and check Live session state. Use for live-agent-bridge, m4l_bridge, Max for Live 设备 and AgentBridge tasks.
---

# HuaiDJ Live Agent Bridge · Max for Live

Use the configured LiveAgentBridge tools or the checkout's `.venv/bin/live-agent-bridge` on macOS/Linux and `.venv\Scripts\live-agent-bridge.exe` on Windows. For a separate installation use the executable from the agent config.

- Read `list` and `describe TOOL` for available tools, schemas and CLI policy. Use the [generated index](references/tools.md) for discovery. In a cloud checkout verify offline operation with `call lom_catalog --args '{"query":"tempo"}'`. Keep the device and control surface on loopback.
- For the AgentBridge control surface use `live_status` and `get_session` with `{"fresh":true}`. Verify transport, recording, Set and targets. For M4L use `call m4l_bridge --args '{"action":"status"}'`. Check `connected`, `readiness.status == "ok"`, `readiness.bootstrap.native_ready`, `readiness.bootstrap.runtime_ready`, and no bootstrap error. Installed files alone do not imply a running device.
- Read Max independently with `m4l_bridge` and `{"action":"get","path":"live_set","object_type":"Song","member":"tempo"}`. If both paths are available, compare the tempo and target before any edit. If the device is absent, report it and leave the open Set unchanged.
- For version-dependent features, use `m4l_bridge` action `capabilities` with the current path, object_type and member. Require `exposed=true` and the requested action in `access`. Stop on absent, stale or unknown metadata. The four Clip scale properties added in Live 12.4.15 are checked on each request. Never infer support from version strings alone.
- Send UTF-8 JSON via `call TOOL --stdin`. For subscriptions keep one `session` process alive and send lines such as `{"id":1,"tool":"m4l_bridge","arguments":{"action":"status"}}`. Use observe, poll and unobserve with the same owner. Inspect each reply before sending dependent actions.
- Preserve the original Set. Resolve the exact target, preview M4L set/call with `write=false`, and check the proposed values. Only for an authorized edit pass `write=true` and CLI `--write`. Read back the target. A timeout or partial result can follow a committed write. Stop, inspect and never replay it on another connection.
