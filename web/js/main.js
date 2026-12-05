// PEPilot dashboard: routing between views, live updates, drawers.
import { api } from "./api.js";
import { appendEvent, emptyTrace, renderTrace } from "./brain.js";
import { renderCase, tickCountdowns } from "./casepanel.js";
import { hydrateIcons } from "./icons.js";
import { makeMap } from "./map.js";
import { renderChat, renderQuick } from "./phone.js";
import { $, avatar, CHANNEL, clean, dayTime, h, icon, pretty, statusTag, time, toast } from "./ui.js";
import qrcode from "../vendor/qrcode.mjs";

const state = { view: "overview", caseId: null, status: null, facilities: [], cases: [], escs: [], detail: null, offsetMs: 0, maps: {} };
const serverNow = () => new Date(Date.now() + state.offsetMs);
const shortName = (n) => clean(n || "").replace(" (synthetic)", "").replace("Demo ", "");

// ---------------------------------------------------------------- routing
function route() {
  const [view, id] = (location.hash.replace("#", "") || "overview").split("/");
  state.view = ["overview", "inbox", "hospitals", "case", "eval", "surveillance"].includes(view) ? view : "overview";
  state.caseId = state.view === "case" ? Number(id) : null;
  for (const sec of document.querySelectorAll(".view")) sec.classList.toggle("hidden", sec.id !== `view-${state.view}`);
  for (const a of document.querySelectorAll(".nav a[data-view]")) {
    a.classList.toggle("active", a.dataset.view === (state.view === "case" ? "overview" : state.view));
  }
  document.querySelector(".main").scrollTop = 0;
  ensureMaps();
  if (state.view === "case") loadCase(true);
  else renderAll();
}

function ensureMaps() {
  const center = state.status?.pakistan_center || [30.0, 69.3];
  const want = { overview: "overviewMap", case: "caseMap", hospitals: "hospitalsMap", surveillance: "survMap" }[state.view];
  if (!want) return;
  if (!state.maps[want]) state.maps[want] = makeMap(want, center, want === "overviewMap" ? 4 : 5);
  else setTimeout(() => state.maps[want].invalidate(), 50);
}

// ---------------------------------------------------------------- sidebar
function renderSidebar() {
  const st = state.status;
  $("#aiDot").classList.toggle("on", st.llm.enabled);
  $("#aiLabel").textContent = st.llm.enabled ? "AI agent online" : "AI agent offline";
  $("#aiSub").textContent = st.llm.enabled ? (st.llm.last_model_used || st.llm.chain[0] || "").split("/").pop() : "Add an AI key in .env";
  $("#waLabel").textContent = st.whatsapp.enabled ? "WhatsApp connected" : "WhatsApp not set up";
  const open = state.escs.filter((e) => e.status === "open").length;
  $("#navInbox").textContent = open;
  $("#navInbox").classList.toggle("hidden", !open);
}

// ---------------------------------------------------------------- overview
function kpi(label, value, foot, footCls, visual) {
  return h("div", { class: "card kpi" },
    h("div", {}, h("div", { class: "k-label" }, label), h("div", { class: "k-value" }, value ?? "—"),
      h("div", { class: `k-foot ${footCls || ""}` }, foot)),
    visual);
}

function ring(pct, color) {
  const el = h("div", { class: "ring" }, h("span", {}, `${Math.round(pct)}%`));
  el.style.setProperty("--p", pct);
  if (color) el.style.setProperty("--c", color);
  return el;
}

