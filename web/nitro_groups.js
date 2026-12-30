import { app } from "../../scripts/app.js";

const NODES = ["NitroPromptSaver", "NitroPromptLoader"];
const ACTIVE = 0;
const BYPASS = 4;
const PROP = "nitro_group";

function isInside(node, group) {
    const [x, y] = group.pos;
    const [w, h] = group.size;
    const cx = node.pos[0] + node.size[0] / 2;
    const cy = node.pos[1] + node.size[1] / 2;
    return cx >= x && cx <= x + w && cy >= y && cy <= y + h;
}

function toggleGroup(node) {
    const graph = node.graph;
    const name = (node.properties[PROP] || "").trim().toLowerCase();
    // празно поле = групата, в която стои самият нод
    const groups = (graph._groups || []).filter((g) =>
        name ? g.title.trim().toLowerCase() === name : isInside(node, g));
    if (!groups.length) {
        alert(name ? `Няма група с име "${node.properties[PROP]}"`
                   : "Напишете име на група или сложете нода в група.");
        return;
    }
    // Nitro нодовете не се изключват, заглушените (mute) не се пипат
    const members = graph._nodes.filter((n) =>
        !NODES.includes(n.comfyClass) && (n.mode === ACTIVE || n.mode === BYPASS) &&
        groups.some((g) => isInside(n, g)));
    const mode = members.some((n) => n.mode === ACTIVE) ? BYPASS : ACTIVE;
    members.forEach((n) => (n.mode = mode));
    graph.setDirtyCanvas(true, true);
}

app.registerExtension({
    name: "NitroPromptSaver.groups",
    nodeCreated(node) {
        if (!NODES.includes(node.comfyClass)) return;
        // ComfyUI слага "randomize" по подразбиране; номерът трябва да стои
        const control = node.widgets.find((w) => w.name === "control_after_generate");
        if (control) control.value = "fixed";
        node.properties ||= {};
        node.properties[PROP] ??= "";
        const field = node.addWidget("text", "група", "", (v) => (node.properties[PROP] = v),
                                     { serialize: false });
        field.serialize = false;
        const button = node.addWidget("button", "Вкл./изкл. група", null, () => toggleGroup(node),
                                      { serialize: false });
        button.serialize = false;
        const onConfigure = node.onConfigure;
        node.onConfigure = function (...args) {
            onConfigure?.apply(this, args);
            field.value = this.properties[PROP] ?? "";
        };
    },
});
