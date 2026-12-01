export function setFieldError(control, message) {
  const error = document.getElementById(`${control.id}-error`);
  error.querySelector('[data-slot="error"]').textContent = message;
  error.hidden = !message;
  if (message) {
    control.setAttribute("aria-invalid", "true");
  } else {
    control.removeAttribute("aria-invalid");
  }
}

export function showFieldErrors(form, fields) {
  clearFieldErrors(form);
  const unmatched = [];
  for (const [name, messages] of Object.entries(fields)) {
    const control = form.elements.namedItem(name);
    if (control instanceof HTMLElement && control.id) {
      setFieldError(control, [messages].flat().join(" "));
    } else {
      unmatched.push(...[messages].flat());
    }
  }
  form.querySelector('[aria-invalid="true"]')?.focus();
  return unmatched;
}

export function clearFieldErrors(form) {
  for (const control of form.querySelectorAll('[aria-invalid="true"]')) {
    setFieldError(control, "");
  }
}
