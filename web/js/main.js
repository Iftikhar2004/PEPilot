// PEPilot Command Center: wires the API, the live event stream and the UI modules together.
import { api } from "./api.js";
import { appendEvent, emptyTrace, renderTrace } from "./brain.js";
import { renderCase, tickCountdowns } from "./casepanel.js";
import { focusCase, initMap, renderMap, setPickMode } from "./map.js";
import { renderChat, renderQuick } from "./phone.js";
import { hydrateIcons } from "./icons.js";
import { $, avatar, CHANNEL, h, icon, pretty, statusTag, time, toast } from "./ui.js";
import qrcode from "../vendor/qrcode.mjs";

const state = { selectedId: null, status: null, facilities: [], detail: null, offsetMs: 0, lastFocused: null };
const serverNow = () => new Date(Date.now() + state.offsetMs);
const syncClock = (iso) => { state.offsetMs = new Date(iso) - Date.now(); renderClock(); };

// ---------------------------------------------------------------- top bar
function renderClock() {
  const now = serverNow();
  const off = state.status?.clock_offset_hours || 0;
  $("#clock").replaceChildren(now.toLocaleString("en-GB", { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", second: "2-digit" }),
    off ? h("span", { class: "tag lilac offset" }, `+${off} h`) : "");
}

function chip(el, iconName, text, ok, title) {
  el.replaceChildren(icon(iconName, { size: 15, cls: ok ? "state-ok" : "state-warn" }), h("span", {}, text));
  if (title) el.title = title;
}

function renderChips(st) {
  const model = (st.llm.last_model_used || st.llm.chain[0] || "").split("/").pop();
  chip($("#llmChip"), "bot", st.llm.enabled ? model : "AI offline", st.llm.enabled,
    st.llm.enabled ? `AI model chain: ${st.llm.chain.join(" → ")} → human` : "No AI key configured: every step goes to a human");
  chip($("#waChip"), "message-circle", st.whatsapp.enabled ? "WhatsApp live" : "WhatsApp off", st.whatsapp.enabled,
    st.whatsapp.enabled ? "WhatsApp Cloud API connected" : "Add WhatsApp keys to .env (docs/SETUP_KEYS.md)");
  $("#timebar").classList.toggle("hidden", !st.demo_mode);
}

async function renderSafety() {
  const s = await api.safety();
  chip($("#safetyChip"), "shield-check", `Safety ${s.passed}/${s.total}`, s.passed === s.total, "Live guardrail self-test");
  $("#safetyList").replaceChildren(...s.checks.map((c) => h("li", {},
    icon(c.passed ? "circle-check" : "circle-x", { size: 17, cls: c.passed ? "pass" : "fail" }), c.name)));
}

function renderMetrics(m) {
  const tile = (v, label) => h("div", { class: "metric" }, h("span", { class: "v" }, v ?? "—"), h("span", { class: "label" }, label));
  $("#metrics").replaceChildren(
    tile(m.cases, "Cases"),
    tile(m.median_minutes_to_confirmed_stock != null ? `${m.median_minutes_to_confirmed_stock}m` : null, "To stock"),
    tile(`${m.doses_given}/${m.doses_total}`, "Doses"),
    tile(m.courses_completed, "Completed"),
    tile(m.open_escalations, "Need human"));
}

// ---------------------------------------------------------------- left column
function renderCaseList(cases) {
  $("#caseList").replaceChildren(...(cases.length ? cases.map((c) => h("li", {
    class: `case-item ${c.id === state.selectedId ? "active" : ""}`, onclick: () => select(c.id),
  },
  avatar("family", "user-round", { badge: (CHANNEL[c.channel] || CHANNEL.sim).icon }),
  h("div", { class: "main" },
    h("div", { class: "row" }, h("span", { class: "code" }, c.code), statusTag(c.status)),
    h("div", { class: "sub" }, `${time(c.created_at)} · ${c.patient_age != null ? c.patient_age + " years" : "age unknown"} · ${c.bite_site || "site unknown"}`))))
    : [h("li", { class: "empty-note" }, icon("inbox", { size: 26 }), "No cases yet. Start one with New report.")]));
}

function renderEscalations(list) {
  const open = list.filter((e) => e.status === "open");
  const count = $("#escCount");
  count.className = `tag ${open.length ? "coral" : "mint"}`;
  count.textContent = open.length ? `${open.length} open` : "All clear";
  $("#escList").replaceChildren(...(open.length ? open.map((e) => h("li", { class: "esc-item" },
    h("div", { class: "row" }, icon("siren", { size: 15 }),
      h("a", { href: "#", onclick: (ev) => { ev.preventDefault(); select(e.case_id); } }, e.case_code),
      h("span", { class: "grow muted" }, pretty(e.reason_code)),
      h("button", { class: "btn sm", onclick: () => act(() => api.resolve(e.id), "Resolved") }, icon("check", { size: 13 }), "Resolve")),
    h("p", {}, e.suggested_action)))
    : [h("li", { class: "empty-note" }, icon("circle-check", { size: 26 }), "Nothing needs a human right now.")]));
}

// ---------------------------------------------------------------- data loading
async function loadOverview() {
  const [st, facilities, cases, escs, metrics] = await Promise.all([
    api.status(), api.facilities(), api.cases(), api.escalations(), api.metrics()]);
  state.status = st;
  state.facilities = facilities;
  syncClock(st.now);
  renderChips(st);
  renderMetrics(metrics);
  renderCaseList(cases);
  renderEscalations(escs);
  return cases;
}

const ctx = {
  get facilities() { return state.facilities; },
  get regimens() { return state.status?.regimens || []; },
  serverNow,
  onReply: (raceId, facilityId, answer) => act(() => api.facilityReply({ race_id: raceId, facility_id: facilityId, answer }), `Facility answered ${answer.toUpperCase()}`),
  onDecide: (body) => act(() => api.decide(state.selectedId, body), "Clinician decision recorded"),
  onDoseGiven: (doseId) => act(() => api.doseGiven(doseId), "Dose recorded"),
  onResolve: (escId) => act(() => api.resolve(escId), "Escalation resolved"),
};

async function loadCase({ withTrace = false } = {}) {
  if (!state.selectedId) {
    state.detail = null;
    renderCase(null, ctx);
    renderChat(null);
    renderMap(state.facilities, null);
    if (withTrace) {
      emptyTrace();
      $("#brainCase").textContent = "Live plan & actions";
    }
    return;
  }
  const [detail, events] = await Promise.all([api.caseDetail(state.selectedId), withTrace ? api.events(state.selectedId) : null]);
  state.detail = detail;
  renderCase(detail, ctx);
  renderChat(detail);
  renderMap(state.facilities, detail);
  const focusKey = `${detail.id}:${detail.lat}:${detail.facility?.id}`;
  if (focusKey !== state.lastFocused) { focusCase(detail); state.lastFocused = focusKey; }
  if (events) { renderTrace(events); $("#brainCase").textContent = `Case ${detail.code}`; }
}

async function select(id) {
  state.selectedId = id;
  await loadCase({ withTrace: true });
  await loadOverview();
}

async function act(fn, okMsg) {
  try {
    await fn();
    if (okMsg) toast(okMsg, "ok");
  } catch (e) {
    toast(e.message, "warn");
  }
  refreshSoon();
}

let timer = null;
function refreshSoon() {
  clearTimeout(timer);
  timer = setTimeout(async () => { await loadOverview(); await loadCase(); }, 250);
}

// ---------------------------------------------------------------- live stream
function connectStream() {
  const es = new EventSource("/api/stream");
  es.onmessage = (msg) => {
    const ev = JSON.parse(msg.data);
    if (ev.type === "agent_event") {
      if (!state.selectedId && ev.event.case_id) { select(ev.event.case_id); return; }
      if (ev.event.case_id === state.selectedId) appendEvent(ev.event);
    }
    if (ev.type === "clock") syncClock(ev.now);
    if (ev.type === "reset") { state.selectedId = null; loadCase({ withTrace: true }); }
    refreshSoon();
  };
  es.onerror = () => { /* the browser reconnects automatically */ };
}

// ---------------------------------------------------------------- family phone
async function say(payload) {
  try {
    const res = await api.familySay({ case_id: state.selectedId, ...payload });
    if (state.selectedId !== res.case_id) await select(res.case_id);
  } catch (e) {
    toast(e.message, "warn");
  }
}

function wire() {
  $("#composer").addEventListener("submit", (e) => {
    e.preventDefault();
    const text = $("#msgInput").value.trim();
    if (!text) return;
    $("#msgInput").value = "";
    say({ text });
  });
  renderQuick((text) => { $("#msgInput").value = text; $("#msgInput").focus(); });
  $("#shareLoc").addEventListener("click", () => setPickMode((lat, lng) => say({ lat, lng })));
  $("#useDemoLoc").addEventListener("click", () => {
    setPickMode(null);
    const [lat, lng] = state.status.demo_bite_location;
    say({ lat, lng });
  });
  $("#newReport").addEventListener("click", () => {
    state.selectedId = null;
    loadCase({ withTrace: true });
    loadOverview();
    $("#msgInput").focus();
  });
  for (const b of document.querySelectorAll("#timebar button[data-hours], #timebar button[data-preset]")) {
    b.addEventListener("click", () => act(async () => {
      const res = await api.time(b.dataset.preset ? { preset: b.dataset.preset } : { hours: Number(b.dataset.hours) });
      syncClock(res.now);
    }, "Time Machine moved the clock"));
  }
  $("#resetDemo").addEventListener("click", () => {
    if (confirm("Delete all demo cases and start fresh?")) act(api.reset, "Demo reset");
  });
  $("#safetyChip").addEventListener("click", () => $("#safetyDialog").showModal());
  $("#tryChip").addEventListener("click", () => {
    const url = `${location.origin}/chat`;
    const qr = qrcode(0, "M");
    qr.addData(url);
    qr.make();
    $("#qr").innerHTML = qr.createSvgTag({ cellSize: 6, margin: 2, scalable: true });
    $("#tryLink").href = url;
    $("#tryLink").textContent = url;
    $("#tryDialog").showModal();
  });
}

// ---------------------------------------------------------------- boot
(async function boot() {
  hydrateIcons();
  wire();
  const st = await api.status();
  initMap(st.demo_bite_location);
  const cases = await loadOverview();
  await renderSafety();
  const linked = Number(new URLSearchParams(location.search).get("case"));
  if (linked && cases.some((c) => c.id === linked)) await select(linked);
  else if (cases.length) await select(cases[0].id);
  else await loadCase({ withTrace: true });
  connectStream();
  setInterval(() => { renderClock(); tickCountdowns(serverNow); }, 1000);
  setInterval(refreshSoon, 15000);
})();
