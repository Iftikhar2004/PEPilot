// Agent Brain: the live trace of triggers, plans, tool calls, guard decisions and human actions.
import { h, time } from "./ui.js";

const ICONS = { trigger: "⚡", plan: "🧭", tool: "🔧", guard: "🛡️", error: "⚠️", system: "⚙️", human: "👤" };
const ACTOR_LABEL = { llm: "AI agent", human: "human", system: "safety" };

function io(ev) {
  if (!ev.input && !ev.output) return null;
  const body = [];
  if (ev.input && Object.keys(ev.input).length) body.push("input  " + JSON.stringify(ev.input, null, 1));
  if (ev.output) body.push("output " + JSON.stringify(ev.output, null, 1));
  if (!body.length) return null;
  return h("details", { class: "io" }, h("summary", {}, "details"), h("pre", {}, body.join("\n\n")));
}

export function eventNode(ev) {
  const model = ev.kind === "plan" && ev.output?.model ? h("span", { class: "muted small mono" }, ev.output.model) : null;
  return h("li", { class: `ev ${ev.kind}` },
    h("span", { class: "ico" }, ICONS[ev.kind] || "•"),
    h("div", {},
      h("div", { class: "meta" },
        h("span", { class: "time" }, time(ev.ts)),
        h("span", { class: `actor ${ev.actor}` }, ACTOR_LABEL[ev.actor] || ev.actor),
        ev.tool ? h("span", { class: "tool" }, ev.tool + "()") : null,
        ev.duration_ms != null && ev.kind !== "trigger" ? h("span", { class: "muted small" }, `${ev.duration_ms} ms`) : null,
        model),
      ev.reason ? h("div", { class: "reason" }, ev.reason) : null,
      io(ev)));
}

export function renderTrace(events) {
  const list = document.getElementById("trace");
  list.replaceChildren(...events.map(eventNode));
  list.scrollTop = list.scrollHeight;
}

export function appendEvent(ev) {
  const list = document.getElementById("trace");
  const nearBottom = list.scrollHeight - list.scrollTop - list.clientHeight < 120;
  list.append(eventNode(ev));
  if (nearBottom) list.scrollTop = list.scrollHeight;
}
