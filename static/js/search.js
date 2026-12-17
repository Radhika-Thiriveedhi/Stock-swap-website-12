document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-quick-query]").forEach((chip) => {
    chip.addEventListener("click", () => {
      const form = chip.closest("form") || document.getElementById("smartMatchForm");
      if (!form) return;
      const qField = form.querySelector("input[name='q']");
      const qtyField = form.querySelector("input[name='quantity']");
      const locField = form.querySelector("input[name='location']");
      if (qField) qField.value = chip.getAttribute("data-quick-query") || "";
      if (qtyField && chip.getAttribute("data-quick-qty")) {
        qtyField.value = chip.getAttribute("data-quick-qty");
      }
      if (locField && chip.getAttribute("data-quick-loc")) {
        locField.value = chip.getAttribute("data-quick-loc");
      }
      if (typeof form.requestSubmit === "function") { form.requestSubmit(); } else { form.submit(); }
    });
  });
});
