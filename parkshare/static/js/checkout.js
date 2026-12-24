// Paying online. The server decides whether a payment counts. This page only opens Razorpay and passes on its reply.
const timer = document.getElementById("timer"), payButton = document.getElementById("pay"), checkButton = document.getElementById("check"), payStatus = document.getElementById("pay-status");
const tell = (text, kind) => { payStatus.textContent = text; payStatus.className = "notice " + (kind || ""); };

if (timer) {
  const ends = Date.now() + timer.dataset.seconds * 1000;
  const tick = () => {
    const left = Math.max(0, Math.round((ends - Date.now()) / 1000));
    timer.textContent = Math.floor(left / 60) + ":" + String(left % 60).padStart(2, "0");
    if (!left && !document.querySelector(".razorpay-container[style*='block']")) { clearInterval(clock); location.reload(); }
  };
  const clock = setInterval(tick, 1000); tick();
}

function finish({ result, next }) {
  if (result === "confirmed") { tell("Payment received. Opening your booking…", "ok"); location.href = next; }
  else if (result === "refunding") tell("The space was taken before your payment arrived. Your money is being sent back.", "error");
  else tell("No completed payment yet. If you've just paid, wait a minute and check again.", "wait");
}
async function check(url) { try { finish(await api(url, {})); } catch (error) { tell(error.message, "error"); } }
if (checkButton) checkButton.addEventListener("click", () => { tell("Checking…"); check(checkButton.dataset.url); });

if (payButton) payButton.addEventListener("click", async () => {
  if (!window.Razorpay) { tell("The payment window couldn't load. Check your connection and reload the page.", "error"); return; }
  const done = busy(payButton, "Opening payment…");
  try {
    const order = await api(payButton.dataset.order, {});
    const left = parseInt(timer.textContent) * 60 + parseInt(timer.textContent.split(":")[1]);
    const box = new Razorpay({
      key: order.key, order_id: order.order_id, amount: order.amount, currency: "INR", name: "ParkShare+", description: order.title,
      prefill: { name: order.name, email: order.email, contact: order.phone }, theme: { color: "#1253b0" }, timeout: Math.max(30, left),
      modal: { ondismiss: () => { done(); tell("Payment cancelled. You haven't been charged, and we're still holding your space.", "wait"); } },
      handler: async (reply) => {
        tell("Checking your payment…");
        try { finish(await api(payButton.dataset.verify, reply)); }
        catch (error) { tell(error.message + " Checking with the bank…", "wait"); await check(payButton.dataset.check); }
        done();
      },
    });
    box.on("payment.failed", (r) => tell("That payment failed: " + (r.error.description || "try another method") + " You can try again.", "error"));
    box.open();
  } catch (error) { done(); tell(error.message, "error"); }
});
