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

// rows have _lat and _lng. name is the column to label each pin with, and count the one that sizes it. rows with an
// _area get a color for each one, a key, and buttons for the home area and everywhere
export function placeMap(rows, { name, count }) {
  const box = el("div", { className: "map" });
  const areas = new Map(rows.filter((row) => row._area).map((row) => [row._color, row._area]));
  const nearby = rows.filter((row) => row._area && row._color === 1);
  const zooms = el("div", { className: "map-zoom" });
  const watcher = new IntersectionObserver(
    async ([entry]) => {
      if (!entry.isIntersecting) return;
      watcher.disconnect();
      const zoomTo = drawMap(await loadLeaflet(), box, rows, name, count);
      if (!nearby.length) return;
      zoomTo(nearby);
      const button = (textContent, shown) =>
        el("button", { type: "button", textContent, onclick: () => zoomTo(shown) });
      zooms.append(button(areas.get(1), nearby), button("Everywhere", rows));
    },
    { rootMargin: "400px" },
  );
  watcher.observe(box);
  if (areas.size < 2) return el("div", {}, zooms, box);

  const key = [...areas].sort(([a], [b]) => a - b);
  const names = key.map(([color, area]) => el("span", {}, el("i", { className: `area-${color}` }), area));
  return el("div", {}, zooms, el("div", { className: "map-key" }, ...names), box);
}

// draws the map, and gives back what moves it to some of the rows
function drawMap(L, box, rows, name, count) {
  const map = L.map(box, { scrollWheelZoom: false });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);

  const spots = (some) => some.map((row) => [row._lat, row._lng]);
  const zoomTo = (some) => map.fitBounds(spots(some), { maxZoom: 10, padding: [40, 40] });
  // zoom to the ten biggest, so one person from far away doesn't zoom the map out to the whole world
  zoomTo(byCount(rows, count).slice(0, 10));

  const pins = L.layerGroup().addTo(map);
  const drawPins = () => {
    pins.clearLayers();
    for (const group of groupPins(map, byCount(rows, count), count)) {
      const pin = drawPin(L, group, name).addTo(pins);
      // a pin for several places zooms in until they come apart
      if (group.rows.length > 1) {
        pin.on("click", () => map.fitBounds(spots(group.rows), { maxZoom: map.getZoom() + 3, padding: [70, 70] }));
      }
    }
  };
  map.on("zoomend", drawPins);
  drawPins();
  return zoomTo;
}

const byCount = (rows, count) => [...rows].sort((a, b) => b[count] - a[count]);
const pinSize = (total) => Math.round(Math.min(58, 24 + Math.sqrt(total) * 2.6));

// pins that would cover each other become one with their total, in the color of the biggest
function groupPins(map, rows, count) {
  const groups = [];
  for (const row of rows) {
    const at = map.latLngToLayerPoint([row._lat, row._lng]);
    const touches = (group) => group.at.distanceTo(at) < (pinSize(group.total) + pinSize(row[count])) * 0.62;
    const near = groups.find(touches);
    if (near) {
      near.rows.push(row);
      near.total += row[count];
    } else {
      groups.push({ at, rows: [row], total: row[count] });
    }
  }
  return groups;
}

function drawPin(L, { rows, total }, name) {
  const names = rows.slice(0, 3).map((row) => row[name]);
  const more = rows.length > 3 ? ` and ${rows.length - 3} more` : "";
  const words = `${names.join(" + ")}${more}: ${total}`;
  const [biggest] = rows;
  const color = biggest._area ? `area-${biggest._color}` : "";
  const size = pinSize(total);
  const icon = L.divIcon({
    className: "pin",
    html: el("span", { className: `pin-dot ${color}` }, el("b", { textContent: total })),
    iconSize: [size, size],
    // the point of the pin sits on the place, not its middle
    iconAnchor: [size / 2, size * 1.207],
    tooltipAnchor: [0, -size * 1.2],
  });
  const marker = L.marker([biggest._lat, biggest._lng], { icon, keyboard: true, alt: words });
  return marker.bindTooltip(el("span", { textContent: words }), { direction: "top" });
}
