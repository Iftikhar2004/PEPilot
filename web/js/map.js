// Stock maps: hospitals change colour as YES / NO answers arrive; dashed route to the booked hospital.
/* global L */
import { icon } from "./icons.js";

function stateFor(f, detail) {
  if (f.is_referral) return "referral";
  const races = detail?.races || [];
  const replies = Object.assign({}, ...races.map((r) => r.replies));
  const ans = replies[String(f.id)];
  if (ans === "yes") return "yes";
  if (ans === "no") return "no";
  const last = races[races.length - 1];
  if (last && last.facility_ids.includes(f.id) && last.status === "open") return "asked";
  if (!detail && f.last_answer) return f.last_answer === "yes" ? "yes" : "no";
  return "";
}

const facIcon = (cls) => L.divIcon({ className: "", iconSize: [16, 16], iconAnchor: [8, 8], html: `<div class="fac-marker ${cls}"></div>` });
const biteIcon = () => L.divIcon({ className: "", iconSize: [26, 26], iconAnchor: [13, 13],
  html: `<div class="bite-marker">${icon("map-pin", { size: 13, stroke: 2.6 }).outerHTML}</div>` });

/** Creates a map in the element with the given id. Returns { render, focus, invalidate }. */
export function makeMap(elId, center, zoom = 9) {
  const map = L.map(elId, { zoomControl: true, attributionControl: true, scrollWheelZoom: false }).setView(center, zoom);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);
  const facilities = L.layerGroup().addTo(map);
  const overlay = L.layerGroup().addTo(map);
  let lastKey = "";

  function render(list, detail = null) {
    facilities.clearLayers();
    overlay.clearLayers();
    for (const f of list) {
      const cls = `${stateFor(f, detail)} ${f.open_now ? "" : "closed"}`;
      L.marker([f.lat, f.lng], { icon: facIcon(cls) })
        .bindTooltip(`<b>${f.name.replace(" (synthetic)", "")}</b><br><span style="color:#6b7f78">${f.type} · ${f.hours}${f.open_now ? "" : " · closed now"}</span>`,
          { direction: "top", offset: [0, -6] })
        .addTo(facilities);
    }
    if (detail && detail.lat != null) {
      L.marker([detail.lat, detail.lng], { icon: biteIcon(), zIndexOffset: 1000 })
        .bindTooltip(`<b>${detail.code}</b><br><span style="color:#6b7f78">Bite location</span>`, { direction: "top", offset: [0, -12] })
        .addTo(overlay);
      if (detail.facility) {
        L.polyline([[detail.lat, detail.lng], [detail.facility.lat, detail.facility.lng]],
          { color: "#138a4b", weight: 3, dashArray: "6 7" }).addTo(overlay);
      }
      const key = `${detail.id}:${detail.facility?.id}`;
      if (key !== lastKey) { focus(detail); lastKey = key; }
    }
  }

  function focus(detail) {
    const pts = [[detail.lat, detail.lng]];
    if (detail.facility) pts.push([detail.facility.lat, detail.facility.lng]);
    if (pts.length > 1) map.fitBounds(pts, { padding: [50, 50], maxZoom: 10 });
    else map.setView(pts[0], 9);
  }

  function renderSurveillance(points, spots) {
    facilities.clearLayers();
    overlay.clearLayers();
    for (const sp of spots) {
      L.circle([sp.lat, sp.lng], { radius: 3000, color: "#b7791f", weight: 2, fillColor: "#f2c76c", fillOpacity: 0.25 })
        .bindTooltip(`<b>Hotspot · ${sp.district}</b><br><span style="color:#6b7f78">${sp.count} bites in 14 days</span>`).addTo(overlay);
    }
    for (const p of points) {
      L.circleMarker([p.lat, p.lng], { radius: 6, color: "#fff", weight: 2, fillColor: "#c4302b", fillOpacity: 0.9 })
        .bindTooltip(`<b>${p.code}</b>`).addTo(overlay);
    }
  }

  return { render, renderSurveillance, focus, invalidate: () => map.invalidateSize() };
}
