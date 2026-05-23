document.addEventListener("DOMContentLoaded", () => {
  const toggles = document.querySelectorAll("[data-password-toggle-target]");

  toggles.forEach((toggle) => {
    const inputId = toggle.dataset.passwordToggleTarget;
    const input = document.getElementById(inputId);

    if (!input) {
      return;
    }

    const updateState = (isVisible) => {
      input.type = isVisible ? "text" : "password";
      toggle.setAttribute("aria-pressed", String(isVisible));
      toggle.setAttribute("aria-label", isVisible ? "Ocultar senha" : "Mostrar senha");
      toggle.classList.toggle("is-visible", isVisible);
    };

    toggle.addEventListener("click", () => {
      updateState(input.type === "password");
      input.focus();
    });
  });
});
