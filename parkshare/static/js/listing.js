// Listing a space: the pin, photos, closed dates, the estimate, the review and publishing.
const f = stepForm.elements;

// --- Pin ---
const has = () => f.lat.value !== "" && f.lng.value !== "" && isFinite(f.lat.value) && isFinite(f.lng.value);
const map = makeMap("map", has() ? [+f.lat.value, +f.lng.value] : [13.02, 80.22], has() ? 16 : 12);
const pinStatus = document.getElementById("pin-status");
let marker = null;
function place(lat, lng, zoom) {
  if (lat !== undefined) { f.lat.value = (+lat).toFixed(6); f.lng.value = (+lng).toFixed(6); }
  if (!has()) return;
  const spot = [+f.lat.value, +f.lng.value];
  if (marker) marker.setLatLng(spot); else marker = L.marker(spot, { icon: priceIcon("P", "on"), alt: "Your space" }).addTo(map);
  if (zoom) map.setView(spot, zoom);
}
map.on("click", (e) => place(e.latlng.lat, e.latlng.lng));
[f.lat, f.lng].forEach((box) => box.addEventListener("change", () => place(undefined, undefined, 16)));
document.getElementById("find-address").addEventListener("click", async () => {
  if (f.address.value.trim().length < 3) { pinStatus.textContent = "Type the address first."; return; }
  pinStatus.textContent = "Looking…";
  try { const found = await api("/api/place?" + new URLSearchParams({ q: f.address.value })); place(found.lat, found.lng, 16); pinStatus.textContent = "Found. Move the pin to the exact entrance."; }
  catch (error) { pinStatus.textContent = error.message; }
});
place();

// --- Photos: chosen here, sent after the listing is saved. When editing, they go straight away. ---
const picker = document.getElementById("photos"), uploads = document.getElementById("uploads"), photoStatus = document.getElementById("photo-status"), drop = document.getElementById("drop");
const editing = stepForm.dataset.space;
let room = +stepForm.dataset.photoLimit, waiting = [];

function addPhotos(files) {
  photoStatus.textContent = "";
  for (const file of files) {
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) { photoStatus.textContent = file.name + " isn't a JPG, PNG or WebP."; continue; }
    if (file.size > 8 * 1024 * 1024 - 2000) { photoStatus.textContent = file.name + " is over 8 MB."; continue; }
    if (room < 1) { photoStatus.textContent = "That's the most photos a space can have. Remove one first."; break; }
    room -= 1;
    const figure = el("figure"), img = el("img"), remove = el("button", "round");
    img.src = URL.createObjectURL(file); img.alt = file.name; remove.type = "button"; remove.setAttribute("aria-label", "Remove photo"); remove.append(icon("close"));
    figure.append(img, remove); uploads.append(figure);
    const photo = { file, figure }; waiting.push(photo);
  }
  if (editing) sendPhotos(editing).catch((error) => { photoStatus.textContent = error.message; });
}
picker.addEventListener("change", () => { addPhotos(picker.files); picker.value = ""; });
["dragenter", "dragover"].forEach((n) => drop.addEventListener(n, (e) => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach((n) => drop.addEventListener(n, () => drop.classList.remove("over")));
drop.addEventListener("drop", (e) => { e.preventDefault(); addPhotos(e.dataTransfer.files); });
uploads.addEventListener("click", async (event) => {
  const button = event.target.closest("button"); if (!button) return;
  const figure = button.parentNode;
  if (figure.dataset.photo) { try { await api(`/my-spaces/${editing}/photos/${figure.dataset.photo}/remove`, {}); } catch (error) { photoStatus.textContent = error.message; return; } }
  waiting = waiting.filter((p) => p.figure !== figure); figure.remove(); room += 1;
});

// XMLHttpRequest, because fetch can't report upload progress.
function sendPhoto(spaceId, { file, figure }) {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest(), body = new FormData(), bar = el("progress"); bar.max = 1; bar.value = 0; figure.append(bar);
    body.append("photo", file); request.open("POST", `/my-spaces/${spaceId}/photos`); request.setRequestHeader("X-CSRF-Token", csrfToken);
    request.upload.onprogress = (e) => { if (e.lengthComputable) bar.value = e.loaded / e.total; };
    request.onloadend = () => {
      bar.remove();
      let reply = {}; try { reply = JSON.parse(request.responseText); } catch (e) { /* no reply */ }
      if (request.status === 200) { figure.dataset.photo = reply.photo_id; resolve(); } else reject(new Error(file.name + ": " + (reply.error || "the upload didn't finish.")));
    };
    request.send(body);
  });
}
async function sendPhotos(spaceId) {
  const batch = waiting; waiting = [];
  const problems = [];
  for (const photo of batch) { try { await sendPhoto(spaceId, photo); } catch (error) { problems.push(error.message); photo.figure.remove(); room += 1; } }
  if (problems.length) throw new Error(problems.join(" "));
}

