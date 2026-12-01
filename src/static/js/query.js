const BUTTON_TYPES = new Set(["submit", "button", "reset"]);

export function readQuery() {
  return new URLSearchParams(location.search);
}

export function formToQuery(form) {
  const query = new URLSearchParams();
  for (const [name, value] of new FormData(form)) {
    if (value !== "") {
      query.append(name, value);
    }
  }
  return query;
}

export function fillForm(form, query) {
  for (const control of form.elements) {
    if (!control.name || BUTTON_TYPES.has(control.type)) {
      continue;
    }
    const values = query.getAll(control.name);
    if (control.type === "checkbox" || control.type === "radio") {
      control.checked = values.includes(control.value);
    } else if (control instanceof HTMLSelectElement && control.multiple) {
      for (const option of control.options) {
        option.selected = values.includes(option.value);
      }
    } else if ("value" in control) {
      control.value = values[0] ?? "";
    }
  }
}

export function writeQuery(query, { replace = false } = {}) {
  const url = query.size ? `?${query}` : location.pathname;
  if (replace) {
    history.replaceState(null, "", url);
  } else {
    history.pushState(null, "", url);
  }
}

export function onQueryChange(callback) {
  addEventListener("popstate", () => callback(readQuery()));
}
