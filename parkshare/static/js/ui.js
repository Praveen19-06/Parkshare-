// Behaviour shared by every page.
const csrfToken = document.querySelector("[name=csrf-token]").content;

// Send something to the server and read its JSON. Errors carry a message that can be shown.
async function api(url, body) {
  let reply, data;
  try {
    reply = await fetch(url, body === undefined ? undefined : {
      method: "POST", headers: { "X-CSRF-Token": csrfToken, ...(body instanceof FormData ? {} : { "Content-Type": "application/json" }) },
      body: body instanceof FormData ? body : JSON.stringify(body),
    });
    data = await reply.json();
  } catch (error) {
    throw new Error("Couldn't reach ParkShare+. Check your connection and try again.");
  }
  if (!reply.ok) throw new Error(data.error || "That didn't work. Try again.");
  return data;
}

function busy(button, text) {
  const before = [...button.childNodes];
  button.disabled = true; button.classList.add("busy"); button.replaceChildren(text);
  return () => { button.disabled = false; button.classList.remove("busy"); button.replaceChildren(...before); };
}

document.addEventListener("click", async (event) => {
  const menu = event.target.closest("[data-menu]"), account = document.querySelector("details.account");
  if (menu) { const open = document.getElementById("site-menu").classList.toggle("open"); menu.setAttribute("aria-expanded", open); return; }
  if (event.target.closest(".site-menu a")) closeMenu(); // Links to a part of this page don't reload it
  if (account && !event.target.closest(".account")) account.open = false;

  const eye = event.target.closest(".password button");
  if (eye) {
    const input = eye.parentNode.querySelector("input"), show = input.type === "password";
    input.type = show ? "text" : "password"; eye.setAttribute("aria-pressed", show); eye.setAttribute("aria-label", show ? "Hide password" : "Show password");
  }
  if (event.target.closest("[data-print]")) print();

  const heart = event.target.closest("[data-save]");
  if (heart) {
    if (!document.body.dataset.user) { location.href = "/login?" + new URLSearchParams({ next: location.pathname + location.search }); return; }
    heart.disabled = true;
    try { heart.setAttribute("aria-pressed", (await api("/api/favourites/" + heart.dataset.save, {})).saved); } catch (error) { alert(error.message); }
    heart.disabled = false;
  }
});
function closeMenu() {
  document.getElementById("site-menu").classList.remove("open"); document.querySelector("[data-menu]").setAttribute("aria-expanded", "false");
  const account = document.querySelector("details.account"); if (account) account.open = false;
}
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeMenu(); });

// Stop double presses, and show that something is happening.
document.addEventListener("submit", (event) => {
  const form = event.target;
  if (form.dataset.confirm && !confirm(form.dataset.confirm)) { event.preventDefault(); return; }
  if (event.defaultPrevented || form.dataset.send !== undefined || form.method !== "post") return;
  const button = event.submitter || form.querySelector("button:not([type=button])");
  if (button && form.dataset.busy) setTimeout(() => busy(button, form.dataset.busy + "…"));
});
addEventListener("pageshow", (event) => { if (event.persisted) location.reload(); }); // Back button: fetch a fresh page

// Arrive and leave boxes: moving the arrival keeps the length of the stay.
function localTime(date) {
  const two = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}T${two(date.getHours())}:${two(date.getMinutes())}`;
}
function linkTimes(form) {
  const start = form.elements.start, end = form.elements.end;
  let length = new Date(end.value) - new Date(start.value);
  const changed = () => form.dispatchEvent(new Event("change", { bubbles: true }));
  start.addEventListener("change", () => { if (start.value) end.value = localTime(new Date(+new Date(start.value) + length)); });
  end.addEventListener("change", () => { if (start.value && end.value > start.value) length = new Date(end.value) - new Date(start.value); });
  form.querySelectorAll("[data-hours]").forEach((chip) => chip.addEventListener("click", () => {
    length = chip.dataset.hours * 3600000; end.value = localTime(new Date(+new Date(start.value) + length)); changed();
  }));
  return { reset: () => { length = new Date(end.value) - new Date(start.value); } };
}
