// Case detail: journey, facts, stock race (with simulated hospital phones), clinician approval, dose tracker.
import { avatar, CHANNEL, clean, dayTime, h, icon, pretty, statusTag, time } from "./ui.js";

const STEPS = [
  ["Report", "message-square-text"], ["First aid", "bandage"], ["Stock race", "radar"], ["Booked", "navigation"],
  ["Clinician", "stethoscope"], ["Course", "syringe"], ["Done", "badge-check"],
];

function journey(d) {
  const done = [true, d.first_aid_sent, !!d.stock_confirmed_at, !!d.booked_at, !!d.decision,
    d.status === "COMPLETED", d.status === "COMPLETED"];
  const nowIdx = done.findIndex((x) => !x);
  const bad = ["ESCALATED", "REFERRED"].includes(d.status);
  return h("div", { class: "journey" }, STEPS.map(([label, ic], i) => {
    const cls = done[i] ? "done" : i === nowIdx ? (bad ? "now bad" : "now") : "";
    return h("div", { class: `step ${cls}` }, h("span", { class: "node" }, icon(done[i] ? "check" : ic, { size: 15, stroke: 2 })), label);
  }));
}

function cardHead(iconEl, title, right) {
  return h("div", { class: "card-head" }, h("div", { class: "t" }, iconEl, h("b", {}, title)), right || null);
}

function facts(d) {
  const yesNo = (v) => (v === true ? "Yes" : v === false ? "No" : null);
  const row = (ic, k, v) => [h("dt", {}, icon(ic, { size: 14 }), k), h("dd", { class: v == null ? "missing" : "" }, v ?? "Not yet known")];
  const ch = CHANNEL[d.channel] || CHANNEL.sim;
  return h("div", { class: "card" },
    cardHead(avatar("family", "user-round", { size: "sm", badge: ch.icon }), "Bite report",
      h("span", { class: "label" }, `${ch.label} · ${time(d.created_at)}`)),
    h("dl", { class: "facts" },
      row("baby", "Patient age", d.patient_age != null ? `${d.patient_age} years` : null),
      row("footprints", "Bite site", d.bite_site),
      row("droplet", "Bleeding", yesNo(d.bleeding)),
      row("clock", "When", d.bite_time),
      row("dog", "Animal", d.animal_status ? pretty(d.animal_status) : null),
      row("map-pin", "Location", d.location_text || (d.lat != null ? `${d.lat.toFixed(3)}, ${d.lng.toFixed(3)}` : null))));
}

function answerTag(ans) {
  if (ans === "yes") return h("span", { class: "tag mint" }, "Has vaccine");
  if (ans === "no") return h("span", { class: "tag coral" }, "No stock");
  return null;
}

function raceCard(race, facilitiesById, ctx) {
  const open = race.status === "open";
  const remaining = open ? Math.max(0, Math.round((new Date(race.deadline) - ctx.serverNow()) / 1000)) : 0;
  const rows = race.facility_ids.map((fid) => {
    const f = facilitiesById[fid] || { code: "?", name: "Unknown", type: "" };
    const ans = race.replies[String(fid)];
    let right = answerTag(ans);
    if (!right && open && !f.phone_linked) {
      right = h("div", { class: "acts" },
        h("button", { class: "btn sm ok", title: "Simulate this hospital tapping YES", onclick: () => ctx.onReply(race.id, fid, "yes") }, icon("check", { size: 14, stroke: 2.4 }), "Yes"),
        h("button", { class: "btn sm no", title: "Simulate this hospital tapping NO", onclick: () => ctx.onReply(race.id, fid, "no") }, icon("x", { size: 14, stroke: 2.4 }), "No"));
    } else if (!right) {
      right = h("span", { class: "tag amber" }, open ? (f.phone_linked ? "Waiting on phone" : "Waiting") : "No reply");
    }
    return h("div", { class: "race-row" },
      avatar("hospital", "hospital", { size: "sm" }),
      h("div", { class: "fname" }, h("small", {}, `${f.code} · ${f.type}`), clean(f.name).replace(" (synthetic)", "")),
      right);
  });
  const status = open
    ? h("span", { class: "countdown", "data-deadline": race.deadline }, icon("timer", { size: 13 }), `${remaining}s`)
    : h("span", { class: `tag ${race.status === "won" ? "mint" : "coral"}` }, race.status === "won" ? "Won" : pretty(race.fail_reason || race.status));
  return h("div", { class: `card ${open ? "live" : ""}` },
    cardHead(h("span", { class: "avatar brand sm" }, icon("radar", { size: 14 })), `Stock race · round ${race.round}`, status),
    ...rows,
    open ? h("div", { class: "note" }, icon("info", { size: 13 }), "Asked in parallel. First YES wins; silence widens the search.") : null);
}

