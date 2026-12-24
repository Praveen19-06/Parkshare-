// Shows the server's price for the chosen times. Used on the space page and while booking.
const quoteForm = document.getElementById("quote"), breakdown = document.querySelector("[data-breakdown]");
let quoteCount = 0, lastQuote = null;
linkTimes(quoteForm);

async function showQuote() {
  const mine = ++quoteCount, f = quoteForm.elements, problem = document.querySelector("[data-problem]");
  const params = new URLSearchParams({ start: f.start.value, end: f.end.value, vehicle: f.vehicle.value });
  if (f.coupon && f.coupon.value.trim()) params.set("coupon", f.coupon.value.trim());
  const go = quoteForm.querySelector("button:not([type])");
  let message = null;
  try {
    const q = await api(quoteForm.dataset.quote + "?" + params);
    if (mine !== quoteCount) return;
    lastQuote = q; message = q.problem;
    const c = q.cost, lines = el("dl", "lines");
    const line = (name, value, kind) => { const d = el("div", kind || ""); d.append(el("dt", "", name), el("dd", "", value)); lines.append(d); };
    line("Parking, " + q.duration, rupees(c.parking_charge));
    if (c.discount) line("Coupon", "−" + rupees(c.discount));
    if (c.platform_fee) line("Online booking fee", rupees(c.platform_fee));
    if (c.tax) line("GST on the fee", rupees(c.tax));
    line("Total online", rupees(c.total), "sum");
    breakdown.replaceChildren(lines);
    if (c.platform_fee || c.discount) breakdown.append(el("p", "quiet small", "Or " + rupees(c.parking_charge) + " if you pay on arrival."));
    quoteForm.dispatchEvent(new CustomEvent("quoted", { detail: q }));
  } catch (error) {
    if (mine !== quoteCount) return;
    message = error.message; breakdown.replaceChildren();
  }
  if (message && !(problem && quoteForm.dataset.steps !== undefined)) breakdown.prepend(el("p", "notice error", message));
  if (problem) { problem.textContent = message || ""; problem.className = message ? "notice error" : ""; }
  // Steps read this: an invalid box stops "Continue".
  f.end.setCustomValidity(message && !/coupon/i.test(message) ? message : "");
  if (f.coupon) f.coupon.setCustomValidity(message && /coupon/i.test(message) ? message : "");
  if (go && quoteForm.dataset.steps === undefined) go.disabled = !!message;
}
quoteForm.addEventListener("change", showQuote);
showQuote();