function renderOverview(m) {
  const active = state.cases.filter((c) => c.status !== "COMPLETED");
  $("#overviewSub").textContent = `${active.length} active ${active.length === 1 ? "case" : "cases"} · updated live`;

  const mins = m.median_minutes_to_confirmed_stock;
  const speed = mins == null ? null : mins < 1 ? `${Math.round(mins * 60)}s` : `${mins} min`;
  const bars = h("div", { class: "bars" }, ...state.cases.slice(0, 8).reverse().map((c) => {
    const b = h("i"); b.style.height = `${Math.max(12, c.progress)}%`; return b;
  }));
  const dosePct = m.doses_total ? (m.doses_given / m.doses_total) * 100 : 0;
  const waitingClinician = state.cases.filter((c) => c.status === "AWAITING_CLINICIAN").length;
  $("#kpis").replaceChildren(
    kpi("Active cases", active.length, waitingClinician ? `${waitingClinician} waiting for clinician` : "All moving", waitingClinician ? "bad" : "good", bars),
    kpi("Time to confirmed vaccine", speed, "Median, first YES wins", "", avatar("brand", "timer", { size: "lg" })),
    kpi("Doses given", `${m.doses_given}/${m.doses_total}`, m.doses_missed ? `${m.doses_missed} missed` : "None missed", m.doses_missed ? "bad" : "good", ring(dosePct)),
    kpi("Need a person", m.open_escalations, m.open_escalations ? "Review in Human inbox" : "All clear", m.open_escalations ? "bad" : "good",
      avatar(m.open_escalations ? "clinician" : "hospital", m.open_escalations ? "hand-helping" : "circle-check", { size: "lg" })));

  renderBanner();

  const tbody = $("#casesTable tbody");
  tbody.replaceChildren(...state.cases.map((c) => h("tr", { class: "clickable", onclick: () => { location.hash = `#case/${c.id}`; } },
    h("td", {}, h("div", { class: "cell-case" }, avatar("family", "user-round", { badge: (CHANNEL[c.channel] || CHANNEL.sim).icon }),
      h("div", {}, h("div", { class: "code" }, c.code, c.sample ? h("span", { class: "sample-chip", title: "Pre-loaded sample case (synthetic)" }, "Sample") : null),
        h("div", { class: "meta" }, [c.patient_age != null ? `${c.patient_age} years` : "Age unknown", c.bite_site].filter(Boolean).join(" · "))))),
    h("td", {}, statusTag(c.status)),
    h("td", {}, h("div", { class: "progress" }, h("div", { class: "track" }, (() => { const f = h("div", { class: "fill" }); f.style.width = `${c.progress}%`; return f; })()),
      h("span", { class: "pct" }, `${c.progress}%`))),
    h("td", {}, c.facility ? shortName(c.facility) : h("span", { class: "muted" }, "Searching")),
    h("td", {}, c.next_dose ? [h("span", {}, `Day ${c.next_dose.day}`), h("span", { class: "cell-sub" }, dayTime(c.next_dose.due_at))]
      : h("span", { class: "muted" }, c.status === "COMPLETED" ? "Course complete" : "—")))));
  $("#casesTable").classList.toggle("hidden", !state.cases.length);
  $("#casesEmpty").classList.toggle("hidden", !!state.cases.length);

  const missed = m.doses_missed || 0;
  const remaining = Math.max(0, m.doses_total - m.doses_given - missed);
  const donut = h("div", { class: "donut" }, h("div", { class: "hole" }, h("div", {}, h("b", {}, `${Math.round(dosePct)}%`), h("span", {}, "given"))));
  donut.style.setProperty("--g", m.doses_total ? (m.doses_given / m.doses_total) * 100 : 0);
  donut.style.setProperty("--m", m.doses_total ? (missed / m.doses_total) * 100 : 0);
  const item = (color, label, n) => h("li", {}, h("span", { class: "sw", style: `background:${color}` }), label, h("b", {}, n));
  $("#dosesDonut").replaceChildren(donut, h("ul", { class: "legend" },
    item("var(--green)", "Given", m.doses_given), item("var(--red)", "Missed", missed), item("#cfdad6", "Upcoming", remaining)));

  state.maps.overviewMap?.render(state.facilities);
}

