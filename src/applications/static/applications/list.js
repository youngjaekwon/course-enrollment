import { isAborted, request } from "../js/api.js";
import { renderPagination } from "../js/pagination.js";
import { fillForm, formToQuery, onQueryChange, readQuery, writeQuery } from "../js/query.js";
import { cloneTemplate } from "../js/template.js";
import { showToast } from "../js/toast.js";

const LIST_URL = "/api/admin/applications/";
const COUNTS_URL = "/api/admin/applications/status-counts/";
const BULK_STATUS_URL = "/api/admin/applications/bulk-status/";
const BULK_DELETE_URL = "/api/admin/applications/bulk-delete/";
const SHEETS_EXPORT_URL = "/api/admin/applications/export/";
const CSV_EXPORT_URL = "/api/admin/applications/export.csv";
const EXPORTS_PAGE_URL = "/manage/exports/";
const DEFAULT_PAGE_SIZE = 20;
const SKELETON_ROWS = 5;
const SEARCH_DELAY_MS = 400;
const EXPORT_POLL_MS = 2000;
const EXPORT_POLL_LIMIT = 60;
const PERIODS = [
  ["created_from", "created_to"],
  ["contact_date_from", "contact_date_to"],
];
const BADGE_CONDITIONS = [
  ["created_from", "created_to"],
  ["contact_date_from", "contact_date_to"],
  ["course"],
  ["search"],
];
const CREATED_PRESETS = {
  today: { days: 0 },
  week: { days: 7 },
  month: { months: 1 },
  quarter: { months: 3 },
};
const DEFAULT_SORT = ["created_at", "descending"];
const PERIOD_REQUIRED_MESSAGE = "내보내려면 접수일이나 연락 가능 날짜의 시작일과 끝을 함께 지정해 주세요.";
const EXPORT_LINK = { label: "내보내기 기록", href: EXPORTS_PAGE_URL };

const form = document.getElementById("application-filter");
const filterHome = document.querySelector("[data-filter-home]");
const sheet = document.getElementById("application-filter-sheet");
const sheetSlot = sheet.querySelector("[data-filter-sheet-slot]");
const table = document.querySelector("[data-table]");
const pagination = document.querySelector("[data-pagination]");
const emptyState = document.querySelector("[data-empty]");
const selectPage = table.querySelector("[data-select-page]");
const selection = document.querySelector("[data-selection]");

let loadedQuery = null;
let retryLoad = null;
let searchTimer = 0;

function slots(name) {
  return document.querySelectorAll(`[data-slot="${name}"]`);
}

function setSlots(name, value) {
  for (const target of slots(name)) {
    target.textContent = value;
  }
}

function dateTime(value) {
  return value ? `${value.slice(0, 10)} ${value.slice(11, 16)}` : "";
}

function sentAt(sent, failed) {
  if (failed) {
    return `${dateTime(failed)} 받는 주소 거절`;
  }
  return sent ? `${dateTime(sent)} 발송` : "발송 전";
}

function address(application) {
  const detail = application.address_detail ? `, ${application.address_detail}` : "";
  return `(${application.postal_code}) ${application.address}${detail}`;
}

