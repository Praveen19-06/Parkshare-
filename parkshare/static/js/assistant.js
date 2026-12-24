// The chat on the search page. The conversation is kept for this tab only.
const panel = document.getElementById("ask"), opener = document.getElementById("ask-open");
const talk = document.getElementById("talk"), askForm = document.getElementById("ask-form"), askText = document.getElementById("ask-text");
const KEY = "assistant-" + (document.body.dataset.user || "guest");
const HELLO = "Tell me where, when and what you drive. You can follow up with things like “make it cheaper” or “which one has CCTV?”";
let turns = [];
try { turns = JSON.parse(sessionStorage.getItem(KEY)) || []; } catch (e) { /* start fresh */ }

// Turn [#12] into a link to that space. Everything else stays plain text.
function say(turn) {
  const bubble = el("div", "say" + (turn.role === "user" ? " me" : turn.bad ? " bad" : ""));
  turn.text.split(/(\[#\d+\])/).forEach((part) => {
    const id = /^\[#(\d+)\]$/.exec(part), space = id && turn.spaces && turn.spaces[id[1]];
    if (!space) { bubble.append(part); return; }
    const link = el("a", "", space.title); link.href = "/space/" + id[1] + (turn.query ? "?" + turn.query : ""); bubble.append(link);
  });
  if (turn.proposal) {
    const p = turn.proposal, go = el("a", "button tiny", "Review and book, " + rupees(p.total));
    go.href = `/space/${p.space_id}/book?` + new URLSearchParams({ start: p.start, end: p.end, vehicle: p.vehicle });
    bubble.append(el("br"), go);
  }
  talk.append(bubble); talk.scrollTop = talk.scrollHeight;
  return bubble;
}
function keep(turn) {
  turns.push(turn); turns = turns.slice(-20);
  try { sessionStorage.setItem(KEY, JSON.stringify(turns)); } catch (e) { /* not kept */ }
  return say(turn);
}
function draw() { talk.replaceChildren(); say({ role: "assistant", text: HELLO }); turns.forEach(say); }
function toggle(open) { panel.hidden = !open; opener.hidden = open; if (open) { draw(); askText.focus(); } else opener.focus(); }

opener.addEventListener("click", () => toggle(true));
document.getElementById("ask-close").addEventListener("click", () => toggle(false));
document.getElementById("ask-reset").addEventListener("click", () => { turns = []; try { sessionStorage.removeItem(KEY); } catch (e) { /* nothing kept */ } draw(); askText.focus(); });
panel.addEventListener("keydown", (e) => { if (e.key === "Escape") toggle(false); });

askForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = askText.value.trim(), button = askForm.querySelector("button");
  if (!message || button.disabled) return;
  const history = turns.filter((t) => !t.bad).slice(-6).map(({ role, text }) => ({ role, text }));
  keep({ role: "user", text: message }); askText.value = ""; button.disabled = true;
  const wait = say({ role: "assistant", text: "Looking" }); wait.classList.add("thinking");
  try {
    const answer = await api("/api/assistant", { message, history, filters, shown });
    wait.remove();
    const f = answer.filters;
    keep({ role: "assistant", text: answer.text, spaces: answer.spaces, proposal: answer.proposal, query: f && new URLSearchParams({ start: f.start, end: f.end, vehicle: f.vehicle }).toString() });
    if (answer.results) {
      const earlier = shown;
      showFilters(f); render({ filters: f, results: answer.results });
      // Follow-ups can be about what it just recommended, the new results, or its earlier suggestions
      shown = [...new Set([...answer.picks, ...shown.slice(0, 3), ...earlier])].slice(0, 6);
    }
  } catch (error) { wait.remove(); keep({ role: "assistant", text: error.message, bad: true }); }
  button.disabled = false; askText.focus();
});

const asked = new URLSearchParams(location.search).get("ask"); // A question typed on the home page
if (asked && asked.trim()) {
  history.replaceState(null, "", "/find"); // so a refresh doesn't ask again
  toggle(true); askText.value = asked.trim().slice(0, 500); askForm.requestSubmit();
}