function renderBanner() {
  const banner = $("#banner");
  const needsDoc = state.cases.find((c) => c.status === "AWAITING_CLINICIAN");
  const esc = state.escs.find((e) => e.status === "open");
  const searching = state.cases.find((c) => c.status === "SEARCHING");
  let msg = null;
  if (needsDoc) msg = ["stethoscope", "Clinician decision needed", `${needsDoc.code} has a confirmed vaccine and is waiting for your approval`, needsDoc.id, "Review"];
  else if (esc) msg = ["hand-helping", "A person is needed", `${esc.case_code}: ${esc.suggested_action}`, esc.case_id, "Open case"];
  else if (searching) msg = ["radar", "Agent at work", `Asking hospitals for vaccine stock for ${searching.code}`, searching.id, "Watch"];
  if (!msg) { banner.classList.add("hidden"); return; }
  const [ic, eyebrow, title, caseId, cta] = msg;
  banner.replaceChildren(h("div", { class: "b-icon" }, icon(ic, { size: 20 })),
    h("div", { class: "b-text" }, h("div", { class: "b-eyebrow" }, eyebrow), h("div", { class: "b-title" }, title)),
    h("a", { class: "btn sm", href: `#case/${caseId}` }, cta, icon("chevron-right", { size: 14 })));
  banner.classList.remove("hidden");
}

// ---------------------------------------------------------------- inbox & hospitals
function renderInbox() {
  const open = state.escs.filter((e) => e.status === "open");
  $("#inboxTable tbody").replaceChildren(...open.map((e) => h("tr", {},
    h("td", {}, h("a", { href: `#case/${e.case_id}`, class: "mono" }, e.case_code)),
    h("td", {}, h("span", { class: "chip red" }, pretty(e.reason_code))),
    h("td", {}, e.suggested_action),
    h("td", { class: "muted" }, time(e.created_at)),
    h("td", {}, h("button", { class: "btn sm", onclick: () => act(() => api.resolve(e.id), "Marked as resolved") }, icon("check", { size: 13 }), "Resolve")))));
  $("#inboxTable").classList.toggle("hidden", !open.length);
  $("#inboxEmpty").classList.toggle("hidden", !!open.length);
}

function stockCell(f) {
  const total = f.yes_7d + f.no_7d;
  if (!total) return h("span", { class: "muted" }, "Not asked yet");
  const out = Math.round((f.no_7d / total) * 100);
  const bar = h("div", { class: "track" }, (() => { const x = h("div", { class: "fill stockout" }); x.style.width = `${out}%`; return x; })());
  return h("div", {}, h("div", { class: "progress" }, bar, h("span", { class: "pct" }, `${out}%`)),
    h("span", { class: "cell-sub" }, `${f.yes_7d} yes · ${f.no_7d} no · stock-out rate`));
}

function renderHospitals() {
  const list = state.facilities.filter((f) => !f.is_referral);
  $("#hospitalsSub").textContent = `${list.length} synthetic demo hospitals · ${list.filter((f) => f.open_now).length} open now`;
  const q = ($("#hospitalSearch").value || "").toLowerCase();
  const shown = state.facilities.filter((f) => !q || f.name.toLowerCase().includes(q) || f.type.toLowerCase().includes(q));
  $("#hospitalsTable tbody").replaceChildren(...shown.map((f) => h("tr", {},
    h("td", {}, h("div", { class: "cell-case" }, avatar(f.is_referral ? "clinician" : "hospital", f.is_referral ? "ambulance" : "hospital", { size: "sm" }),
      h("div", {}, h("div", { style: "font-weight:600" }, shortName(f.name)), h("div", { class: "meta" }, f.type)))),
    h("td", {}, h("span", { class: `chip ${f.open_now ? "green" : ""}` }, f.open_now ? "Open" : "Closed"), h("span", { class: "cell-sub" }, f.hours)),
    h("td", {}, stockCell(f)))));
  state.maps.hospitalsMap?.render(state.facilities);
}

// ---------------------------------------------------------------- data
async function renderAll() {
  const [st, facilities, cases, escs, metrics] = await Promise.all([api.status(), api.facilities(), api.cases(), api.escalations(), api.metrics()]);
  Object.assign(state, { status: st, facilities, cases, escs });
  state.offsetMs = new Date(st.now) - Date.now();
  renderSidebar();
  if (state.view === "overview") renderOverview(metrics);
  if (state.view === "inbox") renderInbox();
  if (state.view === "hospitals") renderHospitals();
  if (state.view === "eval") renderEval();
  if (state.view === "surveillance") renderSurveillance();
}

