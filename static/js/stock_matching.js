document.addEventListener("DOMContentLoaded", () => {
  const verifiedOnlyToggle = document.getElementById("verifiedOnlyFilter");
  const matchForm = document.getElementById("smartMatchForm");
  if (verifiedOnlyToggle && matchForm) {
    verifiedOnlyToggle.addEventListener("change", () => {
      matchForm.submit();
    });
  }

  // Toggle detailed 5-factor score breakdown panels
  document.querySelectorAll("[data-toggle-breakdown]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-breakdown");
      const panel = document.getElementById(targetId);
      if (panel) {
        panel.classList.toggle("d-none");
      }
    });
  });
});
