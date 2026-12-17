document.addEventListener("DOMContentLoaded", () => {
  const qtyInput = document.getElementById("reqQuantityInput");
  const priceInput = document.getElementById("reqPriceInput");
  const totalOut = document.getElementById("reqTotalPreview");
  const diffOut = document.getElementById("reqSavingsPreview");

  function recalculate() {
    if (!qtyInput || !priceInput || !totalOut) return;
    const qty = Math.max(0, parseInt(qtyInput.value || "0", 10) || 0);
    const price = Math.max(0, parseFloat(priceInput.value || "0") || 0);
    const ask = parseFloat(priceInput.getAttribute("data-ask-price") || "0") || 0;
    const total = qty * price;
    totalOut.textContent = `₹${total.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

    if (diffOut && ask > 0 && price > 0) {
      const deltaPct = ((ask - price) / ask) * 100;
      if (deltaPct > 0.1) {
        diffOut.textContent = `${deltaPct.toFixed(1)}% below asking price (₹${(
          (ask - price) *
          qty
        ).toLocaleString("en-IN", { maximumFractionDigits: 2 })} savings)`;
        diffOut.className = "small text-pine fw-semibold";
      } else if (deltaPct < -0.1) {
        diffOut.textContent = `${Math.abs(deltaPct).toFixed(1)}% above listing ask`;
        diffOut.className = "small text-terra fw-semibold";
      } else {
        diffOut.textContent = "Matches seller's asking price";
        diffOut.className = "small text-muted";
      }
    }
  }

  if (qtyInput && priceInput) {
    qtyInput.addEventListener("input", recalculate);
    priceInput.addEventListener("input", recalculate);
    recalculate();
  }
});

// Guard negative manual input typing on exchange quantity fields cleanly
document.addEventListener("input", (evt) => {
  const target = evt.target;
  if (target && target.id === "reqQuantityInput" && parseInt(target.value || "0", 10) < 0) {
    target.value = "1";
  }
});
