import { cloneTemplate } from "./template.js";

const DISMISS_DELAY_MS = 4000;
const REGION_BY_KIND = { success: "status", progress: "status", error: "alert" };

let current = null;
let dismissTimer = 0;

export function showToast(message, { kind = "success", action } = {}) {
  removeCurrent();
  const toast = cloneTemplate("toast-template", { message });
  toast.dataset.kind = kind;
  if (action) {
    showAction(toast.querySelector(".toast__action"), action);
  }
  toast.querySelector(".toast__close").addEventListener("click", hideToast);
  document.querySelector(`[data-toast-region="${REGION_BY_KIND[kind]}"]`).append(toast);
  current = toast;
  if (kind === "success") {
    dismissAfterIdle(toast);
  }
  return toast;
}

export function hideToast() {
  const toast = current;
  if (!toast) {
    return;
  }
  current = null;
  clearTimeout(dismissTimer);
  toast.classList.add("toast--leaving");
  Promise.all(toast.getAnimations().map((animation) => animation.finished)).then(() => toast.remove());
}

function removeCurrent() {
  clearTimeout(dismissTimer);
  current?.remove();
  current = null;
}

function showAction(link, { label, href, newTab = false }) {
  link.querySelector('[data-slot="action"]').textContent = label;
  link.href = href;
  if (newTab) {
    link.target = "_blank";
    link.rel = "noopener";
  }
  link.hidden = false;
}

function dismissAfterIdle(toast) {
  const schedule = () => {
    clearTimeout(dismissTimer);
    dismissTimer = setTimeout(hideToast, DISMISS_DELAY_MS);
  };
  const pause = () => clearTimeout(dismissTimer);
  const resumeUnlessEngaged = () => {
    if (!toast.matches(":hover, :focus-within")) {
      schedule();
    }
  };
  toast.addEventListener("mouseenter", pause);
  toast.addEventListener("focusin", pause);
  toast.addEventListener("mouseleave", resumeUnlessEngaged);
  toast.addEventListener("focusout", resumeUnlessEngaged);
  schedule();
}
