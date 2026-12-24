// Shows a long form one step at a time. Without JavaScript the whole form still works.
const stepForm = document.querySelector("[data-steps]"), steps = [...stepForm.querySelectorAll(".step")];
const [back, next, send] = ["back", "next", "submit"].map((n) => stepForm.querySelector(`[data-${n}]`));
const trail = el("ol", "steps");
let at = 0;
steps.forEach((step, i) => {
  const item = el("li"), jump = el("button", "", step.dataset.title);
  jump.type = "button"; jump.addEventListener("click", () => { if (i < at || ready(i)) go(i); });
  item.append(jump); trail.append(item);
});
stepForm.prepend(trail);

// Every step before `until` must be filled in. Stops at the first box with a problem and says what it is.
function ready(until) {
  for (let i = 0; i < until; i++) {
    const wrong = [...steps[i].querySelectorAll("input, select, textarea")].find((box) => !box.checkValidity());
    if (wrong) { go(i); wrong.reportValidity(); return false; }
  }
  return true;
}
function go(i, focus = true) {
  at = i;
  steps.forEach((step, n) => { step.hidden = n !== i; step.classList.toggle("show", n === i); });
  [...trail.children].forEach((item, n) => { item.classList.toggle("done", n < i); n === i ? item.setAttribute("aria-current", "step") : item.removeAttribute("aria-current"); });
  back.hidden = i === 0; next.hidden = i === steps.length - 1; send.hidden = i !== steps.length - 1;
  document.querySelectorAll("[data-show]").forEach((node) => {
    const box = stepForm.elements[node.dataset.show];
    node.textContent = box.type === "datetime-local" ? new Date(box.value).toLocaleString("en-IN", { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" })
      : box.selectedOptions[0].text + (stepForm.elements.plate ? ", " + stepForm.elements.plate.value.toUpperCase() : "");
  });
  stepForm.dispatchEvent(new CustomEvent("step", { detail: i }));
  if (focus) { trail.scrollIntoView({ block: "nearest" }); const title = steps[i].querySelector("h2"); title.tabIndex = -1; title.style.outline = "none"; title.focus(); }
}
back.addEventListener("click", () => go(at - 1));
next.addEventListener("click", () => { if (ready(at + 1)) go(at + 1); });
stepForm.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.matches("input") && at < steps.length - 1) { e.preventDefault(); next.click(); } });
stepForm.noValidate = true; // Boxes in hidden steps can't show their own message, so check them here
stepForm.addEventListener("submit", (event) => { if (!ready(steps.length)) { event.preventDefault(); event.stopImmediatePropagation(); } });
go(0, false);
