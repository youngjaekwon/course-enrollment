export function cloneTemplate(id, slots = {}) {
  const element = document.getElementById(id).content.firstElementChild.cloneNode(true);
  for (const [name, value] of Object.entries(slots)) {
    for (const target of element.querySelectorAll(`[data-slot="${name}"]`)) {
      target.textContent = value;
    }
  }
  return element;
}
