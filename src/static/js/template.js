export function cloneTemplate(id, slots = {}) {
  const element = document.getElementById(id).content.firstElementChild.cloneNode(true);
  for (const [name, value] of Object.entries(slots)) {
    for (const target of slotTargets(element, name)) {
      target.textContent = value;
    }
  }
  return element;
}

function slotTargets(element, name) {
  return element.dataset.slot === name ? [element] : element.querySelectorAll(`[data-slot="${name}"]`);
}
