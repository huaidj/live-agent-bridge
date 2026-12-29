/* Actual jsui + node.script + bootstrap, with stand-ins for Max-only host calls.
   Never instantiate LiveAPI or connect to the default bridge port. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const net = require("node:net");
const {once} = require("node:events");
const {setTimeout: delay} = require("node:timers/promises");
const {test} = require("node:test");
const vm = require("node:vm");
const dir = path.resolve(__dirname, "..", "companion", "LOM API Bridge");
const read = file => fs.readFileSync(path.join(dir, file), "utf8");

function display() {
    const calls = [];
    const graphics = {};
    for (const key of ["init", "redraw", "set_source_rgba", "rectangle", "ellipse", "fill",
        "select_font_face", "set_font_size", "move_to", "line_to", "set_line_width", "stroke", "show_text"]) {
        graphics[key] = (...args) => calls.push([key, ...args]);
    }
    const ui = {
        mgraphics: graphics,
        Task: class {
            constructor(fn) { this.fire = fn; }
            cancel() { this.ms = 0; }
            schedule(ms) { this.ms = ms; }
        }
    };
    vm.runInNewContext(read("bridge_panel.js"), ui);
    ui.render = name => {
        calls.length = 0;
        ui.paint();
        if (name && process.env.PANEL_FRAMES) {
            fs.writeFileSync(path.join(process.env.PANEL_FRAMES, name + ".json"), JSON.stringify(calls));
        }
        return calls.filter(([op]) => op === "show_text").map(([, text]) => text);
    };
    return ui;
}

test("one presentation object, one listener, direct MIDI and unchanged deferred routes", () => {
    const p = JSON.parse(read("LOM_API_Bridge.maxpat")).patcher;
    assert.equal(p.openinpresentation, 1);
    assert.equal(p.devicewidth, 236);
    const boxes = p.boxes.map(b => b.box);
    assert.deepEqual(boxes.filter(b => b.presentation).map(b => b.id), ["panel"]);
    const panel = boxes.find(b => b.id === "panel");
    assert.equal(panel.filename, "bridge_panel.js");
    assert.deepEqual(panel.presentation_rect, [0, 0, 236, 158]);
    assert.equal(panel.numoutlets, 0);
    assert.equal(panel.parameter_enable, 0);
    assert.equal(boxes.filter(b => b.text?.startsWith("node.script ")).length, 1);
    const links = p.lines.map(({patchline:l}) => l.source.join(":") + ">" + l.destination.join(":"));
    assert.deepEqual(links.sort(), [
        "midi-in:0>midi-out:0", "device-ready:0>ready-defer:0", "ready-defer:0>ready-message:0",
        "ready-message:0>runtime:0", "node:0>ui-route:0", "ui-route:0>ui-state:0",
        "ui-state:0>panel:0", "ui-route:1>request-defer:0", "request-defer:0>runtime:0",
        "runtime:0>node:0", "close:0>shutdown:0", "shutdown:0>node:0"
    ].sort());
});

test("view-only disclosure, no invented port or stale count, and recovery", () => {
    const ui = display();
    assert.equal(ui.outlets, 0);
    assert.equal(ui.timeout.ms, 8000);
    assert(ui.render().includes("Starting"));
    ui.timeout.fire();
    assert(ui.render().includes("Offline"));
    ui.state("ready", 65535, 8);
    assert(ui.render().includes("8 clients"));
    ui.onclick(10, 127);
    assert(!ui.expanded);
    ui.onclick(210, 140);
    assert(ui.render().includes("127.0.0.1:65535"));
    ui.timeout.fire();
    assert(ui.render("offline").includes("Unknown"));
    assert(!ui.render().join(" ").includes("65535"));
    ui.state("ready", 0, 1);
    assert(ui.render().includes("Invalid panel status"));
    ui.state("ready", 9878, 1);
    assert(ui.render().includes("Connected"));
    ui.onclick(10, 145);
    assert(ui.render().includes("Writes preview by default"));
    assert(ui.render().includes("View only"));
    ui.freebang();
    assert.equal(ui.timeout.ms, 0);
});

async function until(condition) {
    for (let i = 0; i < 200; ++i) {
        if (condition()) return;
        await delay(10);
    }
    assert.fail("Missing panel state");
}

function fixture(port) {
    const ui = display(), handlers = {};
    let schema = "";
    const max = {
        File: class {
            constructor() { this.position = 0; this.isopen = !!schema; this.eof = schema.length; }
            readstring(n) { this.position += n; return schema.slice(this.position - n, this.position); }
            close() { this.isopen = false; }
        },
        outlet: (_, action, ...args) => handlers[action](...args)
    };
    vm.runInNewContext(read("max_lom_runtime.js"), max);
    const api = {
        addHandler: (key, fn) => { handlers[key] = fn; },
        post() {},
        outlet: (action, ...args) => {
            if (action === "panel") ui.state(...args);
            else if (action === "request_readiness") max.request_readiness();
            else throw Error("Unexpected Max action " + action);
        }
    };
    vm.runInNewContext(read("node_bridge.js"), {
        require: name => name === "max-api" ? api : require(name),
        __dirname: dir, module: {}, Buffer, setInterval, clearInterval, setTimeout, clearTimeout,
        process: {env: {ABLETON_MAX_PORT: String(port)}, once() {}}
    });
    return {ui, max, restore: () => { schema = read("lom_schema.json"); }, close: handlers.shutdown};
}

test("real Node loopback, Max bootstrap failure/recovery, sockets and port collision", async t => {
    const f = fixture(0);
    t.after(f.close);
    const ui = f.ui;
    await until(() => ui.port > 0);
    assert(ui.render().includes("Starting"));
    f.max.ready(); // Max File is unavailable in this fixture until restore().
    assert(ui.render("error").includes("Setup error"));
    f.restore();
    f.max.ready();
    assert(ui.render("ready").includes("Ready"));
    assert(ui.render().includes("0 clients"));
    const second = fixture(ui.port);
    t.after(second.close);
    await until(() => second.ui.mode === "busy");
    second.ui.onclick(25, 140);
    assert(second.ui.render("busy").includes("Port in use"));
    assert(second.ui.render().includes("Unavailable"));
    const client = net.connect(ui.port, "127.0.0.1");
    t.after(() => client.destroy());
    await once(client, "connect");
    await until(() => ui.clients === 1);
    assert(ui.render("connected").includes("1 client"));
    ui.onclick(10, 138);
    assert(ui.render("diagnostics").includes("Local socket connected"));
    client.destroy();
    await until(() => ui.clients === 0);
    assert(ui.render().includes("Waiting for a local client"));
    assert(ui.render().includes("Ready"));
});

test("capabilities reflect current, missing and stale LiveAPI.info without native reads or writes", () => {
    const schema = JSON.parse(read("lom_schema.json"));
    const {createLomBridge} = require(path.join(dir, "max_lom_runtime.js"));
    let info = "id 27\ntype Clip\nproperty scale_name symbol";
    const engine = createLomBridge(schema, {makeAPI: (_, path) => ({id: 27, type: "Clip", path, info})});
    const req = {op: "capabilities", path: "live_set tracks 0 clip_slots 0 clip",
        object_type: "Clip", member: "scale_name"};
    const feature = () => engine.request(req).members[0];
    assert.equal(feature().exposed, true);
    info = "id 27\ntype Clip\nproperty name symbol";
    assert.equal(feature().exposed, false);
    info = "id 26\ntype Clip\nproperty scale_name symbol";
    assert.equal(feature().exposed, null);
    info = "";
    assert.equal(feature().exposed, null);
});
