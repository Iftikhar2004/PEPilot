// Case detail: journey, facts, stock race (with simulated facility phones), clinician approval, dose tracker.
import { h, dayTime, pretty, statusChip, time } from "./ui.js";

const STEPS = ["Report", "First aid", "Stock race", "Booked", "Clinician", "Course", "Done"];

function journey(d) {
  const done = [
    true,
    d.first_aid_sent,
    !!d.stock_confirmed_at,
    !!d.booked_at,
    !!d.decision,
    d.doses.length > 0 && d.status !== "AWAITING_CLINICIAN",
    d.status === "COMPLETED",
  ];
  const nowIdx = done.findIndex((x) => !x);
  const bad = ["ESCALATED", "REFERRED"].includes(d.status);
  return h("div", { class: "journey" }, STEPS.map((s, i) =>
    h("div", { class: `step ${done[i] ? "done" : ""} ${i === nowIdx ? (bad ? "bad now" : "now") : ""}` }, s)));
}

function facts(d) {
  const yesNo = (v) => (v === true ? "yes" : v === false ? "no" : null);
  const row = (k, v, field) => [h("dt", {}, k), h("dd", { class: v == null ? "missing" : "" }, v ?? (d.missing.includes(field) ? "asking…" : "—"))];
  return h("div", { class: "card" },
    h("h4", {}, "Bite report", h("span", { class: "muted small" }, `${d.channel === "telegram" ? "📱 Telegram" : "🖥 simulator"} · opened ${time(d.created_at)}`)),
    h("dl", { class: "facts" },
      row("Patient age", d.patient_age, "patient_age"), row("Bite site", d.bite_site, "bite_site"),
      row("Bleeding", yesNo(d.bleeding), "bleeding"), row("When", d.bite_time, "bite_time"),
      row("Animal", d.animal_status ? pretty(d.animal_status) : null, "animal_status"),
      row("Location", d.location_text || (d.lat != null ? `${d.lat.toFixed(3)}, ${d.lng.toFixed(3)}` : null), "location")));
}

function raceCard(d, race, facilitiesById, ctx) {
  const open = race.status === "open";
  const remaining = open ? Math.max(0, Math.round((new Date(race.deadline) - ctx.serverNow()) / 1000)) : 0;
  const rows = race.facility_ids.map((fid) => {
    const f = facilitiesById[fid] || { code: "?", name: "?" };
    const ans = race.replies[String(fid)];
    let right;
    if (ans) right = h("span", { class: `ans ${ans}` }, ans === "yes" ? "✅ has vaccine" : "❌ no stock");
    else if (open && !f.telegram_linked) {
      right = h("span", {},
        h("button", { class: "small ok", title: "Simulate the facility tapping YES", onclick: () => ctx.onReply(race.id, fid, "yes") }, "YES"), " ",
        h("button", { class: "small no", title: "Simulate the facility tapping NO", onclick: () => ctx.onReply(race.id, fid, "no") }, "NO"));
    } else right = h("span", { class: "ans wait" }, open ? (f.telegram_linked ? "📱 waiting on phone" : "waiting") : "no reply");
    return h("div", { class: "race-row" }, h("b", {}, f.code), h("span", { class: "fname" }, f.name), right);
  });
  return h("div", { class: `card ${open ? "highlight" : ""}` },
    h("h4", {}, `Stock race · round ${race.round}`,
      open ? h("span", { class: "countdown", "data-deadline": race.deadline }, `⏱ ${remaining}s`)
        : h("span", { class: `ans ${race.status === "won" ? "yes" : "no"}` }, race.status === "won" ? "won" : pretty(race.fail_reason || race.status))),
    ...rows,
    open ? h("div", { class: "muted small", style: "margin-top:6px" }, "Asked in parallel · first YES wins · silence = timeout → wider radius") : null);
}

function bookingCard(d) {
  if (!d.facility) return null;
  const referral = d.status === "REFERRED";
  return h("div", { class: `card ${referral ? "alert" : ""}` },
    h("h4", {}, referral ? "Referred (no stock nearby)" : "Booked visit"),
    h("div", {}, h("b", {}, d.facility.name)),
    d.eta_min ? h("div", { class: "muted small" }, `ETA ~${d.eta_min} min · family got directions · facility got a heads-up`) : null);
}

