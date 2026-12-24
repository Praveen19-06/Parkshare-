// The search page: the form, the list and the map all show the same filters.
const page = JSON.parse(document.getElementById("page").textContent);
const form = document.getElementById("search"), where = document.getElementById("where");
const list = document.getElementById("results"), statusLine = document.getElementById("status");
const map = makeMap("map", [13.0, 80.21], 11), layer = L.layerGroup().addTo(map);
const favourites = new Set(page.favourites);
const times = linkTimes(form);
let place = {}, latest = 0, shown = [], filters = page.filters;

function showFilters(f) {
  filters = f;
  ["start", "end", "vehicle", "sort"].forEach((k) => { form.elements[k].value = f[k]; });
  form.elements.min_price.value = f.min_price ?? ""; form.elements.max_price.value = f.max_price ?? "";
  if (![...form.elements.max_km.options].some((o) => +o.value === f.max_km)) form.elements.max_km.add(new Option("Within " + f.max_km + " km", f.max_km));
  form.elements.max_km.value = f.max_km;
  form.elements.setting.value = f.setting || "";
  form.querySelectorAll("[name=features]").forEach((box) => { box.checked = f.features.includes(box.value); });
  place = f.area ? { area: f.area } : f.lat !== null ? { place: f.place, lat: f.lat, lng: f.lng } : {};
  where.value = f.area || f.place || "";
  times.reset(); showCounts(f);
}
function showCounts(f) {
  const n = f.features.length + !!f.setting + !!f.min_price + !!f.max_price + (f.max_km !== 5);
  document.getElementById("filter-count").textContent = n ? `(${n})` : "";
  const minutes = (new Date(f.end) - new Date(f.start)) / 60000;
  document.getElementById("duration").textContent = "Staying " + [Math.floor(minutes / 60) && Math.floor(minutes / 60) + " h", minutes % 60 && (minutes % 60) + " min"].filter(Boolean).join(" ");
}

function card(s, f) {
  const item = el("li", "card result");
  const photo = el("div", "photo");
  if (s.photo) { const img = el("img"); img.src = "/photos/" + s.photo; img.alt = ""; img.loading = "lazy"; photo.append(img); }
  else photo.append(icon("car"), el("span", "", page.types[s.type] + ", no photo yet"));
  const body = el("div", "in"), title = el("h2"), link = el("a", "", s.title);
  link.href = `/space/${s.id}?` + new URLSearchParams({ start: f.start, end: f.end, vehicle: f.vehicle });
  title.append(link);
  const meta = el("p", "meta");
  if (s.km !== null) { const w = el("span"); w.append(icon("walk"), ` ${s.km} km, about ${s.walk} min walk`); meta.append(w); } else meta.append(el("span", "", s.area));
  if (s.rating) { const r = el("span"); r.append(icon("star", "star"), ` ${s.rating} (${s.rating_count})`); meta.append(r); }
  const cost = el("p", "cost"), total = el("b", "", rupees(s.total));
  cost.append(total, el("span", "quiet", rupees(s.price_per_hour) + " an hour"));
  const tags = el("div", "tags");
  tags.append(el("span", "tag ok", s.capacity > 1 ? `${s.free} of ${s.capacity} bays free` : "Free"), el("span", "tag", { bike: "Two-wheelers", car: "Up to a car", suv: "Up to an SUV" }[s.vehicle]));
  s.features.forEach((name) => tags.append(el("span", "tag", page.labels[name])));
  body.append(title, el("p", "meta", s.address), meta, dayStrip(s, f.start, f.end), tags, cost);
  const heart = el("button", "round save"); heart.type = "button"; heart.dataset.save = s.id;
  heart.setAttribute("aria-label", "Save to favourites"); heart.setAttribute("aria-pressed", favourites.has(s.id)); heart.append(icon("heart"));
  item.append(photo, body, heart);
  return item;
}

