// Small DOM helpers shared by all dashboard modules.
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

export const time = (iso) => (iso ? String(iso).slice(11, 16) : "");
export const dayTime = (iso) => {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString("en-GB", { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
};
export const pretty = (s) => String(s || "").replaceAll("_", " ").toLowerCase();

const ARABIC = /[؀-ۿ]/;
// Messages carry Urdu + English paragraphs: render each with the right direction and font.
export function bilingual(text) {
  const frag = document.createDocumentFragment();
  for (const para of String(text).split(/\n\n+/)) {
    if (!para.trim() || para.trim() === "— — —") continue;
    frag.append(h("p", { class: ARABIC.test(para) ? "urdu" : "", dir: "auto" }, para));
  }
  return frag;
}

export function toast(msg) {
  const t = h("div", { class: "toast" }, msg);
  document.body.append(t);
  setTimeout(() => t.remove(), 3500);
}

export function statusChip(status) {
  return h("span", { class: `status ${status}` }, pretty(status));
}
