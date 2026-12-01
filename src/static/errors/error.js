const hasPreviousPage = history.length > 1;

for (const button of document.querySelectorAll("[data-history-back]")) {
  button.hidden = !hasPreviousPage;
  button.addEventListener("click", () => history.back());
}
