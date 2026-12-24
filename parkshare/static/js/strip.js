// Drawing helpers: elements, icons, the day strip and the map.
const DAY = 1440;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function icon(name, extra) {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), use = document.createElementNS(ns, "use");
  svg.setAttribute("class", "icon " + (extra || "")); svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", "/static/icons.svg#" + name); svg.append(use);
  return svg;
}

const rupees = (n) => "₹" + Number(n).toLocaleString("en-IN", { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 });

function minuteLabel(m) {
  if (m <= 0 || m >= DAY) return "midnight";
  const h = Math.floor(m / 60), rest = m % 60;
  return (h % 12 || 12) + (rest ? ":" + String(rest).padStart(2, "0") : "") + (h < 12 ? " am" : " pm");
}

// One day drawn like a painted kerb: hatched = full, grey = closed, yellow = your time.
function dayStrip(space, start, end) {
  const midnight = new Date(start); midnight.setHours(0, 0, 0, 0);
  const from = Math.max(0, (new Date(start) - midnight) / 60000);
  const to = Math.min(DAY, (new Date(end) - midnight) / 60000);
  const wrap = el("div", "strip");
  const bar = el("div", "bar");
  const block = (a, z, kind) => {
    if (z <= a) return;
    const b = el("span", kind);
    b.style.left = (a / DAY) * 100 + "%"; b.style.width = ((z - a) / DAY) * 100 + "%";
    bar.append(b);
  };
  block(0, space.opens, "closed"); block(space.closes, DAY, "closed");
  space.full.forEach(([a, z]) => block(a, z, "full"));
  block(from, to, "yours");
  const ticks = el("div", "ticks");
  [360, 720, 1080].forEach((m) => { const t = el("span", "", m === 720 ? "noon" : minuteLabel(m)); t.style.left = (m / DAY) * 100 + "%"; ticks.append(t); });
  const full = space.full.length ? "Full " + space.full.map(([a, z]) => minuteLabel(a) + " to " + minuteLabel(z)).join(", ") : "No full periods";
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", full + ". Your time: " + minuteLabel(from) + " to " + minuteLabel(to) + ".");
  wrap.append(bar, ticks);
  return wrap;
}

function makeMap(id, centre, zoom) {
  const map = L.map(id, { scrollWheelZoom: false }).setView(centre, zoom);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);
  return map;
}

function priceIcon(text, kind) {
  const node = el("span", "pin " + (kind || ""), text);
  return L.divIcon({ html: node, className: "", iconSize: [0, 0] });
}