function decisionCard(d, ctx) {
  if (!["AWAITING_CLINICIAN", "BOOKED"].includes(d.status) || d.decision) return null;
  const form = h("form", { class: "decision" });
  const radios = (name, opts) => h("div", { class: "field" }, ...opts.map(([v, label]) =>
    h("label", {}, h("input", { type: "radio", name, value: v, required: true }), label)));
  form.append(
    h("div", { class: "small muted" }, "WHO exposure category"),
    radios("category", [["I", "I"], ["II", "II"], ["III", "III"]]),
    h("div", { class: "small muted" }, "Rabies immunoglobulin (RIG)"),
    radios("rig", [["yes", "given"], ["no", "not given"]]),
    h("div", { class: "field" }, h("select", { name: "regimen", required: true },
      h("option", { value: "" }, "Choose regimen…"),
      ...ctx.regimens.map((r) => h("option", { value: r.id }, r.name)))),
    h("div", { class: "field" }, h("label", {}, h("input", { type: "checkbox", name: "dose1", required: true }), "Dose 1 given today")),
    h("button", { class: "primary", type: "submit" }, "Approve & let PEPilot schedule"),
    h("div", { class: "foot" }, "Category, RIG and regimen are chosen by the clinician. PEPilot does not give medical advice."));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    ctx.onDecide({ category: fd.get("category"), rig_given: fd.get("rig") === "yes", regimen_id: fd.get("regimen"),
      dose1_given: !!fd.get("dose1"), decided_by: "clinician (dashboard)" });
  });
  return h("div", { class: "card highlight" }, h("h4", {}, "👩‍⚕️ Clinician decision needed", h("span", { class: "status AWAITING_CLINICIAN" }, "human approval")), form);
}

function dosesCard(d, ctx) {
  if (!d.doses.length && !d.decision) return null;
  return h("div", { class: "card" },
    h("h4", {}, "Vaccine course", d.decision ? h("span", { class: "muted small" }, `Cat ${d.decision.category} · RIG ${d.decision.rig_given ? "given" : "no"}`) : null),
    d.decision ? h("div", { class: "muted small", style: "margin-bottom:6px" }, d.decision.regimen) : null,
    h("div", { class: "doses" }, d.doses.map((x) => h("div", { class: `dose ${x.status}` },
      h("div", { class: "d" }, `Day ${x.day} ${x.status === "given" ? "✔" : x.status === "missed" ? "✖" : "⏳"}`),
      h("div", { class: "muted" }, dayTime(x.due_at)),
      x.missed_reason ? h("div", { class: "small" }, `reason: ${pretty(x.missed_reason)}`) : null,
      x.reschedules ? h("div", { class: "small muted" }, `rebooked ×${x.reschedules}`) : null,
      x.status !== "given" ? h("button", { class: "small", style: "margin-top:4px", onclick: () => ctx.onDoseGiven(x.id) }, "Mark given") : null))));
}

function escalationsCard(d, ctx) {
  if (!d.escalations.length) return null;
  return h("div", { class: "card alert" }, h("h4", {}, "Handed to a human"),
    ...d.escalations.map((e) => h("div", { class: `esc-item ${e.status}` },
      h("div", { class: "row" }, h("b", {}, pretty(e.reason_code)),
        e.status === "open" ? h("button", { class: "small", onclick: () => ctx.onResolve(e.id) }, "Resolve") : h("span", { class: "muted small" }, "resolved")),
      h("div", {}, e.suggested_action))));
}

export function renderCase(d, ctx) {
  const panel = document.getElementById("casePanel");
  if (!d) {
    panel.replaceChildren(h("div", { class: "empty" }, h("h3", {}, "Select a case, or start one"),
      h("p", {}, "Send a bite report from a Telegram phone, or press + New report and type as the family in the phone simulator →")));
    return;
  }
  const facilitiesById = Object.fromEntries(ctx.facilities.map((f) => [f.id, f]));
  panel.replaceChildren(
    h("div", { class: "case-head" }, h("span", { class: "code" }, d.code), statusChip(d.status),
      h("span", { class: "muted small" }, d.patient_age != null ? `${d.patient_age} y · ${d.bite_site || "?"}` : ""),
      h("div", { class: "actions" },
        h("a", { href: `/api/cases/${d.id}/runlog.md` }, h("button", { class: "small" }, "⬇ Run log (MD)")),
        h("a", { href: `/api/cases/${d.id}/runlog.json` }, h("button", { class: "small" }, "⬇ JSON")))),
    journey(d),
    h("div", { class: "cards" },
      decisionCard(d, ctx),
      facts(d),
      ...d.races.slice().reverse().map((r) => raceCard(d, r, facilitiesById, ctx)),
      bookingCard(d),
      dosesCard(d, ctx),
      escalationsCard(d, ctx)));
}

export function tickCountdowns(serverNow) {
  for (const el of document.querySelectorAll(".countdown[data-deadline]")) {
    const s = Math.max(0, Math.round((new Date(el.dataset.deadline) - serverNow()) / 1000));
    el.textContent = `⏱ ${s}s`;
  }
}