function isoDate(date) {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

function presetRange(name) {
  const preset = CREATED_PRESETS[name];
  if (!preset) {
    return ["", ""];
  }
  const today = new Date();
  const start = new Date(today);
  start.setDate(start.getDate() - (preset.days ?? 0));
  start.setMonth(start.getMonth() - (preset.months ?? 0));
  return [isoDate(start), isoDate(today)];
}

function hasPeriod(query) {
  return PERIODS.some((names) => names.every((name) => query.get(name)));
}

function sortOf(query) {
  const ordering = query.get("ordering");
  if (!ordering) {
    return DEFAULT_SORT;
  }
  return ordering.startsWith("-") ? [ordering.slice(1), "descending"] : [ordering, "ascending"];
}

function itemOf(element) {
  return element.closest(".application-list__item");
}

function detailUrl(item) {
  return `${LIST_URL}${item.dataset.publicId}/`;
}

function rowItems() {
  return [...table.querySelectorAll(".application-list__item:not(.application-list__item--skeleton)")];
}

function setState(element, name, on) {
  if (on) {
    element.setAttribute(name, "true");
  } else {
    element.removeAttribute(name);
  }
}

function setBusy(control, busy) {
  control.disabled = busy;
  setState(control, "aria-busy", busy);
  if (!busy && document.activeElement === document.body) {
    control.focus();
  }
}

function syncControls(query) {
  fillForm(form, query);
  const status = query.get("status") ?? "";
  for (const button of document.querySelectorAll("[data-status]")) {
    setState(button, "aria-current", button.dataset.status === status);
  }
  const created = [query.get("created_from") ?? "", query.get("created_to") ?? ""].join();
  for (const button of form.querySelectorAll("[data-created-preset]")) {
    button.setAttribute("aria-pressed", String(presetRange(button.dataset.createdPreset).join() === created));
  }
  const badge = document.querySelector("[data-filter-count]");
  const active = BADGE_CONDITIONS.filter((names) => names.some((name) => query.get(name))).length;
  badge.textContent = active;
  badge.hidden = active === 0;
  const [column, direction] = sortOf(query);
  for (const header of table.querySelectorAll("[data-sort-column]")) {
    if (header.dataset.sortColumn === column) {
      header.setAttribute("aria-sort", direction);
    } else {
      header.removeAttribute("aria-sort");
    }
  }
  for (const link of document.querySelectorAll('[data-export="csv"]')) {
    link.href = `${CSV_EXPORT_URL}?${query}`;
  }
}

function showLoading() {
  setState(table, "aria-busy", true);
  replaceRows(Array.from({ length: SKELETON_ROWS }, () => cloneTemplate("application-skeleton")));
  emptyState.hidden = true;
  document.querySelector("[data-loading]").hidden = false;
  document.querySelector("[data-loaded]").hidden = true;
  setExportable(false);
}

function showLoaded() {
  table.removeAttribute("aria-busy");
  document.querySelector("[data-loading]").hidden = true;
}

function setExportable(exportable) {
  for (const control of document.querySelectorAll("[data-export]")) {
    setState(control, "aria-disabled", !exportable);
  }
}

function replaceRows(items) {
  for (const item of table.querySelectorAll(".application-list__item")) {
    item.remove();
  }
  table.append(...items);
  updateSelection();
}

function rowFor(application) {
  const item = cloneTemplate("application-row", {
    created: dateTime(application.created_at),
    name: application.name,
    phone: application.phone,
    email: application.email,
    course: application.course_title,
    contact: application.contact_date,
    address: address(application),
    agreed: dateTime(application.agreed_at),
    confirmation: sentAt(application.confirmation_sent_at, application.confirmation_failed_at),
    reminder: sentAt(application.reminder_sent_at, application.reminder_failed_at),
    "memo-status": memoSavedLabel(application.admin_memo_updated_at),
  });
  const { name, public_id: publicId } = application;
  item.dataset.publicId = publicId;
  item.dataset.name = name;
  item.querySelector("[data-select-row]").setAttribute("aria-label", `${name} 선택`);
  item.querySelector(".application-list__memo-icon").toggleAttribute("hidden", !application.admin_memo);
  for (const link of item.querySelectorAll(".application-list__tel")) {
    if (application.phone) {
      link.href = `tel:${application.phone}`;
    }
  }
  item.querySelector("[data-tel]").setAttribute("aria-label", `${name}에게 전화 걸기 ${application.phone}`);
  const status = item.querySelector("[data-row-status]");
  status.value = application.status;
  status.dataset.saved = application.status;
  status.setAttribute("aria-label", `${name} 상태`);
  const detail = item.querySelector(".application-list__detail");
  detail.id = `application-${publicId}`;
  const toggle = item.querySelector("[data-row-toggle]");
  toggle.setAttribute("aria-controls", detail.id);
  toggle.setAttribute("aria-label", `${name} 상세 보기`);
  const memo = item.querySelector("[data-memo]");
  memo.id = `application-${publicId}-memo`;
  memo.value = application.admin_memo;
  item.querySelector("[data-memo-label]").htmlFor = memo.id;
  return item;
}

function memoSavedLabel(value) {
  return value ? `마지막 저장 ${dateTime(value)}` : "";
}

function renderCounts(counts) {
  for (const target of document.querySelectorAll("[data-count]")) {
    target.textContent = counts[target.dataset.count];
  }
}

function resultCount(counts, query) {
  return counts[query.get("status") || "total"];
}

function pageSizeOf(query) {
  return Number(query.get("page_size")) || DEFAULT_PAGE_SIZE;
}

function pageCountOf(count, query) {
  return Math.max(Math.ceil(count / pageSizeOf(query)), 1);
}

function renderSummary(count, page, query) {
  setSlots("total", count);
  const pageSize = pageSizeOf(query);
  const first = (page - 1) * pageSize + 1;
  const last = Math.min(page * pageSize, count);
  setSlots("range", count ? `(${first}–${last})` : "");
  document.querySelector("[data-loaded]").hidden = false;
}

function renderPages(count, page, query) {
  renderPagination(pagination, {
    page,
    pageCount: pageCountOf(count, query),
    hrefFor: (number) => `?${withPage(query, number)}`,
  });
}

function withPage(query, number) {
  const next = new URLSearchParams(query);
  if (number > 1) {
    next.set("page", number);
  } else {
    next.delete("page");
  }
  return next;
}

function showEmpty(message, retry = null) {
  setSlots("empty", message);
  retryLoad = retry;
  emptyState.querySelector("[data-retry]").hidden = !retry;
  emptyState.hidden = false;
}

async function fetchList(query, counting) {
  try {
    return [query, await request(`${LIST_URL}?${query}`, { key: "applications", handlesNotFound: true })];
  } catch (error) {
    if (error.status !== 404 || !query.has("page")) {
      throw error;
    }
    const lastPage = withPage(query, pageCountOf(resultCount(await counting, query), query));
    return [lastPage, await request(`${LIST_URL}?${lastPage}`, { key: "applications" })];
  }
}

async function load(query, { replace = true } = {}) {
  loadedQuery = null;
  showLoading();
  const counting = request(`${COUNTS_URL}?${query}`, { key: "application-counts" });
  try {
    const [[shown, list], counts] = await Promise.all([fetchList(query, counting), counting]);
    if (shown.toString() !== readQuery().toString()) {
      writeQuery(shown, { replace });
    }
    const page = Number(shown.get("page")) || 1;
    replaceRows(list.results.map(rowFor));
    renderCounts(counts);
    renderSummary(list.count, page, shown);
    renderPages(list.count, page, shown);
    if (!list.count) {
      showEmpty("조건에 맞는 신청이 없습니다.");
    }
    loadedQuery = shown.toString();
    showLoaded();
    setExportable(true);
  } catch (error) {
    if (isAborted(error)) {
      return;
    }
    showLoadError(error, () => load(query, { replace }));
  }
}

function showLoadError(error, retry) {
  replaceRows([]);
  pagination.hidden = true;
  showLoaded();
  if (error.kind === "invalid") {
    const messages = Object.values(error.fields).flat().join(" ");
    showToast(`조건을 확인해 주세요. ${messages}`, { kind: "error" });
    showEmpty("조건을 확인해 주세요.");
    return;
  }
  showEmpty("목록을 불러오지 못했습니다.", retry);
}

function go(query, { replace = false } = {}) {
  if (query.toString() === loadedQuery) {
    return;
  }
  syncControls(query);
  load(query, { replace });
}

function applyFilters({ replace = false } = {}) {
  clearTimeout(searchTimer);
  go(formToQuery(form), { replace });
}

async function refreshCounts() {
  const query = readQuery();
  try {
    const counts = await request(`${COUNTS_URL}?${query}`, { key: "application-count-refresh" });
    if (query.toString() === loadedQuery) {
      renderCounts(counts);
      setSlots("total", resultCount(counts, query));
    }
  } catch {
    return;
  }
}

function toggleDetail(item) {
  const toggle = item.querySelector("[data-row-toggle]");
  const expanded = toggle.getAttribute("aria-expanded") !== "true";
  toggle.setAttribute("aria-expanded", String(expanded));
  toggle.textContent = expanded ? "접기" : "상세";
  toggle.setAttribute("aria-label", `${item.dataset.name} 상세 ${expanded ? "접기" : "보기"}`);
  item.querySelector(".application-list__detail").hidden = !expanded;
}

async function changeStatus(item, select) {
  const control = select.closest(".application-list__status-control");
  control.removeAttribute("data-saved");
  setBusy(select, true);
  try {
    const application = await request(detailUrl(item), { method: "PATCH", body: { status: select.value } });
    select.dataset.saved = application.status;
    control.setAttribute("data-saved", "");
    refreshCounts();
  } catch (error) {
    select.value = select.dataset.saved;
    if (error.kind === "invalid") {
      showToast(`${item.dataset.name}님의 상태를 바꾸지 못했습니다.`, { kind: "error" });
    }
  } finally {
    setBusy(select, false);
  }
}

async function saveMemo(item) {
  const button = item.querySelector("[data-memo-save]");
  const status = item.querySelector("[data-memo-status]");
  const memo = item.querySelector("[data-memo]");
  status.removeAttribute("data-saved");
  setBusy(button, true);
  try {
    const application = await request(detailUrl(item), { method: "PATCH", body: { admin_memo: memo.value } });
    status.querySelector('[data-slot="memo-status"]').textContent = "저장했습니다";
    status.setAttribute("data-saved", "");
    item.querySelector(".application-list__memo-icon").toggleAttribute("hidden", !application.admin_memo);
  } catch (error) {
    if (error.kind === "invalid") {
      showToast("메모를 저장하지 못했습니다. 입력한 내용은 그대로 두었습니다.", { kind: "error" });
    }
  } finally {
    setBusy(button, false);
  }
}

function askDelete(item, asking) {
  item.querySelector("[data-delete-ask]").hidden = asking;
  item.querySelector("[data-delete-confirm]").hidden = !asking;
  item.querySelector(asking ? "[data-delete-cancel]" : "[data-delete-ask]").focus();
}

async function deleteApplication(item) {
  const button = item.querySelector("[data-delete]");
  setBusy(button, true);
  try {
    await request(detailUrl(item), { method: "DELETE" });
    const rows = rowItems();
    const neighbour = rows[rows.indexOf(item) + 1] ?? rows[rows.indexOf(item) - 1];
    item.remove();
    showToast(`${item.dataset.name}님의 신청을 삭제했습니다.`);
    if (neighbour) {
      focusRow(neighbour);
      updateSelection();
      refreshCounts();
    } else {
      reloadRows();
    }
  } catch {
    setBusy(button, false);
  }
}

function focusRow(item) {
  const target = item?.querySelector("[data-row-toggle]") ?? emptyState.querySelector("button:not([hidden])");
  target?.focus();
}

async function reloadRows() {
  await load(readQuery());
  focusRow(rowItems()[0]);
}

function selectedItems() {
  return rowItems().filter((item) => item.querySelector("[data-select-row]").checked);
}

function updateSelection({ confirming = false } = {}) {
  const items = rowItems();
  const count = selectedItems().length;
  setSlots("selected", count);
  selection.querySelector("[data-selection-empty]").hidden = count > 0;
  selection.querySelector("[data-selection-actions]").hidden = count === 0 || confirming;
  selection.querySelector("[data-selection-confirm]").hidden = count === 0 || !confirming;
  selectPage.checked = count > 0 && count === items.length;
  selectPage.indeterminate = count > 0 && count < items.length;
}

async function bulkChangeStatus(button) {
  const items = selectedItems();
  const target = selection.querySelector("[data-bulk-status]");
  setBusy(button, true);
  try {
    await request(BULK_STATUS_URL, {
      method: "POST",
      body: { public_ids: items.map((item) => item.dataset.publicId), status: target.value },
    });
    showToast(`${items.length}건을 ${target.selectedOptions[0].textContent} 바꿨습니다.`);
    reloadRows();
  } catch (error) {
    if (error.kind === "invalid") {
      showToast("상태를 바꾸지 못했습니다. 목록을 새로 고친 뒤 다시 시도해 주세요.", { kind: "error" });
    }
  } finally {
    setBusy(button, false);
  }
}

async function bulkDelete(button) {
  const items = selectedItems();
  setBusy(button, true);
  try {
    await request(BULK_DELETE_URL, {
      method: "POST",
      body: { public_ids: items.map((item) => item.dataset.publicId) },
    });
    showToast(`${items.length}건을 삭제했습니다.`);
    reloadRows();
  } catch (error) {
    if (error.kind === "invalid") {
      showToast("삭제하지 못했습니다. 목록을 새로 고친 뒤 다시 시도해 주세요.", { kind: "error" });
    }
    updateSelection();
  } finally {
    setBusy(button, false);
  }
}

function delay(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

async function exportToSheets(button) {
  const query = readQuery();
  if (!hasPeriod(query)) {
    showToast(PERIOD_REQUIRED_MESSAGE, { kind: "error" });
    return;
  }
  setBusy(button, true);
  try {
    let record = await request(`${SHEETS_EXPORT_URL}?${query}`, { method: "POST" });
    showToast("Google Sheets로 내보내는 중입니다.", { kind: "progress" });
    for (let attempt = 0; record.status === "QUEUED" && attempt < EXPORT_POLL_LIMIT; attempt += 1) {
      await delay(EXPORT_POLL_MS);
      record = await request(`${SHEETS_EXPORT_URL}${record.public_id}/`);
    }
    notifyExport(record);
  } catch (error) {
    if (error.kind === "invalid") {
      showToast(PERIOD_REQUIRED_MESSAGE, { kind: "error" });
    } else if (error.status === 404) {
      showToast("Google Sheets 연동이 설정되지 않아 내보낼 수 없습니다. CSV 다운로드를 이용해 주세요.", {
        kind: "error",
      });
    }
  } finally {
    setBusy(button, false);
  }
}

function notifyExport(record) {
  if (record.status === "SUCCEEDED") {
    showToast(`Google Sheets로 ${record.application_count}건을 내보냈습니다.`, {
      action: { label: "시트 열기", href: record.worksheet_url, newTab: true },
    });
  } else if (record.status === "FAILED") {
    showToast("Google Sheets로 내보내지 못했습니다. 내보내기 기록에서 사유를 확인해 주세요.", {
      kind: "error",
      action: EXPORT_LINK,
    });
  } else {
    showToast("내보내기가 아직 끝나지 않았습니다. 내보내기 기록에서 결과를 확인해 주세요.", { action: EXPORT_LINK });
  }
}

function resetFilters() {
  for (const control of form.querySelectorAll("[name]")) {
    control.value = "";
  }
  applyFilters();
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  applyFilters();
});

document.addEventListener("change", (event) => {
  if (event.target.form === form) {
    applyFilters();
  }
});

form.addEventListener("input", (event) => {
  if (event.target.name === "search") {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => applyFilters({ replace: true }), SEARCH_DELAY_MS);
  }
});