// --- Closed dates ---
const tools = document.getElementById("closed-tools"), picked = el("input"), add = el("button", "button plain tiny", "Close this date");
picked.type = "date"; picked.min = localTime(new Date()).slice(0, 10); picked.style.width = "auto"; picked.setAttribute("aria-label", "Date to close"); add.type = "button"; tools.append(picked, add);
add.addEventListener("click", () => { if (picked.value) { f.closed_days.value = [...new Set([...f.closed_days.value.split(/[,\s]+/).filter(Boolean), picked.value])].sort().join(", "); picked.value = ""; } });

// --- Estimate ---
const estimate = document.getElementById("estimate"), hours = estimate.querySelector("[data-hours-range]"), days = estimate.querySelector("[data-days-range]");
function guess() {
  const rate = +f.price_per_hour.value || 0, most = +f.price_per_day.value || Infinity;
  estimate.querySelector("[data-hours-label]").textContent = hours.value; estimate.querySelector("[data-days-label]").textContent = days.value;
  estimate.querySelector("output").textContent = rupees(Math.round((Math.min(rate * hours.value, most) + (+f.extra_fee.value || 0)) * days.value));
}
estimate.addEventListener("input", guess); [f.price_per_hour, f.price_per_day, f.extra_fee].forEach((b) => b.addEventListener("input", guess)); guess();

// --- Review ---
const dayBoxes = [...stepForm.querySelectorAll("[name=open_days]")];
function checkDays() { dayBoxes[0].setCustomValidity(dayBoxes.some((b) => b.checked) ? "" : "Choose at least one day."); f.close_minute.setCustomValidity(+f.close_minute.value > +f.open_minute.value ? "" : "Closing time must be after opening time."); }
stepForm.addEventListener("change", checkDays); checkDays();
stepForm.addEventListener("step", ({ detail }) => {
  if (detail === 0) map.invalidateSize();
  if (detail !== steps.length - 1) return;
  const text = (name) => f[name].selectedOptions ? f[name].selectedOptions[0].text : f[name].value, money = (name) => (f[name].value ? rupees(f[name].value) : "None");
  const names = (boxes) => boxes.filter((b) => b.checked).map((b) => b.nextElementSibling.textContent).join(", ") || "None";
  const parts = [["Location", 0, [["Address", f.address.value + ", " + f.pincode.value]]],
    ["Details", 1, [["Name", f.title.value], ["Description", f.description.value], ["Type", text("parking_type")], ["Fits up to", text("largest_vehicle")], ["Bays", f.capacity.value], ["It has", names([...steps[1].querySelectorAll("[type=checkbox]")])]]],
    ["Photos", 2, [["Photos", uploads.children.length]]],
    ["Availability", 3, [["Days", names(dayBoxes)], ["Hours", text("open_minute") + " to " + text("close_minute")], ["Stay", text("min_minutes") + " to " + text("max_hours")], ["Notice", text("notice_minutes")], ["Closed", f.closed_days.value || "No dates"]]],
    ["Pricing", 4, [["Per hour", money("price_per_hour")], ["Most for a day", money("price_per_day")], ["Overnight", money("price_overnight")], ["Entry charge", money("extra_fee")]]]];
  document.getElementById("review").replaceChildren(...parts.map(([title, step, lines]) => {
    const box = el("section"), head = el("h3", "", title), edit = el("button", "link small", "Edit"), dl = el("dl", "lines"); edit.type = "button"; edit.addEventListener("click", () => go(step)); head.append(edit);
    lines.forEach(([k, v]) => { const d = el("div"); d.append(el("dt", "", k), el("dd", "", v)); dl.append(d); }); box.append(head, dl); return box;
  }));
});

// --- Publish ---
const sendStatus = document.getElementById("send-status");
let saved = null; // Kept, so a photo problem can't create the listing twice
stepForm.addEventListener("submit", async (event) => {
  event.preventDefault(); sendStatus.hidden = true;
  const done = busy(send, editing ? "Saving…" : "Publishing…");
  try {
    if (!saved || editing) saved = await api(location.pathname, new FormData(stepForm));
    if (waiting.length) go(2);
    await sendPhotos(saved.space_id);
    location.href = saved.next;
  } catch (error) {
    sendStatus.textContent = saved && !editing ? "Your space is live, but a photo didn't upload. " + error.message + " Press publish again to finish without it." : error.message;
    sendStatus.hidden = false; done();
  }
});
