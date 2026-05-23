document.addEventListener("DOMContentLoaded", () => {
  const toasts = document.querySelectorAll("[data-message-toast]");

  toasts.forEach((toast) => {
    const closeButton = toast.querySelector("[data-message-toast-close]");

    const closeToast = () => {
      toast.classList.remove("animate__fadeInDown");
      toast.classList.add("animate__fadeOutUp");

      toast.addEventListener(
        "animationend",
        () => {
          toast.remove();
        },
        { once: true }
      );
    };

    const closeTimer = window.setTimeout(closeToast, 3500);

    closeButton?.addEventListener("click", () => {
      window.clearTimeout(closeTimer);
      closeToast();
    });
  });
});
