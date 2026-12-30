/* Max jsui, 236 x 158. Only the disclosure is interactive. No outlets or LiveAPI. */
autowatch = 0;
inlets = 1;
outlets = 0;
mgraphics.init();
mgraphics.relative_coords = 0;
mgraphics.autofill = 0;

var mode = "starting", port = 0, clients = 0, expanded = false;
var bg = [0.102, 0.114, 0.125], paper = [0.946, 0.958, 0.96];
var muted = [0.68, 0.732, 0.76], divider = [0.24, 0.27, 0.29];
var mint = [0.40, 0.90, 0.75], amber = [1, 0.74, 0.40], coral = [1, 0.53, 0.48];
var footer = [0.145, 0.163, 0.18];
var timeout = new Task(function () {
    mode = "offline";
    port = clients = 0;
    mgraphics.redraw();
}, this);
// The existing Node heartbeat arrives every 3 s. Also expire a missing first frame.
timeout.schedule(8000);

function state(kind, number, count) {
    var changed;
    if (["starting", "ready", "busy", "error", "offline"].indexOf(kind) < 0 ||
            typeof number !== "number" || number < 0 || number > 65535 || number !== Math.floor(number) ||
            typeof count !== "number" || count < 0 || !isFinite(count) || count !== Math.floor(count) ||
            (kind === "ready" && !number)) {
        kind = "invalid";
    }
    if (kind === "offline" || kind === "invalid" || kind === "busy") { number = count = 0; }
    changed = mode !== kind || port !== number || clients !== count;
    mode = kind;
    port = number;
    clients = count;
    timeout.cancel();
    timeout.schedule(8000);
    if (changed) { mgraphics.redraw(); }
}
function freebang() { timeout.cancel(); }

function onclick(x, y) {
    if (x >= 0 && x < 236 && y >= 128 && y < 158) {
        expanded = !expanded;
        mgraphics.redraw();
    }
}
onclick.local = 1;

function ink(c) { mgraphics.set_source_rgba(c[0], c[1], c[2], 1); }
function rect(x, y, w, h, c) {
    ink(c); mgraphics.rectangle(x, y, w, h); mgraphics.fill();
}
function dot(x, y, radius, c) {
    ink(c); mgraphics.ellipse(x - radius, y - radius, 2 * radius, 2 * radius); mgraphics.fill();
}
function text(label, x, y, size, c, bold) {
    ink(c);
    if (bold) { mgraphics.select_font_face("Arial", "bold"); }
    else { mgraphics.select_font_face("Arial"); }
    mgraphics.set_font_size(size); mgraphics.move_to(x, y); mgraphics.show_text(label);
}
function paint() {
    var ready = mode === "ready";
    var accent = ready ? mint : mode === "starting" || mode === "offline" ? amber : coral;
    var label = ready ? (clients ? "Connected" : "Ready") :
        mode === "busy" ? "Port in use" : mode === "offline" ? "Offline" :
        mode === "starting" ? "Starting" : "Setup error";
    var hint = ready ? (clients ? "Local socket connected" : "Waiting for a local client") :
        mode === "busy" ? "Check for a second instance" :
        mode === "offline" ? "No current listener signal" :
        mode === "invalid" ? "Invalid panel status" :
        mode === "starting" ? "Waiting for Max and Node" : "Check the Max console";
    var endpoint = port ? "127.0.0.1:" + port : "Unavailable";
    var count = port ? clients + (clients === 1 ? " client" : " clients") : "";
    rect(0, 0, 236, 158, bg);
    // Bridge symbol and fixed scope. Never infer the caller's write permissions.
    rect(13, 19, 17, 2, muted);
    rect(13, 13, 2, 13, muted);
    rect(28, 13, 2, 13, muted);
    rect(18, 16, 2, 8, muted);
    rect(23, 16, 2, 8, muted);
    text("HuaiDJ LOM Bridge", 37, 24, 12, paper, true);
    text("LOCAL ONLY", 161, 23, 10, muted, true);
    rect(13, 35, 210, 1, divider);
    dot(19, 55, 5, accent);
    text(label, 34, 62, 21, accent, true);
    if (expanded) {
        text(hint, 13, 82, 12, paper);
        text("Listener", 13, 101, 11, muted);
        text(endpoint, 78, 101, 12, paper, true);
        text("Clients", 13, 119, 11, muted);
        text(port ? String(clients) : "Unknown", 78, 119, 12, paper, true);
    } else {
        text(port ? endpoint : hint, 13, 84, 12, paper);
        text(count, 164, 84, 12, muted);
        rect(13, 96, 210, 1, divider);
        text("Writes preview by default", 13, 116, 12, muted);
    }
    rect(0, 128, 236, 30, footer);
    ink(paper);
    mgraphics.move_to(14, expanded ? 145 : 141);
    mgraphics.line_to(18, expanded ? 141 : 145);
    mgraphics.line_to(22, expanded ? 145 : 141);
    mgraphics.set_line_width(1.6);
    mgraphics.stroke();
    text("Diagnostics", 30, 147, 12, paper, true);
    text("View only", 174, 147, 11, muted);
}
