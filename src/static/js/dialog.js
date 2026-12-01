const toastRegion = document.querySelector(".toast-region");

document.addEventListener("click", (event) => {
  const opener = event.target.closest("[data-dialog-open]");
  if (opener) {
    const dialog = document.getElementById(opener.dataset.dialogOpen);
    dialog.showModal();
    keepToastsAbove(dialog);
  }
});

function keepToastsAbove(dialog) {
  dialog.append(toastRegion);
  dialog.addEventListener("close", () => document.body.append(toastRegion), { once: true });
}