function render({ filters: f, results }) {
  shown = results.slice(0, 6).map((s) => s.id);
  const near = f.area ? "near " + f.area : f.place ? "near " + f.place : "across Chennai";
  statusLine.className = "";
  statusLine.replaceChildren(el("strong", "", (results.length === 1 ? "1 space free " : results.length + " spaces free ") + near));
  layer.clearLayers();
  const points = [];
  const centre = f.lat !== null ? [f.lat, f.lng] : page.areas[f.area];
  if (centre) L.marker(centre, { icon: priceIcon(f.area || f.place, "here"), interactive: false, zIndexOffset: -500 }).addTo(layer);
  list.replaceChildren(...results.map((s) => {
    const item = card(s, f), label = rupees(s.price_per_hour);
    const pin = L.marker([s.lat, s.lng], { icon: priceIcon(label), title: s.title, alt: s.title }).addTo(layer);
    const light = (on) => { pin.setIcon(priceIcon(label, on ? "on" : "")); pin.setZIndexOffset(on ? 1000 : 0); item.classList.toggle("on", on); };
    pin.on("click", () => { list.querySelectorAll(".on").forEach((n) => n.classList.remove("on")); light(true); item.scrollIntoView({ block: "center", behavior: "smooth" }); });
    item.addEventListener("mouseenter", () => light(true)); item.addEventListener("mouseleave", () => light(false));
    item.addEventListener("focusin", () => light(true)); item.addEventListener("focusout", () => light(false));
    points.push([s.lat, s.lng]);
    return item;
  }));
  if (!results.length) {
    const empty = el("li", "card empty");
    empty.append(icon("search"), el("h2", "", "No space is free for all of that"), el("p", "", "Try a shorter time, a wider distance, a higher price or fewer must-haves."));
    list.append(empty);
  }
  if (centre) points.push(centre);
  if (points.length) map.fitBounds(points, { padding: [36, 36], maxZoom: 15 });
}

function fail(message) { statusLine.className = "notice error"; statusLine.textContent = message; }

async function search({ save = false, quiet = false } = {}) {
  const mine = ++latest, params = new URLSearchParams(place);
  new FormData(form).forEach((value, key) => { if (value) params.append(key, value); });
  if (!quiet) list.setAttribute("aria-busy", "true");
  try {
    const data = await api("/api/spaces?" + params + (save ? "&save=1" : ""));
    if (mine !== latest) return; // A newer search has replaced this one
    filters = data.filters; showCounts(filters);
    if (quiet) { const before = shown.join(); if (data.results.slice(0, 6).map((s) => s.id).join() === before) return; }
    history.replaceState(null, "", "/find?" + params);
    render(data);
  } catch (error) { if (mine === latest && !quiet) fail(error.message); }
  finally { if (mine === latest) list.removeAttribute("aria-busy"); }
}

// Turn what was typed into a place. Known areas are answered here, streets by the server.
async function readPlace() {
  const text = where.value.trim();
  if (!text) { place = {}; return; }
  if (text === (place.area || place.place)) return;
  const found = await api("/api/place?" + new URLSearchParams({ q: text }));
  place = found.area ? { area: found.area } : { place: found.place, lat: found.lat, lng: found.lng };
}
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const done = busy(form.querySelector("button:not([type])"), "Searching…");
  try { await readPlace(); await search({ save: true }); } catch (error) { fail(error.message); }
  done();
});
form.addEventListener("change", async (event) => {
  if (event.target === where) { try { await readPlace(); } catch (error) { fail(error.message); return; } }
  search();
});
form.elements.sort.addEventListener("click", (e) => e.stopPropagation());
document.getElementById("clear").addEventListener("click", () => {
  form.querySelectorAll("[name=features]").forEach((b) => { b.checked = false; });
  form.elements.setting.value = ""; form.elements.min_price.value = form.elements.max_price.value = ""; form.elements.max_km.value = 5; search();
});
document.getElementById("locate").addEventListener("click", () => {
  if (!navigator.geolocation) { fail("This browser can't share your location. Type an area instead."); return; }
  statusLine.textContent = "Finding you…";
  navigator.geolocation.getCurrentPosition(({ coords }) => {
    place = { place: "Your location", lat: coords.latitude.toFixed(6), lng: coords.longitude.toFixed(6) }; where.value = "Your location"; search();
  }, () => fail("Your location isn't available. Allow it in the browser, or type an area."), { timeout: 10000 });
});
setInterval(() => { if (!document.hidden) search({ quiet: true }); }, 60000); // Bays get taken: keep the list true

showFilters(page.filters); render(page);

const typed = new URLSearchParams(location.search).get("q"); // From the search box on the home page
if (typed && typed.trim()) { where.value = typed.trim().slice(0, 100); form.requestSubmit(); }
