document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("[data-auth-form]");

  if (!form) {
    return;
  }

  const actionInput = form.querySelector("[data-auth-action]");
  const indicator = document.querySelector("[data-auth-indicator]");
  const tabs = document.querySelectorAll("[data-auth-tab]");
  const registerFields = form.querySelectorAll("[data-register-only]");
  const registerRequiredInputs = form.querySelectorAll("[data-register-required]");
  const submitLabel = form.querySelector("[data-submit-label]");
  const submitText = form.querySelector("[data-submit-text]");
  const modeLabels = {
    login: "Entrar",
    register: "Registrar",
  };

  let currentMode = form.dataset.initialMode === "register" ? "register" : "login";

  const showField = (field, animate) => {
    field.hidden = false;

    if (!animate) {
      field.classList.remove("opacity-0", "-translate-y-1.5");
      field.classList.add("opacity-100", "translate-y-0");
      field.style.height = "auto";
      return;
    }

    field.classList.remove("opacity-0", "-translate-y-1.5");
    field.classList.add("opacity-100", "translate-y-0");
    field.style.height = "0px";
    field.offsetHeight;
    field.style.height = `${field.scrollHeight}px`;

    field.addEventListener("transitionend", () => {
      if (currentMode === "register") {
        field.style.height = "auto";
      }
    }, { once: true });
  };

  const hideField = (field, animate) => {
    if (!animate) {
      field.hidden = true;
      field.classList.remove("opacity-100", "translate-y-0");
      field.classList.add("opacity-0", "-translate-y-1.5");
      field.style.height = "0px";
      return;
    }

    field.style.height = `${field.scrollHeight}px`;
    field.offsetHeight;
    field.classList.remove("opacity-100", "translate-y-0");
    field.classList.add("opacity-0", "-translate-y-1.5");
    field.style.height = "0px";

    field.addEventListener("transitionend", () => {
      if (currentMode === "login") {
        field.hidden = true;
      }
    }, { once: true });
  };

  const setFieldState = (field, show, animate) => {
    if (show) {
      showField(field, animate);
      return;
    }

    hideField(field, animate);
  };

  const setSubmitLabel = (label, animate) => {
    if (!animate) {
      submitText.textContent = label;
      return;
    }

    submitText.classList.add("opacity-0", "translate-y-1");

    window.setTimeout(() => {
      submitText.textContent = label;
      submitText.classList.remove("translate-y-1");
      submitText.classList.add("-translate-y-1");

      requestAnimationFrame(() => {
        submitText.classList.remove("opacity-0", "-translate-y-1");
      });
    }, 140);
  };

  const setMode = (mode, animate = true) => {
    if (mode === currentMode && animate) {
      return;
    }

    currentMode = mode;
    const isRegister = mode === "register";

    indicator.classList.toggle("translate-x-full", isRegister);
    indicator.classList.toggle("translate-x-0", !isRegister);
    actionInput.value = mode;
    setSubmitLabel(modeLabels[mode], animate);

    tabs.forEach((tab) => {
      tab.setAttribute("aria-selected", String(tab.dataset.authTab === mode));
    });

    registerRequiredInputs.forEach((input) => {
      input.required = isRegister;
      input.disabled = !isRegister;
    });

    registerFields.forEach((field) => {
      setFieldState(field, isRegister, animate);
    });
  };

  const getToastContainer = () => document.querySelector("[data-message-toast-container]");

  const getToastClasses = (type) => {
    const classes = {
      error: {
        box: "border-red-600/80 bg-red-200/95 text-red-900 shadow-red-950/10",
        icon: "text-red-600/80",
        close: "text-red-600/80 hover:bg-red-300/50 hover:text-red-800",
        iconPath: '<path fill-rule="evenodd" d="M12 2.25c-5.385 0-9.75 4.365-9.75 9.75s4.365 9.75 9.75 9.75 9.75-4.365 9.75-9.75S17.385 2.25 12 2.25Zm-1.72 6.97a.75.75 0 1 0-1.06 1.06L10.94 12l-1.72 1.72a.75.75 0 1 0 1.06 1.06L12 13.06l1.72 1.72a.75.75 0 1 0 1.06-1.06L13.06 12l1.72-1.72a.75.75 0 1 0-1.06-1.06L12 10.94l-1.72-1.72Z" clip-rule="evenodd" />',
      },
      success: {
        box: "border-emerald-600/80 bg-emerald-200/95 text-emerald-900 shadow-emerald-950/10",
        icon: "text-emerald-600/80",
        close: "text-emerald-600/80 hover:bg-emerald-300/50 hover:text-emerald-800",
        iconPath: '<path fill-rule="evenodd" d="M2.25 12c0-5.385 4.365-9.75 9.75-9.75s9.75 4.365 9.75 9.75-4.365 9.75-9.75 9.75S2.25 17.385 2.25 12Zm13.36-1.814a.75.75 0 1 0-1.22-.872l-3.236 4.53L9.53 12.22a.75.75 0 0 0-1.06 1.06l2.25 2.25a.75.75 0 0 0 1.14-.094l3.75-5.25Z" clip-rule="evenodd" />',
      },
    };

    return classes[type] || classes.success;
  };

  const closeToast = (toast) => {
    toast.classList.remove("animate__fadeInDown");
    toast.classList.add("animate__fadeOutUp");
    toast.addEventListener("animationend", () => toast.remove(), { once: true });
  };

  const showToast = (message, type = "success") => {
    const container = getToastContainer();

    if (!container) {
      return;
    }

    const toastClasses = getToastClasses(type);
    const toast = document.createElement("div");
    toast.dataset.messageToast = "";
    toast.className = `
      pointer-events-auto animate__animated animate__fadeInDown animate__faster
      flex flex-row items-start gap-3 rounded-2xl border p-3 text-sm
      font-semibold leading-snug shadow-2xl backdrop-blur-md ${toastClasses.box}
    `;
    toast.setAttribute("role", type === "error" ? "alert" : "status");
    toast.innerHTML = `
      <span class="flex h-6 w-6 flex-shrink-0 items-center justify-center ${toastClasses.icon}" aria-hidden="true">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class="size-6">
          ${toastClasses.iconPath}
        </svg>
      </span>
      <p class="flex-1"></p>
      <button
        data-message-toast-close
        class="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-lg transition ${toastClasses.close}"
        type="button"
        aria-label="Fechar notificacao"
      >
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class="size-5" aria-hidden="true">
          <path fill-rule="evenodd" d="M5.47 5.47a.75.75 0 0 1 1.06 0L12 10.94l5.47-5.47a.75.75 0 1 1 1.06 1.06L13.06 12l5.47 5.47a.75.75 0 1 1-1.06 1.06L12 13.06l-5.47 5.47a.75.75 0 0 1-1.06-1.06L10.94 12 5.47 6.53a.75.75 0 0 1 0-1.06Z" clip-rule="evenodd" />
        </svg>
      </button>
    `;
    toast.querySelector("p").textContent = message;
    container.appendChild(toast);

    const closeTimer = window.setTimeout(() => closeToast(toast), 3500);
    toast.querySelector("[data-message-toast-close]")?.addEventListener("click", () => {
      window.clearTimeout(closeTimer);
      closeToast(toast);
    });
  };

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      setMode(tab.dataset.authTab);
    });
  });

  form.addEventListener("submit", async (event) => {
    if (actionInput.value !== "register") {
      return;
    }

    event.preventDefault();

    if (!form.reportValidity()) {
      return;
    }

    submitLabel.disabled = true;

    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: {
          "X-Requested-With": "XMLHttpRequest",
        },
      });
      const data = await response.json();

      showToast(data.message, data.type);

      if (data.success) {
        form.reset();
        setMode("login");
      }
    } catch {
      showToast("Nao foi possivel concluir o cadastro agora.", "error");
    } finally {
      submitLabel.disabled = false;
    }
  });

  setMode(currentMode, false);

  if (form.dataset.autoSwitchLogin === "true") {
    window.setTimeout(() => {
      setMode("login");
    }, 350);
  }
});
