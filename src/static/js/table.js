export function showEmpty(emptyState, message, retry = null) {
  emptyState.querySelector('[data-slot="empty"]').textContent = message;
  const retryButton = emptyState.querySelector("[data-retry]");
  retryButton.hidden = !retry;
  retryButton.onclick = retry;
  emptyState.hidden = false;
}
