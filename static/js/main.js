document.addEventListener("DOMContentLoaded", () => {
  // Prevent accidental duplicate POST form submissions
  document.querySelectorAll('form[method="post"], form[method="POST"]').forEach((form) => {
    form.addEventListener("submit", (evt) => {
      if (evt.defaultPrevented) return;
      if (form.dataset.submitting === "1") {
        evt.preventDefault();
        return;
      }
      form.dataset.submitting = "1";
    });
  });
  // Auto-dismiss non-error flash alerts smoothly after 5 seconds
  const alerts = document.querySelectorAll(".alert[data-autoclose='true']");
  alerts.forEach((el) => {
    setTimeout(() => {
      if (window.bootstrap && window.bootstrap.Alert) {
        const bsAlert = window.bootstrap.Alert.getOrCreateInstance(el);
        bsAlert.close();
      } else {
        el.remove();
      }
    }, 5200);
  });

  // Demo account autofill buttons on login page
  document.querySelectorAll("[data-demo-email]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const emailInput = document.getElementById("loginEmail");
      const passInput = document.getElementById("loginPassword");
      if (emailInput && passInput) {
        emailInput.value = btn.getAttribute("data-demo-email");
        passInput.value = btn.getAttribute("data-demo-password");
        emailInput.focus();
      }
    });
  });

  // Confirm destructive actions gracefully
  document.querySelectorAll("[data-confirm]").forEach((el) => {
    el.addEventListener("click", (evt) => {
      const msg = el.getAttribute("data-confirm");
      if (msg && !window.confirm(msg)) {
        evt.preventDefault();
      }
    });
  });
});
