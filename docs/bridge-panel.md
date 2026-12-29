# LOM API Bridge · Presentation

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
