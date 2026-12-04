// Live stock map: facilities change colour as YES / NO replies arrive; route line to the booked facility.
/* global L */
const COLORS = { grey: "#94a3b8", blue: "#2563eb", green: "#138a4b", red: "#c4302b", purple: "#7c3aed" };

let map, facilityLayer, caseLayer, onPick = null;

export function initMap(center) {
  map = L.map("map", { zoomControl: true }).setView(center, 9);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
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

function colorFor(f, detail) {
  if (f.is_referral) return COLORS.purple;
  const race = detail?.races?.length ? detail.races[detail.races.length - 1] : null;
  const allReplies = Object.assign({}, ...(detail?.races || []).map((r) => r.replies));
  const ans = allReplies[String(f.id)];
  if (ans === "yes") return COLORS.green;
  if (ans === "no") return COLORS.red;
  if (race && race.facility_ids.includes(f.id)) return COLORS.blue;
  if (!detail && f.last_answer === "yes") return COLORS.green;
  if (!detail && f.last_answer === "no") return COLORS.red;
  return COLORS.grey;
}

export function renderMap(facilities, detail) {
  if (!map) return;
  facilityLayer.clearLayers();
  caseLayer.clearLayers();
  for (const f of facilities) {
    const color = colorFor(f, detail);
    const marker = L.circleMarker([f.lat, f.lng], {
      radius: f.type === "BHU" ? 7 : 9, color: "#fff", weight: 2, fillColor: color,
      fillOpacity: f.open_now ? 0.95 : 0.35,
    }).bindTooltip(`<b>${f.code}</b> · ${f.name}<br>${f.type} · ${f.hours}${f.open_now ? "" : " · CLOSED now"}` +
      `${f.offers_rig ? " · RIG" : ""}${f.phone_linked ? `<br>📱 linked to a ${f.linked_channel} phone` : ""}`);
    marker.addTo(facilityLayer);
  }
  if (detail && detail.lat != null) {
    L.marker([detail.lat, detail.lng], { title: "Bite location" })
      .bindTooltip(`🐕 ${detail.code}: bite location`, { permanent: false }).addTo(caseLayer);
    if (detail.facility) {
      L.polyline([[detail.lat, detail.lng], [detail.facility.lat, detail.facility.lng]],
        { color: COLORS.green, weight: 4, dashArray: "8 8" }).addTo(caseLayer);
    }
  }
}

export function focusCase(detail) {
  if (!map || !detail || detail.lat == null) return;
  const pts = [[detail.lat, detail.lng]];
  if (detail.facility) pts.push([detail.facility.lat, detail.facility.lng]);
  if (pts.length > 1) map.fitBounds(pts, { padding: [60, 60], maxZoom: 11 });
  else map.setView(pts[0], 10);
}
