const strip = document.getElementById("strip"), mapNode = document.getElementById("map");
const spot = [+mapNode.dataset.lat, +mapNode.dataset.lng];
L.marker(spot, { icon: priceIcon("P", "on"), alt: "This space" }).addTo(makeMap("map", spot, 15));

quoteForm.addEventListener("quoted", ({ detail }) => {
  const f = quoteForm.elements;
  strip.replaceChildren(dayStrip({ opens: +strip.dataset.opens, closes: +strip.dataset.closes, full: detail.full }, f.start.value, f.end.value));
});
const viewer = document.getElementById("viewer");
document.querySelectorAll("[data-full]").forEach((b) => b.addEventListener("click", () => { viewer.querySelector("img").src = b.dataset.full; viewer.showModal(); }));
viewer.addEventListener("click", () => viewer.close());
