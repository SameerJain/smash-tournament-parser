// Maps of where players are from and where events were held, with Leaflet and OpenStreetMap.
// Leaflet only loads once someone scrolls near a map, so the rest of the page never waits on it.

import { el } from "./parts.js";

const LEAFLET = "https://unpkg.com/leaflet@1.9.4/dist/";
let leaflet;

function loadLeaflet() {
  leaflet ??= new Promise((resolve, reject) => {
    const style = el("link", {
      rel: "stylesheet",
      href: `${LEAFLET}leaflet.css`,
      integrity: "sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=",
      crossOrigin: "",
    });
    const script = el("script", {
      src: `${LEAFLET}leaflet.js`,
      integrity: "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=",
      crossOrigin: "",
      onload: () => resolve(window.L),
      onerror: reject,
    });
    document.head.append(style, script);
  });
  return leaflet;
}

// rows have _lat and _lng. name is the column to label each pin with, and count the one that sizes it
export function placeMap(rows, { name, count }) {
  const box = el("div", { className: "map" });
  const watcher = new IntersectionObserver(
    async ([entry]) => {
      if (!entry.isIntersecting) return;
      watcher.disconnect();
      drawMap(await loadLeaflet(), box, rows, name, count);
    },
    { rootMargin: "400px" },
  );
  watcher.observe(box);
  return box;
}

function drawMap(L, box, rows, name, count) {
  const map = L.map(box, { scrollWheelZoom: false });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);

  for (const row of rows) {
    const words = `${row[name]}: ${row[count]}`;
    const size = Math.round(Math.min(58, 24 + Math.sqrt(row[count]) * 2.6));
    const icon = L.divIcon({
      className: "pin",
      html: el("span", { className: "pin-dot" }, el("b", { textContent: row[count] })),
      iconSize: [size, size],
      // the point of the pin sits on the place, not its middle
      iconAnchor: [size / 2, size * 1.207],
      tooltipAnchor: [0, -size * 1.2],
    });
    L.marker([row._lat, row._lng], { icon, keyboard: true, alt: words })
      .bindTooltip(words, { direction: "top" })
      .addTo(map);
  }

  // zoom to the ten biggest, so one person from far away doesn't zoom the map out to the whole world
  const biggest = [...rows].sort((a, b) => b[count] - a[count]).slice(0, 10);
  const spots = biggest.map((row) => [row._lat, row._lng]);
  map.fitBounds(spots, { maxZoom: 11, padding: [30, 30] });
}