document.addEventListener("click", (event) => {
  const target = event.target;
  if (target.closest('[data-dialog-open="application-filter-sheet"]')) {
    sheetSlot.append(form);
    return;
  }
  const statusButton = target.closest("[data-status]");
  if (statusButton) {
    form.elements.namedItem("status").value = statusButton.dataset.status;
    applyFilters();
    return;
  }
  const preset = target.closest("[data-created-preset]");
  if (preset) {
    const [from, to] = presetRange(preset.dataset.createdPreset);
    form.elements.namedItem("created_from").value = from;
    form.elements.namedItem("created_to").value = to;
    applyFilters();
    return;
  }
  if (target.closest("[data-filter-reset]")) {
    resetFilters();
    return;
  }
  if (target.closest("[data-retry]")) {
    retryLoad();
    return;
  }
  const exportControl = target.closest("[data-export]");
  if (exportControl) {
    handleExportClick(event, exportControl);
    return;
  }
  const pageLink = target.closest("[data-pagination] a");
  if (pageLink) {
    event.preventDefault();
    go(new URLSearchParams(new URL(pageLink.href).search));
    table.scrollIntoView({ block: "start" });
  }
});

function handleExportClick(event, control) {
  if (control.getAttribute("aria-disabled") === "true") {
    event.preventDefault();
    return;
  }
  if (control.dataset.export === "sheets") {
    exportToSheets(control);
  } else if (!hasPeriod(readQuery())) {
    event.preventDefault();
    showToast(PERIOD_REQUIRED_MESSAGE, { kind: "error" });
  }
}

