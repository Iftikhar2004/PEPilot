// Clinician approval on a phone: case summary + decision form, from a signed per-case link.
import { h, icon, pretty, toast } from "./ui.js";

const [, , caseId, token] = location.pathname.split("/");
const api = `/api/approve/${caseId}/${token}`;
const root = document.getElementById("root");

const fact = (label, value) => h("div", { class: "fact" }, h("small", {}, label), h("b", {}, value ?? "Not known"));

function summary(c) {
  const yesNo = c.bleeding === true ? "Yes" : c.bleeding === false ? "No" : null;
  return h("div", { class: "card" },
    h("h1", {}, c.code),
    h("p", { class: "sub" }, c.facility ? `Booked at ${c.facility.replace(" (synthetic)", "")}` : "Awaiting booking"),
    h("div", { class: "facts" },
      fact("Age", c.patient_age != null ? `${c.patient_age} years` : null), fact("Bite site", c.bite_site),
      fact("Bleeding", yesNo), fact("Animal", c.animal_status ? pretty(c.animal_status) : null)));
}

function decided(d, fresh) {
  const today = new Date().toLocaleDateString("en-GB", { day: "2-digit", month: "short" });
  return h("div", { class: "card done" },
    h("div", { class: `stamp ${fresh ? "fresh" : ""}`, style: "--tilt:-8deg;margin:4px auto 16px;width:96px;height:96px;font-size:13px" },
      h("div", {}, "Approved", fresh ? h("small", {}, today) : null)),
    h("h1", {}, fresh ? "Decision saved" : "Already decided"),
    h("p", { class: "sub" }, `Category ${d.category} · RIG ${d.rig_given ? "given" : "not given"}`),
    h("p", { class: "sub" }, d.regimen),
    h("p", { class: "sub" }, "PEPilot is scheduling the remaining doses and will remind the family."));
}

function form(c) {
  const seg = (name, opts) => h("div", { class: "seg" }, ...opts.flatMap(([v, label]) => {
    const id = `${name}-${v}`;
    return [h("input", { type: "radio", name, value: v, id, required: true }), h("label", { for: id }, label)];
  }));
  const f = h("form", { class: "card" },
    h("div", { class: "q" }, h("span", { class: "q-label" }, "WHO exposure category"), seg("category", [["I", "I"], ["II", "II"], ["III", "III"]])),
    h("div", { class: "q" }, h("span", { class: "q-label" }, "Rabies immunoglobulin"), seg("rig", [["yes", "Given"], ["no", "Not given"]])),
    h("div", { class: "q" }, h("span", { class: "q-label" }, "Vaccine regimen"),
      h("select", { class: "field", name: "regimen", required: true }, h("option", { value: "" }, "Choose a regimen"),
        ...c.regimens.map((r) => h("option", { value: r.id }, r.name)))),
    h("label", { class: "check q" }, h("input", { type: "checkbox", name: "dose1", required: true }), "Dose 1 was given today"),
    h("button", { class: "btn primary", type: "submit" }, icon("clipboard-check", { size: 18 }), "Approve and schedule"),
    h("div", { class: "foot" }, icon("lock", { size: 14 }), "This link only works for this case. The AI never makes medical decisions."));
  f.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(f);
    const body = { category: fd.get("category"), rig_given: fd.get("rig") === "yes", regimen_id: fd.get("regimen"), dose1_given: !!fd.get("dose1") };
    const btn = f.querySelector("button[type=submit]");
    btn.disabled = true;
    try {
      const r = await fetch(api, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (!r.ok) throw new Error((await r.json()).detail || r.statusText);
      const reg = c.regimens.find((x) => x.id === body.regimen_id);
      root.replaceChildren(summary(c), decided({ category: body.category, rig_given: body.rig_given, regimen: reg?.name }, true));
    } catch (err) {
      toast(err.message, "warn");
      btn.disabled = false;
    }
  });
  return f;
}

(async function boot() {
  try {
    const r = await fetch(api);
    if (!r.ok) throw new Error((await r.json()).detail || "This link is not valid");
    const c = await r.json();
    root.replaceChildren(summary(c), c.decision ? decided(c.decision, false) : form(c));
  } catch (e) {
    root.replaceChildren(h("div", { class: "card err" }, e.message));
  }
})();
