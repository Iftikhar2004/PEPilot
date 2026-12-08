// Case view: progress steps, then only the cards that matter for the current state.
import { avatar, CHANNEL, clean, h, icon, pretty, statusTag, time, vaxCard } from "./ui.js";

const STEPS = [
  ["Report", "message-square-text"], ["First aid", "bandage"], ["Find vaccine", "radar"], ["Booked", "navigation"],
  ["Clinician", "stethoscope"], ["Course", "syringe"], ["Done", "badge-check"],
];

function journey(d) {
  const done = [true, d.first_aid_sent, !!d.stock_confirmed_at, !!d.booked_at, !!d.decision,
    d.status === "COMPLETED", d.status === "COMPLETED"];
  const nowIdx = done.findIndex((x) => !x);
  const bad = ["ESCALATED", "REFERRED"].includes(d.status);
  return STEPS.map(([label, ic], i) => {
    const cls = done[i] ? "done" : i === nowIdx ? (bad ? "now bad" : "now") : "";
    return h("div", { class: `step ${cls}` }, h("span", { class: "node" }, icon(done[i] ? "check" : ic, { size: 15, stroke: 2.2 })), label);
  });
}

const head = (title, sub, right) => h("div", { class: "card-head" }, h("div", {}, h("h2", {}, title), sub ? h("p", { class: "sub" }, sub) : null), right || null);
const shortName = (n) => clean(n || "").replace(" (synthetic)", "");

function reportCard(d) {
  const yesNo = (v) => (v === true ? "Yes" : v === false ? "No" : null);
  const fact = (ic, label, v) => h("div", { class: "fact" },
    h("div", { class: "f-label" }, icon(ic, { size: 13 }), label),
    h("div", { class: `f-value ${v == null ? "none" : ""}` }, v ?? "Not known yet"));
  return h("div", { class: "card" },
    head("Bite report", `Reported via ${(CHANNEL[d.channel] || CHANNEL.sim).label.toLowerCase()} at ${time(d.created_at)}`),
    h("div", { class: "facts" },
      fact("baby", "Age", d.patient_age != null ? `${d.patient_age} years` : null),
      fact("footprints", "Bite site", d.bite_site),
      fact("droplet", "Bleeding", yesNo(d.bleeding)),
      fact("clock", "When", d.bite_time),
      fact("dog", "Animal", d.animal_status ? pretty(d.animal_status) : null),
      fact("map-pin", "Location", d.location_text || (d.lat != null ? `${d.lat.toFixed(3)}, ${d.lng.toFixed(3)}` : null))));
}

function raceCard(race, byId, ctx) {
  const open = race.status === "open";
  const remaining = open ? Math.max(0, Math.round((new Date(race.deadline) - ctx.serverNow()) / 1000)) : 0;
  const right = open
    ? h("span", { class: "countdown", "data-deadline": race.deadline }, icon("timer", { size: 14 }), `${remaining}s`)
    : h("span", { class: `chip ${race.status === "won" ? "green" : "red"}` }, race.status === "won" ? "Vaccine found" : "No stock");
  const rows = race.facility_ids.map((fid) => {
    const f = byId[fid] || { name: "Unknown", type: "" };
    const ans = race.replies[String(fid)];
    let status;
    if (ans === "yes") status = h("span", { class: "chip green" }, "Has vaccine");
    else if (ans === "no") status = h("span", { class: "chip red" }, "No stock");
    else if (open && !f.phone_linked) status = h("div", { class: "acts" },
      h("button", { class: "btn sm ok", title: "Simulate the hospital answering YES", onclick: () => ctx.onReply(race.id, fid, "yes") }, icon("check", { size: 14, stroke: 2.4 }), "Yes"),
      h("button", { class: "btn sm no", title: "Simulate the hospital answering NO", onclick: () => ctx.onReply(race.id, fid, "no") }, icon("x", { size: 14, stroke: 2.4 }), "No"));
    else status = h("span", { class: "chip amber" }, open ? "Waiting" : "No reply");
    return h("div", { class: "row-item" }, avatar("hospital", "hospital", { size: "sm" }),
      h("div", { class: "grow" }, h("div", { class: "r-title" }, shortName(f.name)), h("div", { class: "r-sub" }, f.type)), status);
  });
  return h("div", { class: "card" },
    head(race.round > 1 ? `Vaccine search · round ${race.round}` : "Vaccine search", "Hospitals asked at the same time", right),
    ...rows,
    open ? h("div", { class: "hint" }, icon("info", { size: 13 }), "First hospital to say yes is booked. No answer widens the search.") : null);
}

function bookingCard(d) {
  if (!d.facility) return null;
  const referral = d.status === "REFERRED";
  return h("div", { class: `card ${referral ? "alert" : ""}` },
    head(referral ? "Referred to a major hospital" : "Visit booked", referral ? "No nearby hospital confirmed stock" : "Family has directions; hospital is expecting them"),
    h("div", { class: "row-item" }, avatar(referral ? "clinician" : "hospital", referral ? "ambulance" : "navigation", { size: "sm" }),
      h("div", { class: "grow" }, h("div", { class: "r-title" }, shortName(d.facility.name)),
        d.eta_min ? h("div", { class: "r-sub" }, `About ${d.eta_min} min away`) : null)));
}

