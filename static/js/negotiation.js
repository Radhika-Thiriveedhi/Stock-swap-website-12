document.addEventListener("DOMContentLoaded", () => {
  const offerPrice = document.getElementById("negOfferPrice");
  const offerQty = document.getElementById("negOfferQty");
  const offerTotal = document.getElementById("negTotalPreview");

  function refreshOfferTotal() {
    if (!offerPrice || !offerTotal) return;
    const p = parseFloat(offerPrice.value || "0") || 0;
    const q = offerQty
      ? parseInt(offerQty.value || "0", 10) || 0
      : parseInt(offerPrice.getAttribute("data-default-qty") || "1", 10);
    offerTotal.textContent = `₹${(p * q).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  }

  if (offerPrice) {
    offerPrice.addEventListener("input", refreshOfferTotal);
    if (offerQty) offerQty.addEventListener("input", refreshOfferTotal);
    refreshOfferTotal();
  }

  document.querySelectorAll("[data-offer-price]").forEach((chip) => {
    chip.addEventListener("click", () => {
      if (!offerPrice) return;
      offerPrice.value = chip.getAttribute("data-offer-price");
      refreshOfferTotal();
    });
  });
});