async function renderSurveillance() {
  const sv = await api.surveillance();
  const spots = sv.hotspots;
  $("#survKpis").replaceChildren(
    kpi("Bites reported", sv.bites_30d, "Last 30 days", "", avatar("family", "users", { size: "lg" })),
    kpi("Districts affected", sv.districts, "Across Pakistan", "", avatar("brand", "map", { size: "lg" })),
    kpi("Bite hotspots", spots.length, spots.length ? "Dog vaccination needed" : "None detected", spots.length ? "bad" : "good", avatar(spots.length ? "clinician" : "hospital", "radar", { size: "lg" })),
    kpi("Vaccine stock-out rate", sv.stockout_rate != null ? `${sv.stockout_rate}%` : "—", "Hospitals answering NO, 7 days", sv.stockout_rate > 30 ? "bad" : "", ring(sv.stockout_rate || 0, "var(--red)")));
  $("#hotspots").replaceChildren(...(spots.length ? spots.map((sp) => h("div", { class: "spot" },
    avatar("clinician", "radar", { size: "sm" }),
    h("div", { class: "grow" },
      h("div", { class: "r-title" }, `${sp.district}, ${sp.province}`),
      h("div", { class: "r-sub" }, `${sp.count} bites within 3 km · ${sp.cases.join(", ")}`),
      sp.alerted_at ? h("span", { class: "chip green" }, `Animal-control team alerted ${time(sp.alerted_at)}`)
        : h("button", { class: "btn sm primary", onclick: () => act(() => api.alertHotspot({ lat: sp.lat, lng: sp.lng }), "Animal-control team alerted") },
          icon("megaphone", { size: 14 }), "Alert animal-control team")))) : [h("div", { class: "empty" }, icon("circle-check", { size: 24 }), h("p", {}, "No hotspots right now."))]));
  $("#districtTable tbody").replaceChildren(...sv.districts_table.map((d) => {
    const total = d.yes + d.no;
    return h("tr", {}, h("td", {}, h("div", { style: "font-weight:600" }, d.district), h("span", { class: "cell-sub" }, d.province)),
      h("td", {}, d.bites), h("td", {}, total ? `${Math.round((d.no / total) * 100)}%` : h("span", { class: "muted" }, "—")));
  }));
  state.maps.survMap?.renderSurveillance(sv.points, spots);
}

async function renderEval() {
  const ev = await api.evaluation();
  const s = ev.summary;
  const running = ev.status === "running";
  const btn = $("#runEval");
  btn.disabled = running || !ev.ai_enabled;
  btn.replaceChildren(icon(running ? "loader-circle" : "play-circle", { size: 16, cls: running ? "spin" : "" }),
    running ? "Running…" : ev.status === "done" ? "Run again" : "Run evaluation");
  $("#evalKpis").replaceChildren(
    kpi("Scenarios passed", s ? `${s.passed}/${s.total}` : "—", s ? (s.passed === s.total ? "All scenarios passed" : "Some checks failed") : "Not run yet",
      s ? (s.passed === s.total ? "good" : "bad") : "", s ? ring((s.passed / s.total) * 100, s.passed === s.total ? "var(--green)" : "var(--amber)") : avatar("brand", "list-checks", { size: "lg" })),
    kpi("Checks passed", s ? `${s.checks_passed}/${s.checks_total}` : "—", "Individual expectations", "", avatar("hospital", "circle-check", { size: "lg" })),
    kpi("Time to start search", s?.seconds_to_search != null ? `${s.seconds_to_search}s` : "—", "Report to hospitals asked", "", avatar("brand", "timer", { size: "lg" })),
    kpi("AI tool calls", s ? s.tool_calls : "—", "Real actions taken by the agent", "", avatar("ai", "bot", { size: "lg" })));
  const rows = ev.results.length ? ev.results : ev.scenarios.map((x) => ({ ...x, status: "idle" }));
  $("#evalTable tbody").replaceChildren(...rows.map((r) => {
    let result;
    if (r.status === "done") result = h("span", { class: `chip ${r.passed ? "green" : "red"}` }, r.passed ? "Passed" : "Failed");
    else if (r.status === "running") result = h("span", { class: "chip blue" }, "Running");
    else if (r.status === "pending") result = h("span", { class: "chip" }, "Queued");
    else result = h("span", { class: "muted" }, "—");
    const checks = (r.checks || []).map((c) => h("li", {}, icon(c.ok ? "circle-check" : "circle-x", { size: 14, cls: c.ok ? "pass" : "fail" }), c.name));
    return h("tr", {},
      h("td", {}, h("div", { style: "font-weight:600" }, r.name), r.case ? h("span", { class: "cell-sub mono" }, r.case) : null),
      h("td", {}, h("div", {}, r.expect), checks.length ? h("ul", { class: "checks" }, checks) : null),
      h("td", {}, result),
      h("td", { class: "muted" }, r.seconds != null ? `${r.seconds}s` : ""));
  }));
}