function bookingCard(d) {
  if (!d.facility) return null;
  const referral = d.status === "REFERRED";
  return h("div", { class: `card ${referral ? "alert" : ""}` },
    cardHead(avatar(referral ? "clinician" : "hospital", referral ? "ambulance" : "navigation", { size: "sm" }),
      referral ? "Referred: no stock nearby" : "Booked visit"),
    h("div", { style: "font-weight:600;font-size:14.5px" }, clean(d.facility.name)),
    d.eta_min ? h("div", { class: "note" }, icon("route", { size: 13 }), `ETA about ${d.eta_min} min · directions sent to family · hospital notified`) : null);
}

function decisionCard(d, ctx) {
  if (!["AWAITING_CLINICIAN", "BOOKED"].includes(d.status) || d.decision) return null;
  const seg = (name, opts) => h("div", { class: "seg" }, ...opts.flatMap(([v, label]) => {
    const id = `${name}-${v}`;
    return [h("input", { type: "radio", name, value: v, id, required: true }), h("label", { for: id }, label)];
  }));
  const form = h("form", { class: "decision" },
    h("div", { class: "q" }, h("span", { class: "label" }, "WHO exposure category"), seg("category", [["I", "I"], ["II", "II"], ["III", "III"]])),
    h("div", { class: "q" }, h("span", { class: "label" }, "Rabies immunoglobulin"), seg("rig", [["yes", "Given"], ["no", "Not given"]])),
    h("div", { class: "q" }, h("span", { class: "label" }, "Vaccine regimen"),
      h("select", { class: "field", name: "regimen", required: true },
        h("option", { value: "" }, "Choose regimen"), ...ctx.regimens.map((r) => h("option", { value: r.id }, r.name)))),
    h("div", { class: "q" }, h("label", { class: "check" }, h("input", { type: "checkbox", name: "dose1", required: true }), "Dose 1 given today")),
    h("button", { class: "btn primary", type: "submit" }, icon("clipboard-check", { size: 16 }), "Approve and schedule course"),
    h("div", { class: "foot" }, icon("lock", { size: 13 }), "Category, immunoglobulin and regimen are the clinician's decision. PEPilot does not give medical advice."));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    ctx.onDecide({ category: fd.get("category"), rig_given: fd.get("rig") === "yes", regimen_id: fd.get("regimen"),
      dose1_given: !!fd.get("dose1"), decided_by: "clinician (dashboard)" });
  });
  return h("div", { class: "card highlight" },
    cardHead(avatar("clinician", "stethoscope", { size: "sm" }), "Clinician decision needed", h("span", { class: "tag lilac" }, "Human approval")),
    form);
}

