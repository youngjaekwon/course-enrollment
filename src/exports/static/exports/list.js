import { isAborted, request } from "../js/api.js";
import { renderPagination } from "../js/pagination.js";
import { onQueryChange, readQuery, writeQuery } from "../js/query.js";
import { cloneTemplate } from "../js/template.js";

const HISTORY_URL = "/api/admin/applications/export/history/";
const PAGE_SIZE = 20;
const SKELETON_ROWS = 5;

const statusLabels = JSON.parse(document.getElementById("export-status-labels").textContent);
const table = document.querySelector("[data-table]");
const rows = table.querySelector("[data-rows]");
const pagination = document.querySelector("[data-pagination]");
const emptyState = document.querySelector("[data-empty]");
const loading = document.querySelector("[data-loading]");
const loaded = document.querySelector("[data-loaded]");
const retry = emptyState.querySelector("[data-retry]");

let retryLoad = null;

function dateTime(value) {
  return `${value.slice(0, 10)} ${value.slice(11, 16)}`;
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

function rowFor(record) {
  const row = cloneTemplate("export-row", {
    created: dateTime(record.created_at),
    status: statusLabels[record.status],
    count: record.application_count,
    sheet: record.worksheet_title || "시트 열기",
    error: record.error,
  });
  row.querySelector('[data-slot="status"]').dataset.status = record.status;
  if (record.worksheet_url) {
    const link = row.querySelector("[data-sheet-link]");
    link.href = record.worksheet_url;
    link.hidden = false;
  }
  return row;
}

function setLoading(busy) {
  if (busy) {
    table.setAttribute("aria-busy", "true");
  } else {
    table.removeAttribute("aria-busy");
  }
  loading.hidden = !busy;
  if (busy) {
    loaded.hidden = true;
  }
}

function showEmpty(message, retryWith = null) {
  emptyState.querySelector('[data-slot="empty"]').textContent = message;
  retryLoad = retryWith;
  retry.hidden = !retryWith;
  emptyState.hidden = false;
}

async function load(query, { replace = true } = {}) {
  setLoading(true);
  emptyState.hidden = true;
  rows.replaceChildren(...Array.from({ length: SKELETON_ROWS }, () => cloneTemplate("export-skeleton")));
  try {
    const page = await request(`${HISTORY_URL}?${query}`, { key: "exports", handlesNotFound: true });
    rows.replaceChildren(...page.results.map(rowFor));
    loaded.querySelector('[data-slot="total"]').textContent = page.count;
    loaded.hidden = false;
    if (query.toString() !== readQuery().toString()) {
      writeQuery(query, { replace });
    }
    renderPagination(pagination, {
      page: Number(query.get("page")) || 1,
      pageCount: Math.max(Math.ceil(page.count / PAGE_SIZE), 1),
      hrefFor: (number) => `?${withPage(query, number)}`,
    });
    if (!page.count) {
      showEmpty("아직 내보낸 기록이 없습니다.");
    }
    setLoading(false);
  } catch (error) {
    if (isAborted(error)) {
      return;
    }
    if (error.status === 404 && query.has("page")) {
      load(withPage(query, 1), { replace });
      return;
    }
    rows.replaceChildren();
    pagination.hidden = true;
    setLoading(false);
    showEmpty("기록을 불러오지 못했습니다.", () => load(query, { replace }));
  }
}

pagination.addEventListener("click", (event) => {
  const link = event.target.closest("a");
  if (!link) {
    return;
  }
  event.preventDefault();
  load(new URLSearchParams(new URL(link.href).search), { replace: false });
  table.scrollIntoView({ block: "start" });
});

retry.addEventListener("click", () => retryLoad());

onQueryChange(load);
load(readQuery());
