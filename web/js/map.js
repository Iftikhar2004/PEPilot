// Live stock map: hospitals light up as YES / NO replies arrive; dashed route to the booked hospital.
/* global L */
import { icon } from "./icons.js";

let map, facilityLayer, caseLayer, onPick = null;

export function initMap(center) {
  map = L.map("map", { zoomControl: true, attributionControl: true }).setView(center, 9);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);
  facilityLayer = L.layerGroup().addTo(map);
  caseLayer = L.layerGroup().addTo(map);
  map.on("click", (e) => {
    if (onPick) {
      const cb = onPick;
      setPickMode(null);
      cb(e.latlng.lat, e.latlng.lng);
    }
  });
}

export function setPickMode(cb) {
  onPick = cb;
  document.getElementById("map").classList.toggle("picking", !!cb);
  document.getElementById("pickHint").classList.toggle("hidden", !cb);
}

function stateFor(f, detail) {
  if (f.is_referral) return "lilac";
  const races = detail?.races || [];
  const replies = Object.assign({}, ...races.map((r) => r.replies));
  const ans = replies[String(f.id)];
  if (ans === "yes") return "mint";
  if (ans === "no") return "coral";
  const last = races[races.length - 1];
  if (last && last.facility_ids.includes(f.id)) return last.status === "open" ? "ice asked" : "ice";
  if (!detail && f.last_answer === "yes") return "mint";
  if (!detail && f.last_answer === "no") return "coral";
  return "";
}

const markerIcon = (cls, size = 18) => L.divIcon({
  className: "", iconSize: [size, size], iconAnchor: [size / 2, size / 2],
  html: `<div class="fac-marker ${cls}">${icon("plus", { size: 11, stroke: 3 }).outerHTML}</div>`,
});

export function renderMap(facilities, detail) {
  if (!map) return;
  facilityLayer.clearLayers();
  caseLayer.clearLayers();
  for (const f of facilities) {
    const cls = `${stateFor(f, detail)} ${f.open_now ? "" : "closed"}`;
    L.marker([f.lat, f.lng], { icon: markerIcon(cls) })
      .bindTooltip(`<b>${f.code} · ${f.name}</b><br><span style="color:#8d9ca7">${f.type} · ${f.hours}` +
        `${f.open_now ? "" : " · closed now"}${f.offers_rig ? " · RIG" : ""}${f.phone_linked ? ` · linked to a ${f.linked_channel} phone` : ""}</span>`,
        { direction: "top", offset: [0, -8] })
      .addTo(facilityLayer);
  }
  if (detail && detail.lat != null) {
    const bite = L.divIcon({ className: "", iconSize: [30, 30], iconAnchor: [15, 15],
      html: `<div class="bite-marker">${icon("map-pin", { size: 15, stroke: 2.4 }).outerHTML}</div>` });
    L.marker([detail.lat, detail.lng], { icon: bite, zIndexOffset: 1000 })
      .bindTooltip(`<b>${detail.code}</b><br><span style="color:#8d9ca7">Bite location</span>`, { direction: "top", offset: [0, -14] })
      .addTo(caseLayer);
    if (detail.facility) {
      L.polyline([[detail.lat, detail.lng], [detail.facility.lat, detail.facility.lng]],
        { color: "#7fe0b6", weight: 3, opacity: .9, dashArray: "6 8" }).addTo(caseLayer);
    }
  }
}

export function focusCase(detail) {
  if (!map || !detail || detail.lat == null) return;
  const pts = [[detail.lat, detail.lng]];
  if (detail.facility) pts.push([detail.facility.lat, detail.facility.lng]);
  if (pts.length > 1) map.fitBounds(pts, { padding: [70, 70], maxZoom: 11 });
  else map.setView(pts[0], 10);
}
