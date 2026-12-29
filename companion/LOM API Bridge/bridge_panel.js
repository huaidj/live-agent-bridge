/* Passive Max jsui. No LiveAPI calls, interaction, network or file access. */
autowatch = 0;
inlets = 1;
outlets = 0;
mgraphics.init();
mgraphics.relative_coords = 0;
mgraphics.autofill = 0;

var mode = "starting", port = 0, clients = 0;
var bg = [0.102, 0.114, 0.125], paper = [0.936, 0.945, 0.948];
var grey = [0.646, 0.697, 0.719], line = [0.222, 0.248, 0.259];
var green = [0.451, 0.880, 0.748], amber = [1.000, 0.725, 0.370], red = [1, 0.484, 0.426];
var timeout = new Task(function () {
    mode = "offline"; clients = 0; mgraphics.redraw();
}, this);

function state(kind, number, count) {
    var changed = mode !== kind || port !== number || clients !== count;
    mode = kind;
    port = number;
    clients = count;
    timeout.cancel();
    timeout.schedule(8000);
    if (changed) { mgraphics.redraw(); }
}
function freebang() { timeout.cancel(); }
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
    var ok = mode === "ready";
    var problem = mode === "busy" || mode === "error" || mode === "offline";
    var accent = ok ? green : problem ? red : amber;
    var label = ok ? (clients ? "Connected" : "Listening") :
        mode === "busy" ? "Port in use" : mode === "offline" ? "Offline" :
        mode === "error" ? "Check setup" : "Starting";
    var heights = [6, 12, 18, 10, 6], i;
    rect(0, 0, 236, 158, bg);
    for (i = 0; i < heights.length; i++) {
        rect(14 + i * 4, 21 - heights[i] / 2, 2, heights[i], accent);
    }
    text("Live Bridge", 40, 26, 14, paper, true);
    text("HuaiDJ", 186, 25, 11, grey, true);
    rect(14, 39, 208, 1, line);
    dot(19, 67, 4, accent);
    text(label, 32, 75, 23, paper, true);
    text(ok ? "Max for Live   /   Local only" : problem ? "Check device and port" :
         "Waiting for Max and Node", 33, 94, 11, grey);
    rect(14, 110, 208, 1, line);
    text("PORT", 14, 129, 9, grey, true);
    text(port > 0 ? String(port) : "—", 14, 147, 15, paper, true);
    text("CLIENTS", 91, 129, 9, grey, true);
    text(ok ? String(clients) : "—", 91, 147, 15, paper, true);
    text("MIDI", 168, 129, 9, grey, true);
    text("Thru", 168, 147, 15, paper, true);
}