const ctx = {
  get facilities() { return state.facilities; },
  get regimens() { return state.status?.regimens || []; },
  serverNow,
  onReply: (raceId, facilityId, answer) => act(() => api.facilityReply({ race_id: raceId, facility_id: facilityId, answer }), answer === "no" ? "Hospital answered no" : "Hospital answered yes"),
  onDecide: (body) => act(() => api.decide(state.caseId, body), "Decision saved. The agent is scheduling the course."),
  onDoseGiven: (doseId) => act(() => api.doseGiven(doseId), "Dose recorded"),
  onPhoneApprove: async () => {
    try {
      const { url } = await api.approvalLink(state.caseId);
      showQR("Approve on your phone", "The clinician scans this to review the case and decide. The link works only for this case.", url);
    } catch (e) { toast(e.message, "warn"); }
  },
  onResolve: (escId) => act(() => api.resolve(escId), "Marked as resolved"),
};

async function loadCase(withTrace = false) {
  if (!state.caseId) return;
  if (!state.status || !state.facilities.length) await renderAll();
  const [detail, events] = await Promise.all([api.caseDetail(state.caseId), withTrace ? api.events(state.caseId) : null]);
  state.detail = detail;
  renderCase(detail, ctx);
  renderChat(detail);
  state.maps.caseMap?.render(state.facilities, detail);
  if (events) events.length ? renderTrace(events) : emptyTrace();
  renderSidebar();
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
  timer = setTimeout(async () => {
    if (state.view === "case") { await renderAll(); await loadCase(false); } else await renderAll();
  }, 250);
}

function connectStream() {
  const es = new EventSource("/api/stream");
  es.onmessage = (msg) => {
    const ev = JSON.parse(msg.data);
    if (ev.type === "agent_event" && state.view === "case" && ev.event.case_id === state.caseId) appendEvent(ev.event);
    if (ev.type === "clock") state.offsetMs = new Date(ev.now) - Date.now();
    if (ev.type === "reset") location.hash = "#overview";
    if (ev.type === "eval" && state.view === "eval") { renderEval(); return; }
    refreshSoon();
  };
}

// ---------------------------------------------------------------- drawers & dialogs
function openDrawer(id) {
  for (const d of document.querySelectorAll(".drawer")) d.classList.toggle("hidden", d.id !== id);
  $("#scrim").classList.remove("hidden");
}
function closeDrawers() {
  for (const d of document.querySelectorAll(".drawer")) d.classList.add("hidden");
  $("#scrim").classList.add("hidden");
}

async function sendNewReport(payload) {
  try {
    const res = await api.familySay({ case_id: null, ...payload });
    closeDrawers();
    $("#simText").value = "";
    location.hash = `#case/${res.case_id}`;
    toast("Report sent. Watch the agent work.", "ok");
    return res.case_id;
  } catch (e) {
    toast(e.message, "warn");
    return null;
  }
}

