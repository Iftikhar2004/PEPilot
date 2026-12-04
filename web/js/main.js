// PEPilot Command Center: wires the API, the live event stream and the UI modules together.
import { api } from "./api.js";
import { appendEvent, renderTrace } from "./brain.js";
import { renderCase, tickCountdowns } from "./casepanel.js";
import { focusCase, initMap, renderMap, setPickMode } from "./map.js";
import { renderChat, renderQuick } from "./phone.js";
import { $, h, pretty, statusChip, time, toast } from "./ui.js";
import qrcode from "../vendor/qrcode.mjs";

const CHANNEL_ICON = { whatsapp: "💬", web: "🌐", sim: "🖥" };
const state = { selectedId: null, status: null, facilities: [], detail: null, offsetMs: 0, lastFocused: null };
const serverNow = () => new Date(Date.now() + state.offsetMs);
const syncClock = (iso) => { state.offsetMs = new Date(iso) - Date.now(); renderClock(); };

// ---------------------------------------------------------------- top bar
function renderClock() {
  const now = serverNow();
  const off = state.status?.clock_offset_hours || 0;
  $("#clock").replaceChildren("🕒 ", now.toLocaleString("en-GB", { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", second: "2-digit" }),
    off ? h("span", { class: "offset", style: "margin-left:6px" }, `Time Machine +${off} h`) : "");
}

function renderChips(st) {
  const llm = $("#llmChip");
  llm.className = `chip ${st.llm.enabled ? "good" : "warn"}`;
  llm.textContent = st.llm.enabled ? `🧠 ${st.llm.last_model_used || st.llm.chain[0]}` : "🧠 AI offline: add GROQ_API_KEY";
  llm.title = st.llm.enabled ? `AI model chain: ${st.llm.chain.join(" → ")} → human` : "No AI key configured: every step goes to a human";
  const wa = $("#waChip");
  wa.className = `chip ${st.whatsapp.enabled ? "good" : "warn"}`;
  wa.textContent = st.whatsapp.enabled ? "💬 WhatsApp live" : "💬 WhatsApp not configured";
  $("#timebar").classList.toggle("hidden", !st.demo_mode);
  $("#demoBanner").classList.toggle("hidden", !st.demo_mode);
}

async function renderSafety() {
  const s = await api.safety();
  const chip = $("#safetyChip");
  chip.className = `chip ${s.passed === s.total ? "good" : "warn"}`;
  chip.textContent = `🛡️ Safety checks ${s.passed}/${s.total}`;
  $("#safetyList").replaceChildren(...s.checks.map((c) => h("li", {}, `${c.passed ? "✅" : "❌"} ${c.name}`)));
}

function renderMetrics(m) {
  const tile = (v, label) => h("div", { class: "metric" }, h("b", {}, v ?? "—"), h("span", {}, label));
  $("#metrics").replaceChildren(
    tile(m.cases, "cases"),
    tile(m.median_minutes_to_confirmed_stock != null ? `${m.median_minutes_to_confirmed_stock} min` : null, "to confirmed stock"),
    tile(`${m.doses_given}/${m.doses_total}`, "doses given"),
    tile(m.courses_completed, "courses done"),
    tile(m.open_escalations, "need a human"));
}

// ---------------------------------------------------------------- left column
function renderCaseList(cases) {
  $("#caseList").replaceChildren(...(cases.length ? cases.map((c) => h("li", {
    class: `case-item ${c.id === state.selectedId ? "active" : ""}`, onclick: () => select(c.id),
  },
  h("div", { class: "row" }, h("b", {}, c.code), statusChip(c.status)),
  h("div", { class: "sub" }, `${CHANNEL_ICON[c.channel] || "🖥"} ${time(c.created_at)} · ${c.patient_age != null ? c.patient_age + " y" : "age ?"} · ${c.bite_site || "site ?"}`)))
    : [h("li", { class: "muted small", style: "padding:10px" }, "No cases yet.")]));
}

function renderEscalations(list) {
  const open = list.filter((e) => e.status === "open");
  $("#escCount").textContent = open.length ? `${open.length} open` : "all clear";
  $("#escList").replaceChildren(...(open.length ? open.map((e) => h("li", { class: "esc-item" },
    h("div", { class: "row" }, h("a", { href: "#", onclick: (ev) => { ev.preventDefault(); select(e.case_id); } }, h("b", {}, e.case_code)),
      h("span", { class: "small" }, pretty(e.reason_code)),
      h("button", { class: "small", onclick: () => act(() => api.resolve(e.id), "Resolved") }, "Resolve")),
    h("div", {}, e.suggested_action)))
    : [h("li", { class: "muted small", style: "padding:10px" }, "Nothing needs a human right now.")]));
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
      $("#trace").replaceChildren(h("li", { class: "muted small", style: "padding:10px" }, "The agent's plan, every tool call and every safety decision will stream here live."));
      $("#brainCase").textContent = "live plan, tool calls & guards";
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
  if (events) { renderTrace(events); $("#brainCase").textContent = `case ${detail.code}`; }
}

async function select(id) {
  state.selectedId = id;
  await loadCase({ withTrace: true });
  await loadOverview();
}

async function act(fn, okMsg) {
  try {
    await fn();
    if (okMsg) toast(okMsg);
  } catch (e) {
    toast(`⚠ ${e.message}`);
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
    toast(`⚠ ${e.message}`);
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
    }, "⏩ Time Machine moved the clock"));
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
