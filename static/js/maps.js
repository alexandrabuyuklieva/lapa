(function () {
  "use strict";

  const TILE_URL = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
  const ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
  const COLORS = { lost: "#dc3545", found: "#0dcaf0", sighting: "#e4572e" };

  function readJson(id) {
    const node = id && document.getElementById(id);
    return node ? JSON.parse(node.textContent) : [];
  }

  function pin(marker, index) {
    const color = COLORS[marker.kind] || "#6c757d";
    const label = marker.kind === "sighting" ? String(index) : "";
    return L.divIcon({
      className: "",
      html: `<div style="background:${color};width:26px;height:26px;border-radius:50%;border:3px solid #fff;` +
            `box-shadow:0 2px 6px rgba(0,0,0,.35);color:#fff;font:700 12px/20px Nunito,sans-serif;text-align:center">${label}</div>`,
      iconSize: [26, 26],
      iconAnchor: [13, 13],
    });
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  function initDisplayMap(el) {
    const map = L.map(el).setView([+el.dataset.lat, +el.dataset.lng], +el.dataset.zoom || 12);
    L.tileLayer(TILE_URL, { attribution: ATTRIBUTION, maxZoom: 19 }).addTo(map);

    const markers = readJson(el.dataset.markers);
    const bounds = [];
    let sightingNo = 0;
    markers.forEach((m) => {
      if (m.kind === "sighting") sightingNo += 1;
      L.marker([m.lat, m.lng], { icon: pin(m, sightingNo) })
        .addTo(map)
        .bindPopup(`<a href="${encodeURI(m.url)}">${escapeHtml(m.title)}</a>`);
      bounds.push([m.lat, m.lng]);
    });

    if (el.dataset.trail && bounds.length > 1) {
      L.polyline(bounds, { color: COLORS.sighting, weight: 3, dashArray: "6 8" }).addTo(map);
    }
    if (bounds.length > 1) map.fitBounds(bounds, { padding: [30, 30], maxZoom: 16 });
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".lapa-map").forEach(initDisplayMap);
  });
})();
