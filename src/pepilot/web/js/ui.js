// Small DOM helpers shared by the dashboard and the web chat.
import { icon } from "./icons.js";

export const $ = (sel, root = document) => root.querySelector(sel);

export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "html") el.innerHTML = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

export { icon };

export const time = (iso) => (iso ? String(iso).slice(11, 16) : "");
export const dayTime = (iso) => {
  if (!iso) return "";
  return new Date(iso).toLocaleString("en-GB", { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
};
export const pretty = (s) => String(s || "").replaceAll("_", " ").toLowerCase();

// Messages may carry emoji for WhatsApp; the web UI shows clean text instead.
const EMOJI = /[\p{Extended_Pictographic}\u{FE0F}\u{200D}\u{20E3}]/gu;
export const clean = (s) => String(s || "").replace(EMOJI, "").replace(/[ \t]{2,}/g, " ").replace(/^\s+/gm, (m) => m.replace(/[ \t]/g, ""));

const ARABIC = /[؀-ۿ]/;
// Messages carry Urdu + English paragraphs: render each with the right direction and font.
export function bilingual(text) {
  const frag = document.createDocumentFragment();
  for (const para of clean(text).split(/\n\n+/)) {
    const p = para.trim();
    if (!p || /^[—\-\s]+$/.test(p)) continue;
    frag.append(h("p", { class: ARABIC.test(p) ? "urdu" : "", dir: "auto" }, p));
  }
  return frag;
}

export function toast(msg, kind = "info") {
  const name = { ok: "circle-check", warn: "circle-alert", info: "info" }[kind] || "info";
  const t = h("div", { class: `toast ${kind}` }, icon(name, { size: 16 }), clean(msg));
  document.body.append(t);
  setTimeout(() => t.remove(), 3200);
}

export const STATUS = {
  REPORTED: ["amber", "Reported"], TRIAGING: ["amber", "Triaging"], SEARCHING: ["blue", "Finding vaccine"],
  STOCK_CONFIRMED: ["green", "Stock confirmed"], BOOKED: ["green", "Booked"], AWAITING_CLINICIAN: ["violet", "Needs clinician"],
  COURSE_ACTIVE: ["teal", "Course active"], COMPLETED: ["green", "Completed"], ESCALATED: ["red", "Escalated"],
  REFERRED: ["red", "Referred"], LOST_TO_FOLLOW_UP: ["red", "Lost to follow-up"], CLOSED: ["", "Closed"],
};

export function statusTag(status) {
  const [cls, label] = STATUS[status] || ["", pretty(status)];
  return h("span", { class: `chip ${cls}` }, label);
}

export function avatar(kind, iconName, { size = "", badge = null } = {}) {
  const sz = { sm: 14, lg: 20 }[size] || 16;
  return h("span", { class: `avatar ${kind} ${size}`.trim() }, icon(iconName, { size: sz }),
    badge ? h("span", { class: "badge" }, icon(badge, { size: 10, stroke: 2.2 })) : null);
}

// ---------------------------------------------------------------- vaccination card
const shortDate = (iso) => new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short" });
const weekday = (iso) => new Date(iso).toLocaleDateString("en-GB", { weekday: "short" });
const TILT = [-9, 6, -4, 8, -7];

/* The anti-rabies vaccination card. doses: [{id, day, due_at, status, given_at, missed_reason}].
   opts.fresh: Set of dose ids that were just stamped (they get the stamp-down motion once).
   opts.onGiven(id): adds a "Mark given" button to doses that are not given yet. */
export function vaxCard({ code, meta = [], doses, fresh = new Set(), onGiven = null }) {
  const nextId = doses.find((d) => d.status === "scheduled")?.id;
  const cells = doses.map((d, i) => {
    let slot;
    if (d.status === "given") {
      slot = h("div", { class: `stamp ${fresh.has(d.id) ? "fresh" : ""}`, style: `--tilt:${TILT[i % TILT.length]}deg` },
        h("div", {}, "Given", h("small", {}, shortDate(d.given_at || d.due_at))));
    } else if (d.status === "missed") {
      slot = h("div", { class: "stamp missed", style: `--tilt:${TILT[i % TILT.length] / 2}deg` },
        h("div", {}, "Missed", d.missed_reason ? h("small", {}, pretty(d.missed_reason)) : null));
    } else {
      slot = h("div", { class: `due-box ${d.id === nextId ? "next" : ""}` },
        h("div", {}, d.id === nextId ? "Next" : "Due", h("b", {}, shortDate(d.due_at)), weekday(d.due_at)));
    }
    return h("div", { class: "vax-dose" },
      h("div", { class: "vax-day" }, `Day ${d.day}`),
      h("div", { class: "vax-slot" }, slot),
      h("div", { class: "vax-date" }, d.status === "given" ? "Dose recorded" : d.status === "missed" ? `Was due ${shortDate(d.due_at)}` : "Not yet given"),
      onGiven ? h("div", { class: "vax-act" }, d.status !== "given"
        ? h("button", { class: "btn sm", type: "button", onclick: () => onGiven(d.id) }, icon("check", { size: 13 }), "Mark given") : null) : null);
  });
  const grid = h("div", { class: "vax-doses" }, cells);
  grid.style.setProperty("--n", Math.min(doses.length, 5));
  return h("div", { class: "vax" },
    h("div", { class: "vax-head" },
      h("div", { class: "vax-title" }, "Anti-rabies vaccination card", h("span", { class: "urdu" }, "ریبیز ویکسین کارڈ")),
      code ? h("span", { class: "vax-code" }, code) : null),
    meta.length ? h("div", { class: "vax-meta" }, meta.map(([k, v]) => h("span", {}, `${k} `, h("b", {}, v)))) : null,
    grid);
}

/* One square per dose for table rows. given / total come from the case list; next marks the upcoming one. */
export function vaxMini(given, total, label) {
  if (!total) return h("span", { class: "muted vax-none" }, label || "Not scheduled");
  const boxes = Array.from({ length: total }, (_, i) => h("i", { class: i < given ? "given" : i === given ? "next" : "" }));
  return h("span", { class: "vax-mini", title: `${given} of ${total} doses given` }, boxes, h("span", { class: "vax-mini-label" }, `${given}/${total}`));
}

export const CHANNEL = {
  whatsapp: { icon: "message-circle", label: "WhatsApp" },
  web: { icon: "globe", label: "Web chat" },
  sim: { icon: "monitor", label: "Simulator" },
};
