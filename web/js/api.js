// Thin wrapper over the PEPilot REST API.
async function request(method, url, body) {
  const res = await fetch(url, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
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