sheet.addEventListener("close", () => filterHome.append(form));

table.addEventListener("change", (event) => {
  const target = event.target;
  if (target === selectPage) {
    for (const item of rowItems()) {
      item.querySelector("[data-select-row]").checked = selectPage.checked;
    }
    updateSelection();
  } else if (target.matches("[data-select-row]")) {
    updateSelection();
  } else if (target.matches("[data-row-status]")) {
    changeStatus(itemOf(target), target);
  }
});

table.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  const item = button && itemOf(button);
  if (!item) {
    return;
  }
  if (button.matches("[data-row-toggle]")) {
    toggleDetail(item);
  } else if (button.matches("[data-memo-save]")) {
    saveMemo(item);
  } else if (button.matches("[data-delete-ask]")) {
    askDelete(item, true);
  } else if (button.matches("[data-delete-cancel]")) {
    askDelete(item, false);
  } else if (button.matches("[data-delete]")) {
    deleteApplication(item);
  }
});

selection.addEventListener("click", (event) => {
  const button = event.target.closest("[data-bulk]");
  if (!button) {
    return;
  }
  const action = button.dataset.bulk;
  if (action === "status") {
    bulkChangeStatus(button);
  } else if (action === "ask-delete" || action === "cancel-delete") {
    updateSelection({ confirming: action === "ask-delete" });
    selection
      .querySelector(action === "ask-delete" ? '[data-bulk="cancel-delete"]' : '[data-bulk="ask-delete"]')
      .focus();
  } else if (action === "delete") {
    bulkDelete(button);
  }
});

onQueryChange((query) => {
  syncControls(query);
  load(query);
});

const initialQuery = readQuery();
syncControls(initialQuery);
load(initialQuery);
