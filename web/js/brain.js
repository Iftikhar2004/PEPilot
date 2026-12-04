// Agent Brain: the live trace of triggers, plans, tool calls, guard decisions and human actions.
import { avatar, clean, h, icon, time } from "./ui.js";

const KIND = {
  trigger: { icon: "zap", label: "trigger" },
  plan: { icon: "compass", label: "plan" },
  tool: { icon: "wrench", label: "action" },
  guard: { icon: "shield-alert", label: "guard" },
  error: { icon: "triangle-alert", label: "handoff" },
  system: { icon: "settings", label: "state" },
  human: { icon: "user-round", label: "human" },
};
const ACTOR = {
  llm: { cls: "ai", icon: "bot", label: "AI agent" },
  human: { cls: "human", icon: "user-round", label: "Human" },
  system: { cls: "system", icon: "shield-check", label: "System" },
};

function io(ev) {
  const body = [];
  if (ev.input && Object.keys(ev.input).length) body.push("input  " + JSON.stringify(ev.input, null, 1));
  if (ev.output) body.push("output " + JSON.stringify(ev.output, null, 1));
  if (!body.length) return null;
  return h("details", { class: "io" }, h("summary", {}, icon("chevron-right", { size: 12 }), "Details"),
    h("pre", {}, body.join("\n\n")));
}

// Some models write their plan as JSON; show the human-readable part.
function readable(text) {
  const t = String(text).trim();
  if (t.startsWith("{")) {
    try {
      const o = JSON.parse(t);
      return clean(o.reason || o.plan || o.thought || Object.values(o).join(" · "));
    } catch { /* not JSON */ }
  }
  return clean(t);
}

export function eventNode(ev) {
  const a = ACTOR[ev.actor] || ACTOR.system;
  const k = KIND[ev.kind] || KIND.system;
  const model = ev.kind === "plan" && ev.output?.model ? h("span", { class: "dur" }, ev.output.model) : null;
  return h("li", { class: `ev ${ev.kind}` },
    avatar(a.cls, a.icon, { size: "sm" }),
    h("div", {},
      h("div", { class: "meta" },
        h("span", { class: "actor" }, a.label),
        h("span", { class: "kind", title: k.label }, icon(k.icon, { size: 12 })),
        ev.tool ? h("span", { class: "tool" }, ev.tool) : null,
        h("span", { class: "time" }, time(ev.ts)),
        ev.duration_ms != null && ev.kind === "tool" ? h("span", { class: "dur" }, `${ev.duration_ms} ms`) : null,
        model),
      ev.reason ? h("div", { class: "reason" }, readable(ev.reason)) : null,
      io(ev)));
}

export function renderTrace(events) {
  const list = document.getElementById("trace");
  list.replaceChildren(...events.map(eventNode));
  list.scrollTop = list.scrollHeight;
}

export function appendEvent(ev) {
  const list = document.getElementById("trace");
  const nearBottom = list.scrollHeight - list.scrollTop - list.clientHeight < 140;
  list.append(eventNode(ev));
  if (nearBottom) list.scrollTop = list.scrollHeight;
}

export function emptyTrace() {
  const list = document.getElementById("trace");
  list.replaceChildren(h("li", { class: "empty-note" }, icon("brain-circuit", { size: 28 }),
    "The agent's plan, every tool call and every safety decision will stream here live."));
}
