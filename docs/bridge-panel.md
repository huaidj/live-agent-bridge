# HuaiDJ LOM API Bridge · Presentation

The 236 × 158 device view uses one Max `jsui` object. Open **Diagnostics** in the bottom strip to inspect the local listener and client count. Click the strip again to return. This changes only the view. The panel has no outlets, LiveAPI access, networking or parameter mappings.

| Display | Evidence |
| --- | --- |
| Starting | No ready signal yet. A bound port alone does not confirm Max readiness. |
| Ready | Node is listening and Max announced readiness. No socket is currently connected. |
| Connected | Same as Ready with at least one local TCP client. This does not establish client identity or MCP initialization. |
| Offline | A shutdown frame arrived or the panel received no heartbeat for eight seconds. No stale client count or port is shown. |
| Port in use | The bind attempt returned EADDRINUSE. Check for another instance. |
| Setup error | Listener or Max initialization failed, or a panel frame was invalid. Check Diagnostics and the Max console. |

**View only** applies to this panel. **Writes preview by default** describes the existing bridge policy. An external client can still explicitly request a write. There is no access-mode switch or permission indication here. The heartbeat describes the Node process and its last reported Max state, not a continuous probe of the Live Set.

## Review without Live

From the repository root, run `node --test tests/bridge_panel.cjs` with Node 22 or later. The fixture exercises the original routing graph, Max runtime bootstrap with a simulated File object and the shipped schema, missing schema recovery, loopback on an OS-assigned port, client disconnect and port collision. It substitutes Max host callbacks and captures drawing commands. It never creates a LiveAPI instance. The Python test wrapper runs the same checks when Node is available.

## Build a separate native MIDI effect

1. Only on the designated host, use a new blank Set and a new work folder. Copy the matching Max source, scripts, schema and license into it. Do not replace an installed device or open a user Set. Keep one bridge instance only.
2. In Live open a fresh **Max MIDI Effect** template for editing. Save As a new device in the work folder. Open `LOM_API_Bridge.maxpat` as patcher source in Max. Do not run two listeners. Close the source after copying its complete patching layer. In the disposable template replace its default objects with the copied graph, including the single direct midiin to midiout connection. Do not copy only the Presentation layer.
3. Check the Patcher Inspector. Enable **Open in Presentation**, set device width to 236, and confirm only `jsui bridge_panel.js` is presented at 0, 0, 236, 158. Confirm MIDI thru, the deferred live.thisdevice bootstrap, node.script, the panel route and shutdown wiring in patching mode. Save as a new .amxd using Max. Do not rename the JSON file to .amxd.
4. First validate an unfrozen copy with adjacent `bridge_panel.js`, `node_bridge.js`, `max_lom_runtime.js` and `lom_schema.json`. If freezing for distribution, review all dependencies including the dynamically opened JSON, freeze and save another copy. Reopen it in isolation and check Node can still read its files. Keep the folder-based version if standalone loading is unverified.
5. Record OS, CPU, Live and Max versions. Check clipping at normal and high DPI, both disclosure positions, and no patch cords. With permission for a read-only local client, confirm Ready → Connected → Ready. Verify no Set edit or playback is triggered by the panel. Never start a second real device to test contention. Exercise that case only with the fixture.

The source change does not rebuild the .amxd already tracked in the repository. Native save, freeze, MIDI transport and Device View are host acceptance steps.

[Presentation Mode](https://docs.cycling74.com/userguide/m4l/live_userinterfaces/) · [Device templates](https://docs.cycling74.com/userguide/m4l/live_creatingdevices/) · [Freezing](https://docs.cycling74.com/userguide/m4l/live_freezing/)

## Compatibility evidence · 2026-12-29

| Reference or target | How it is used |
| --- | --- |
| [Cycling '74 LOM](https://docs.cycling74.com/apiref/lom/) | The reference identifies Live 12.4.5. The companion schema records the same snapshot. A class entry does not guarantee availability on an actual target. |
| [Ableton Live 12 release notes](https://www.ableton.com/en/release-notes/live-12/) | The 12.4.15 section adds Clip root_note, scale_name, scale_mode and scale_intervals and updates Max to 9.1.5. The intended local baseline is Live 12.4.17 with bundled [Max 9.1.5](https://cycling74.com/releases/max/9.1.5). Confirm the running versions locally, including any external Max override. |
| [LiveAPI](https://docs.cycling74.com/apiref/js/liveapi/) and [Presentation](https://docs.cycling74.com/userguide/m4l/live_userinterfaces/) | Current online guides, no host patch number assumed. Keep live.thisdevice and deferlow. The panel consumes only existing Node state messages. No LiveAPI access from the UI. |

For the four later Clip members the MCP handler uses the existing capabilities operation for each request. It requires one matching member, positive exposure in current LiveAPI.info and documented access for that operation. Missing, conflicting or stale information can prevent a read even on a newer host. This is intentional. The preflight does not replace runtime identity checks. There is no new protocol operation. Other members retain existing behavior. Direct TCP clients bypass the MCP preflight. This is not a global read-only mode.

For local acceptance, compare M4L status fields (connected, readiness.status, bootstrap.native_ready, bootstrap.runtime_ready and bootstrap_error) with the panel. If a blank Set contains no Clip, skip the Clip check. Never create one just to test a capability. Only on a separately authorized disposable fixture, query capabilities with the confirmed Clip path and member. Do not issue a read unless the member is exposed and permits get. No writes or playback are needed.

### Optional native external research

The JS and patcher path requires no C/C++ external. If a separate compiled external is eventually needed, these are reference revisions, not dependencies or a verified build pair.

- [Cycling74/max-sdk at 15b6fe17eedc7c8a8b4ee249706d3aaf21e192fa](https://github.com/Cycling74/max-sdk/blob/15b6fe17eedc7c8a8b4ee249706d3aaf21e192fa/LICENSE.md)
- [Cycling74/max-sdk-base at c03a2922a2a8ff149165a1e2ea134e9321d6e202](https://github.com/Cycling74/max-sdk-base/blob/c03a2922a2a8ff149165a1e2ea134e9321d6e202/LICENSE.md)

Retain the applicable copyright and permission notices for SDK copies or substantial portions. Review each repository's LICENSE.md at the selected revision. No SDK files are redistributed here.
