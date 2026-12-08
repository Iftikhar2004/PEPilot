// Thin wrapper over the PEPilot REST API.
// Reset, demo clock and evaluation runs can be locked with ADMIN_PASSWORD on a public deployment.
const ADMIN_KEY = "pepilot_admin_password";

async function request(method, url, body, retried = false) {
  const headers = body ? { "Content-Type": "application/json" } : {};
  const admin = sessionStorage.getItem(ADMIN_KEY);
  if (admin) headers["X-Admin-Password"] = admin;
  const res = await fetch(url, { method, headers, body: body ? JSON.stringify(body) : undefined });
  if (res.status === 403 && !retried) {
    const detail = (await res.clone().json().catch(() => ({}))).detail;
    if (detail === "admin password required") {
      if (admin) sessionStorage.removeItem(ADMIN_KEY);
      const pw = prompt(admin ? "Wrong password. Presenter password for demo controls:" : "Presenter password for demo controls:");
      if (pw) { sessionStorage.setItem(ADMIN_KEY, pw); return request(method, url, body, true); }
      throw new Error("Demo controls are locked for visitors");
    }
  }
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail || detail; } catch { /* not json */ }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  status: () => request("GET", "/api/status"),
  metrics: () => request("GET", "/api/metrics"),
  safety: () => request("GET", "/api/safety"),
  facilities: () => request("GET", "/api/facilities"),
  cases: () => request("GET", "/api/cases"),
  caseDetail: (id) => request("GET", `/api/cases/${id}`),
  events: (id) => request("GET", `/api/cases/${id}/events`),
  escalations: () => request("GET", "/api/escalations"),
  decide: (id, body) => request("POST", `/api/cases/${id}/decision`, body),
  approvalLink: (id) => request("GET", `/api/cases/${id}/approval-link`),
  doseGiven: (doseId) => request("POST", `/api/doses/${doseId}/given`),
  resolve: (escId) => request("POST", `/api/escalations/${escId}/resolve`),
  familySay: (body) => request("POST", "/api/sim/family", body),
  facilityReply: (body) => request("POST", "/api/sim/facility", body),
  time: (body) => request("POST", "/api/demo/time", body),
  reset: () => request("POST", "/api/demo/reset"),
  surveillance: () => request("GET", "/api/surveillance"),
  alertHotspot: (body) => request("POST", "/api/surveillance/alert", body),
  evaluation: () => request("GET", "/api/eval"),
  runEvaluation: () => request("POST", "/api/eval/run"),
};
