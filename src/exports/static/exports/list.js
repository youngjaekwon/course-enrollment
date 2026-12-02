import { isAborted, request } from "../js/api.js";
import { numericDateTime } from "../js/date.js";
import { onPageLinkClick, renderPagination, withPage } from "../js/pagination.js";
import { onQueryChange, readQuery, writeQuery } from "../js/query.js";
import { showEmpty } from "../js/table.js";
import { cloneTemplate } from "../js/template.js";

const HISTORY_URL = "/api/admin/applications/export/history/";

const statusLabels = JSON.parse(document.getElementById("export-status-labels").textContent);
const table = document.querySelector("[data-table]");
const rows = table.querySelector("[data-rows]");
const pagination = document.querySelector("[data-pagination]");
const emptyState = document.querySelector("[data-empty]");
const loading = document.querySelector("[data-loading]");
const loaded = document.querySelector("[data-loaded]");
const pageSize = Number(table.dataset.pageSize);
const skeletonRows = rows.children.length;

function pageCountOf(count) {
  return Math.max(Math.ceil(count / pageSize), 1);
}

function rowFor(record) {
  const row = cloneTemplate("export-row", {
    created: numericDateTime(record.created_at),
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

async function fetchPage(query) {
  try {
    return [query, await request(`${HISTORY_URL}?${query}`, { key: "exports", handlesNotFound: true })];
  } catch (error) {
    if (error.status !== 404 || !query.has("page")) {
      throw error;
    }
    const firstPage = await request(`${HISTORY_URL}?${withPage(query, 1)}`, { key: "exports" });
    const lastPage = withPage(query, pageCountOf(firstPage.count));
    return [
      lastPage,
      lastPage.has("page") ? await request(`${HISTORY_URL}?${lastPage}`, { key: "exports" }) : firstPage,
    ];
  }
}

async function load(query, { replace = true } = {}) {
  setLoading(true);
  emptyState.hidden = true;
  rows.replaceChildren(...Array.from({ length: skeletonRows }, () => cloneTemplate("export-skeleton")));
  try {
    const [shown, page] = await fetchPage(query);
    rows.replaceChildren(...page.results.map(rowFor));
    loaded.querySelector('[data-slot="total"]').textContent = page.count;
    loaded.hidden = false;
    if (shown.toString() !== readQuery().toString()) {
      writeQuery(shown, { replace });
    }
    renderPagination(pagination, {
      page: Number(shown.get("page")) || 1,
      pageCount: pageCountOf(page.count),
      hrefFor: (number) => `?${withPage(shown, number)}`,
    });
    if (!page.count) {
      showEmpty(emptyState, "아직 내보낸 기록이 없습니다.");
    }
    setLoading(false);
  } catch (error) {
    if (isAborted(error)) {
      return;
    }
    rows.replaceChildren();
    pagination.hidden = true;
    setLoading(false);
    showEmpty(emptyState, "기록을 불러오지 못했습니다.", () => load(query, { replace }));
  }
}

onPageLinkClick(pagination, (query) => {
  load(query, { replace: false });
  table.scrollIntoView({ block: "start" });
});

onQueryChange(load);
load(readQuery());
