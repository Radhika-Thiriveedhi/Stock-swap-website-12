document.addEventListener("DOMContentLoaded", () => {
  const invSelect = document.getElementById("listingInventorySelect");
  const qtyInput = document.getElementById("listingQuantityInput");
  const priceInput = document.getElementById("listingPriceInput");
  const origPriceInput = document.getElementById("listingOriginalPriceInput");
  const locationInput = document.getElementById("listingLocationInput");
  const maxHint = document.getElementById("maxAvailableHint");
  const lotValuePreview = document.getElementById("listingLotValuePreview");

  function syncFromInventory() {
    if (!invSelect) return;
    const option = invSelect.options[invSelect.selectedIndex];
    if (!option || !option.value) return;
    const maxAvail = parseInt(option.getAttribute("data-unlisted") || "0", 10);
    const unit = option.getAttribute("data-unit") || "units";
    const loc = option.getAttribute("data-location") || "";
    const mrp = option.getAttribute("data-mrp") || "";

    if (maxHint) {
      maxHint.textContent = `Max available to list: ${maxAvail} ${unit}`;
    }
    if (qtyInput && (!qtyInput.value || parseInt(qtyInput.value, 10) > maxAvail)) {
      qtyInput.max = maxAvail;
      if (maxAvail > 0 && !qtyInput.value) qtyInput.value = maxAvail;
    }
    if (locationInput && !locationInput.value && loc) {
      locationInput.value = loc;
    }
    if (origPriceInput && !origPriceInput.value && mrp) {
      origPriceInput.value = mrp;
    }
    updateLotPreview();
  }

  function updateLotPreview() {
    if (!qtyInput || !priceInput || !lotValuePreview) return;
    const q = parseFloat(qtyInput.value) || 0;
    const p = parseFloat(priceInput.value) || 0;
    const total = q * p;
    lotValuePreview.textContent = `₹${total.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  }

  if (invSelect) {
    invSelect.addEventListener("change", syncFromInventory);
    syncFromInventory();
  }
  if (qtyInput) qtyInput.addEventListener("input", updateLotPreview);
  if (priceInput) priceInput.addEventListener("input", updateLotPreview);
});