function decisionCard(d, ctx) {
  if (!["AWAITING_CLINICIAN", "BOOKED"].includes(d.status) || d.decision) return null;
  const seg = (name, opts) => h("div", { class: "seg" }, ...opts.flatMap(([v, label]) => {
    const id = `${name}-${v}`;
    return [h("input", { type: "radio", name, value: v, id, required: true }), h("label", { for: id }, label)];
  }));
  const form = h("form", { class: "decision" },
    h("div", {}, h("span", { class: "q-label" }, "WHO exposure category"), seg("category", [["I", "I"], ["II", "II"], ["III", "III"]])),
    h("div", {}, h("span", { class: "q-label" }, "Rabies immunoglobulin"), seg("rig", [["yes", "Given"], ["no", "Not given"]])),
    h("div", {}, h("span", { class: "q-label" }, "Vaccine regimen"),
      h("select", { class: "field", name: "regimen", required: true },
        h("option", { value: "" }, "Choose a regimen"), ...ctx.regimens.map((r) => h("option", { value: r.id }, r.name)))),
    h("label", { class: "check" }, h("input", { type: "checkbox", name: "dose1", required: true }), "Dose 1 was given today"),
    h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" },
      h("button", { class: "btn primary", type: "submit" }, icon("clipboard-check", { size: 16 }), "Approve and schedule"),
      h("button", { class: "btn", type: "button", onclick: () => ctx.onPhoneApprove() }, icon("smartphone", { size: 16 }), "Approve on phone")),
    h("div", { class: "foot" }, icon("lock", { size: 13 }), "Medical decisions are made by the clinician, never by the AI."));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    ctx.onDecide({ category: fd.get("category"), rig_given: fd.get("rig") === "yes", regimen_id: fd.get("regimen"),
      dose1_given: !!fd.get("dose1"), decided_by: "clinician (dashboard)" });
  });
  return h("div", { class: "card accent" }, head("Clinician decision needed", "The course is scheduled only after your approval",
    h("span", { class: "chip violet" }, "Your action")), form);
}

// Stamps animate only when a dose turns "given" while this case is on screen, never on a plain refresh.
const seenGiven = { caseId: null, ids: new Set() };

function courseCard(d, ctx) {
  if (!d.doses.length) return null;
  const given = d.doses.filter((x) => x.status === "given").map((x) => x.id);
  const fresh = new Set();
  if (seenGiven.caseId === d.id) for (const id of given) if (!seenGiven.ids.has(id)) fresh.add(id);
  seenGiven.caseId = d.id;
  seenGiven.ids = new Set(given);
  const meta = [
    ["Patient", [d.patient_age != null ? `${d.patient_age} years` : null, d.bite_site].filter(Boolean).join(", ") || "Not known"],
    d.decision ? ["WHO category", d.decision.category] : null,
    d.decision ? ["Immunoglobulin", d.decision.rig_given ? "Given" : "Not given"] : null,
    d.facility ? ["Hospital", shortName(d.facility.name)] : null,
  ].filter(Boolean);
  return h("div", { class: "card course-card" },
    head("Vaccine course", d.decision ? d.decision.regimen : null),
    h("div", { class: "body" }, vaxCard({ code: d.code, meta, doses: d.doses, fresh, onGiven: ctx.onDoseGiven })));
}

function escalationsCard(d, ctx) {
  const open = d.escalations.filter((e) => e.status === "open");
  if (!open.length) return null;
  return h("div", { class: "card alert" }, head("Needs a person", "The agent handed these steps to a human"),
    ...open.map((e) => h("div", { class: "row-item" }, avatar("human", "hand-helping", { size: "sm" }),
      h("div", { class: "grow" }, h("div", { class: "r-title" }, e.reason_code === "llm_unavailable" ? "AI was busy" : pretty(e.reason_code)), h("div", { class: "r-sub" }, e.suggested_action)),
      h("button", { class: "btn sm", onclick: () => ctx.onResolve(e.id) }, icon("check", { size: 13 }), "Resolve"))));
}

export function renderCase(d, ctx) {
  document.getElementById("caseTitle").replaceChildren(d.code, " ", statusTag(d.status));
  document.getElementById("caseSub").textContent = [
    d.patient_age != null ? `${d.patient_age} years` : null, d.bite_site, (CHANNEL[d.channel] || CHANNEL.sim).label,
    `opened ${time(d.created_at)}`].filter(Boolean).join(" · ");
  document.getElementById("caseActions").replaceChildren(
    h("a", { href: `/api/cases/${d.id}/runlog.md`, class: "btn" }, icon("file-down", { size: 15 }), "Export run log"));
  document.getElementById("journey").replaceChildren(...journey(d));
  const byId = Object.fromEntries(ctx.facilities.map((f) => [f.id, f]));
  document.getElementById("caseMain").replaceChildren(...[
    decisionCard(d, ctx),
    escalationsCard(d, ctx),
    courseCard(d, ctx),
    bookingCard(d),
    ...d.races.slice().reverse().map((r) => raceCard(r, byId, ctx)),
    reportCard(d),
  ].filter(Boolean));
}

export function tickCountdowns(serverNow) {
  for (const el of document.querySelectorAll(".countdown[data-deadline]")) {
    const s = Math.max(0, Math.round((new Date(el.dataset.deadline) - serverNow()) / 1000));
    el.replaceChildren(icon("timer", { size: 14 }), `${s}s`);
  }
}