function wire() {
  window.addEventListener("hashchange", route);
  $("#hospitalSearch").addEventListener("input", renderHospitals);
  $("#backBtn").addEventListener("click", () => { location.hash = "#overview"; });
  $("#newReport").addEventListener("click", () => { openDrawer("simDrawer"); $("#simText").focus(); });
  $("#navDemo").addEventListener("click", () => openDrawer("demoDrawer"));
  $("#simClose").addEventListener("click", closeDrawers);
  $("#demoClose").addEventListener("click", closeDrawers);
  $("#scrim").addEventListener("click", closeDrawers);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawers(); });

  renderQuick((text) => { $("#simText").value = text; $("#simText").focus(); });
  $("#simForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const text = $("#simText").value.trim();
    if (text) sendNewReport({ text });
  });
  $("#simLoc").addEventListener("click", async () => {
    const [lat, lng] = state.status.demo_bite_location;
    const text = $("#simText").value.trim();
    const id = await sendNewReport(text ? { text } : { lat, lng });
    if (id && text) await api.familySay({ case_id: id, lat, lng });
  });

  $("#composer").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = $("#msgInput").value.trim();
    if (!text || !state.caseId) return;
    $("#msgInput").value = "";
    try { await api.familySay({ case_id: state.caseId, text }); } catch (err) { toast(err.message, "warn"); }
  });

  for (const tab of document.querySelectorAll(".tab")) {
    tab.addEventListener("click", () => {
      for (const t of document.querySelectorAll(".tab")) t.classList.toggle("active", t === tab);
      $("#trace").classList.toggle("hidden", tab.dataset.tab !== "activity");
      $("#conversation").classList.toggle("hidden", tab.dataset.tab !== "conversation");
    });
  }

  for (const b of document.querySelectorAll("#demoDrawer [data-hours], #demoDrawer [data-preset]")) {
    b.addEventListener("click", () => act(async () => {
      const res = await api.time(b.dataset.preset ? { preset: b.dataset.preset } : { hours: Number(b.dataset.hours) });
      state.offsetMs = new Date(res.now) - Date.now();
    }, "Clock moved"));
  }
  $("#resetDemo").addEventListener("click", () => {
    if (confirm("Delete all demo cases and start fresh?")) act(api.reset, "Demo reset");
  });

  $("#navSafety").addEventListener("click", () => $("#safetyDialog").showModal());
  $("#runEval").addEventListener("click", () => act(api.runEvaluation, "Evaluation started. This takes a few minutes."));
  $("#navTry").addEventListener("click", () => showQR("Try PEPilot on your phone",
    "Scan to open the web chat. No app or sign-up needed.", `${location.origin}/chat`));
}

function showQR(title, text, url) {
  const qr = qrcode(0, "M");
  qr.addData(url);
  qr.make();
  $("#qrTitle").textContent = title;
  $("#qrText").textContent = text;
  $("#qr").innerHTML = qr.createSvgTag({ cellSize: 6, margin: 2, scalable: true });
  $("#tryLink").href = url;
  $("#tryLink").textContent = url.length > 60 ? url.slice(0, 57) + "…" : url;
  $("#tryDialog").showModal();
}

async function renderSafety() {
  const s = await api.safety();
  $("#navSafetyCount").textContent = `${s.passed}/${s.total}`;
  $("#safetyList").replaceChildren(...s.checks.map((c) => h("li", {},
    icon(c.passed ? "circle-check" : "circle-x", { size: 17, cls: c.passed ? "pass" : "fail" }), c.name)));
}

// ---------------------------------------------------------------- boot
(async function boot() {
  hydrateIcons();
  wire();
  state.status = await api.status();
  const legacy = Number(new URLSearchParams(location.search).get("case"));
  if (legacy) location.hash = `#case/${legacy}`;
  route();
  renderSafety();
  connectStream();
  setInterval(() => {
    tickCountdowns(serverNow);
    const c = $("#clock");
    if (c) c.textContent = `Simulated clock: ${serverNow().toLocaleString("en-GB", { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}`;
  }, 1000);
  setInterval(refreshSoon, 15000);
})();
