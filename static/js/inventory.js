document.addEventListener("DOMContentLoaded", () => {
  const publishToggle = document.getElementById("publishNowCheck");
  const publishFields = document.getElementById("publishNowFields");
  if (publishToggle && publishFields) {
    const syncVisibility = () => {
      publishFields.classList.toggle("d-none", !publishToggle.checked);
      const priceInput = publishFields.querySelector("input[name='expected_price']");
      if (priceInput) priceInput.required = publishToggle.checked;
    };
    publishToggle.addEventListener("change", syncVisibility);
    syncVisibility();
  }

  const deltaInput = document.getElementById("quantityChangeInput");
  const modeSelect = document.getElementById("adjustmentMode");
  const previewAvail = document.getElementById("previewAvailableQty");
  if (deltaInput && modeSelect && previewAvail) {
    const baseAvail = parseInt(previewAvail.getAttribute("data-base-avail") || "0", 10);
    const updatePreview = () => {
      const val = parseInt(deltaInput.value || "0", 10) || 0;
      const delta = modeSelect.value === "remove" ? -Math.abs(val) : Math.abs(val);
      const nextVal = Math.max(0, baseAvail + delta);
      previewAvail.textContent = nextVal;
    };
    deltaInput.addEventListener("input", updatePreview);
    modeSelect.addEventListener("change", updatePreview);
  }
});