function dosesCard(d, ctx) {
  if (!d.doses.length && !d.decision) return null;
  const st = { given: ["circle-check", "Given"], missed: ["circle-x", "Missed"], scheduled: ["hourglass", "Scheduled"] };
  return h("div", { class: "card" },
    cardHead(h("span", { class: "avatar brand sm" }, icon("syringe", { size: 14 })), "Vaccine course",
      d.decision ? h("span", { class: "label" }, `Cat ${d.decision.category} · RIG ${d.decision.rig_given ? "given" : "no"}`) : null),
    d.decision ? h("div", { class: "note", style: "margin:-4px 0 10px" }, icon("calendar-days", { size: 13 }), d.decision.regimen) : null,
    h("div", { class: "doses" }, d.doses.map((x) => {
      const [ic, label] = st[x.status] || st.scheduled;
      return h("div", { class: `dose ${x.status}` },
        h("div", { class: "d" }, icon(ic, { size: 15 }), `Day ${x.day}`),
        h("div", { class: "when" }, dayTime(x.due_at)),
        h("div", { class: "label", style: "margin-top:4px" }, x.missed_reason ? `${label} · ${pretty(x.missed_reason)}` : label),
        x.reschedules ? h("div", { class: "when" }, `Rebooked ×${x.reschedules}`) : null,
        x.status !== "given" ? h("button", { class: "btn sm", onclick: () => ctx.onDoseGiven(x.id) }, icon("check", { size: 13 }), "Mark given") : null);
    })));
}

function escalationsCard(d, ctx) {
  if (!d.escalations.length) return null;
  return h("div", { class: "card alert" },
    cardHead(h("span", { class: "avatar human sm" }, icon("hand-helping", { size: 14 })), "Handed to a human"),
    ...d.escalations.map((e) => h("div", { class: `esc-item ${e.status}` },
      h("div", { class: "row" }, icon("siren", { size: 15 }), h("b", { class: "grow" }, pretty(e.reason_code)),
        e.status === "open" ? h("button", { class: "btn sm", onclick: () => ctx.onResolve(e.id) }, icon("check", { size: 13 }), "Resolve") : h("span", { class: "tag mint" }, "Resolved")),
      h("p", {}, e.suggested_action))));
}

export function renderCase(d, ctx) {
  const panel = document.getElementById("casePanel");
  if (!d) {
    panel.replaceChildren(h("div", { class: "case-empty" },
      h("span", { class: "avatar brand lg" }, icon("shield-check", { size: 22 })),
      h("div", { class: "label" }, "No case selected"),
      h("h3", {}, "Waiting for a bite report"),
      h("p", {}, "A family can report on WhatsApp or the web chat (Try on your phone), or press New report and type as the family in the phone simulator.")));
    return;
  }
  const facilitiesById = Object.fromEntries(ctx.facilities.map((f) => [f.id, f]));
  panel.replaceChildren(
    h("div", { class: "case-head" },
      avatar("family", "user-round", { size: "lg", badge: (CHANNEL[d.channel] || CHANNEL.sim).icon }),
      h("div", {}, h("div", { class: "label" }, "Case"), h("div", { class: "code" }, d.code)),
      statusTag(d.status),
      h("span", { class: "meta" }, d.patient_age != null ? `${d.patient_age} years · ${d.bite_site || "site unknown"}` : ""),
      h("div", { class: "actions" },
        h("a", { href: `/api/cases/${d.id}/runlog.md`, class: "btn sm ghost" }, icon("file-down", { size: 14 }), "Run log"),
        h("a", { href: `/api/cases/${d.id}/runlog.json`, class: "btn sm ghost" }, icon("file-json", { size: 14 }), "JSON"))),
    journey(d),
    h("div", { class: "cards" },
      decisionCard(d, ctx),
      facts(d),
      ...d.races.slice().reverse().map((r) => raceCard(r, facilitiesById, ctx)),
      bookingCard(d),
      dosesCard(d, ctx),
      escalationsCard(d, ctx)));
}

export function tickCountdowns(serverNow) {
  for (const el of document.querySelectorAll(".countdown[data-deadline]")) {
    const s = Math.max(0, Math.round((new Date(el.dataset.deadline) - serverNow()) / 1000));
    el.replaceChildren(icon("timer", { size: 13 }), `${s}s`);
  }
}
