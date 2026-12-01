import { isAborted, request } from "../js/api.js";
import { renderPagination } from "../js/pagination.js";
import { fillForm, formToQuery, onQueryChange, readQuery, writeQuery } from "../js/query.js";
import { cloneTemplate } from "../js/template.js";
import { showToast } from "../js/toast.js";

const LIST_API = "/api/courses/";
const FACETS_API = "/api/course-facets/";
const SEARCH_DELAY_MS = 400;
const SKELETON_ROWS = 4;
const KEPT_PARAMS = ["ordering", "page_size"];
const CONDITION_PARAMS = ["search", "category", "level", "delivery_mode", "closing_soon"];
const WEEKDAYS = "일월화수목금토";
const SEOUL_YEAR = Number(
  new Intl.DateTimeFormat("en", { timeZone: "Asia/Seoul", year: "numeric" }).format(new Date()),
);

const results = document.querySelector("[data-results]");
const list = document.querySelector("[data-course-list]");
const filters = document.getElementById("course-filters");
const withinSearch = filters.querySelector("[data-within-search]");
const headerSearch = document.querySelector(".site-header__search");
const headerSearchInput = headerSearch.elements.namedItem("search");
const sheet = document.getElementById("course-filter-sheet");
const sheetForm = sheet.querySelector("[data-sheet-form]");
const orderingLinks = [...document.querySelectorAll("[data-ordering]")];
const orderingSelect = document.querySelector("[data-ordering-select]");
const pageSizeSelect = document.querySelector("[data-page-size]");
const defaultPageSize = pageSizeSelect.options[0].value;
const pagination = document.querySelector("[data-pagination]");
const more = document.querySelector("[data-more]");
const conditions = document.querySelector("[data-conditions]");
const conditionChips = document.querySelector("[data-condition-chips]");
const categoryTabs = [...document.querySelectorAll(".tabs--category .tabs__item")];

let query = readQuery();
let shownRows = [...list.children];
let shownCount = Number(document.querySelector("[data-total]").textContent);
let nextPageUrl = more.dataset.next ?? null;
let searchTimer = 0;

function withParams(base, changes) {
  const next = new URLSearchParams(base);
  for (const [name, value] of Object.entries(changes)) {
    if (value === null || value === "") {
      next.delete(name);
    } else {
      next.set(name, value);
    }
  }
  return next;
}

function queryFrom(form) {
  const next = formToQuery(form);
  const search = [headerSearchInput.value, withinSearch.value]
    .map((terms) => terms.trim())
    .filter(Boolean)
    .join(" ");
  if (search) {
    next.set("search", search);
  }
  for (const name of KEPT_PARAMS) {
    if (query.has(name)) {
      next.set(name, query.get(name));
    }
  }
  return next;
}

function relativeUrl(url) {
  if (!url) {
    return null;
  }
  const { pathname, search } = new URL(url, location.href);
  return pathname + search;
}

function koreanDate(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  const weekday = WEEKDAYS[new Date(Date.UTC(year, month - 1, day)).getUTCDay()];
  const monthDay = `${month}월 ${day}일(${weekday})`;
  return year === SEOUL_YEAR ? monthDay : `${year}년 ${monthDay}`;
}

function thumbnailImage(src) {
  const image = document.createElement("img");
  Object.assign(image, { className: "thumbnail", src, width: 320, height: 180, alt: "", loading: "lazy" });
  return image;
}

function courseRow(course, number) {
  const row = cloneTemplate("course-row", {
    number: `${number}.`,
    title: course.title,
    meta: [course.level_label, course.duration_label, `${course.curriculum_count}개 과정`]
      .filter(Boolean)
      .join(" | "),
    summary: course.summary,
    deadline: koreanDate(course.recruitment_deadline),
    d_day: course.days_until_deadline ? `D-${course.days_until_deadline}` : "D-day",
    category: course.category?.name ?? "",
    delivery_mode: course.delivery_mode_label,
  });
  const detailUrl = `/courses/${encodeURIComponent(course.slug)}/`;
  for (const link of row.querySelectorAll("[data-detail-link]")) {
    link.href = detailUrl;
  }
  row.querySelector("[data-apply-link]").href = `${detailUrl}apply/`;
  for (const tag of row.querySelectorAll(".tag[data-slot]")) {
    tag.hidden = !tag.textContent;
  }
  row.querySelector("[data-closing-soon]").hidden = !course.is_closing_soon;
  if (course.image) {
    row.querySelector(".thumbnail").replaceWith(thumbnailImage(course.image));
  }
  return row;
}

function conditionChip(name, value, label) {
  const chip = cloneTemplate("course-condition", { label });
  const remove = chip.querySelector("[data-remove-name]");
  Object.assign(remove.dataset, { removeName: name, removeValue: value });
  remove.setAttribute("aria-label", `${label} 조건 지우기`);
  return chip;
}

function renderConditionChips() {
  const search = query.get("search");
  const chips = search ? [conditionChip("search", search, `검색어: ${search}`)] : [];
  for (const input of filters.querySelectorAll("input[type=checkbox]:checked")) {
    const group = input.closest("[data-group-label]")?.dataset.groupLabel;
    const label = group ? `${group}: ${input.dataset.label}` : input.dataset.label;
    chips.push(conditionChip(input.name, input.value, label));
  }
  conditionChips.replaceChildren(...chips);
  conditions.hidden = chips.length === 0;
}

function markCurrent(element, current, value) {
  if (current) {
    element.setAttribute("aria-current", value);
  } else {
    element.removeAttribute("aria-current");
  }
}

function syncControls({ syncInputs = false } = {}) {
  fillForm(filters, query);
  if (syncInputs) {
    headerSearchInput.value = query.get("search") ?? "";
    withinSearch.value = "";
  }
  const ordering = query.get("ordering") ?? "";
  for (const link of orderingLinks) {
    link.href = `?${withParams(query, { ordering: link.dataset.ordering, page: null })}`;
    markCurrent(link, link.dataset.ordering === ordering, "true");
  }
  orderingSelect.value = ordering;
  pageSizeSelect.value = query.get("page_size") ?? defaultPageSize;
  const categories = query.getAll("category");
  for (const tab of categoryTabs) {
    const slug = new URL(tab.href).searchParams.get("category");
    const current = slug ? categories.length === 1 && categories[0] === slug : categories.length === 0;
    markCurrent(tab, current, "page");
  }
  renderConditionChips();
}

function updateCounts(root, facets) {
  for (const element of root.querySelectorAll("[data-count]")) {
    const [facet, value] = element.dataset.count.split(":");
    element.textContent = value === undefined ? facets[facet] : (facets[facet][value] ?? 0);
  }
}

function updateMore(shown, count) {
  more.hidden = !nextPageUrl;
  more.querySelector("[data-more-count]").textContent = `${shown} / ${count}`;
}

function updateEmptyState() {
  const empty = shownCount === 0;
  const filtered = CONDITION_PARAMS.some((name) => query.has(name));
  document.querySelector('[data-empty="filtered"]').hidden = !(empty && filtered);
  document.querySelector('[data-empty="none"]').hidden = !(empty && !filtered);
  document.querySelector("[data-result-bar]").hidden = empty;
}

function setLoading(loading) {
  results.setAttribute("aria-busy", String(loading));
  document.querySelector("[data-loading]").hidden = !loading;
  for (const link of orderingLinks) {
    link.toggleAttribute("aria-disabled", loading);
  }
  orderingSelect.disabled = loading;
  pageSizeSelect.disabled = loading;
  if (loading) {
    for (const empty of document.querySelectorAll("[data-empty]")) {
      empty.hidden = true;
    }
    list.replaceChildren(...Array.from({ length: SKELETON_ROWS }, () => cloneTemplate("course-skeleton")));
  }
}

function render(page, facets) {
  const pageNumber = Number(query.get("page") ?? 1);
  const pageSize = Number(query.get("page_size") ?? defaultPageSize);
  const start = (pageNumber - 1) * pageSize + 1;
  list.replaceChildren(...page.results.map((course, index) => courseRow(course, start + index)));
  shownRows = [...list.children];
  shownCount = page.count;
  nextPageUrl = relativeUrl(page.next);
  for (const total of document.querySelectorAll("[data-total]")) {
    total.textContent = page.count;
  }
  updateCounts(filters, facets);
  const search = query.get("search");
  document.querySelector("[data-title]").textContent = search ? `‘${search}’ 검색 결과` : "모집 중인 교육";
  document.querySelector("[data-range]").textContent =
    `${start}–${start + page.results.length - 1} / ${page.count}`;
  renderPagination(pagination, {
    page: pageNumber,
    pageCount: Math.max(1, Math.ceil(page.count / pageSize)),
    hrefFor: (number) => `?${withParams(query, { page: number })}`,
  });
  updateMore(start + page.results.length - 1, page.count);
}

async function load() {
  setLoading(true);
  try {
    const [page, facets] = await Promise.all([
      request(`${LIST_API}?${query}`, { key: "course-list" }),
      request(`${FACETS_API}?${query}`, { key: "course-facets" }),
    ]);
    render(page, facets);
    setLoading(false);
  } catch (error) {
    if (!isAborted(error)) {
      list.replaceChildren(...shownRows);
      setLoading(false);
      if (error.kind === "invalid") {
        showToast("검색 조건을 확인해 주세요.", { kind: "error" });
      }
    }
    throw error;
  }
}

async function apply(next, { replace = false, syncInputs = false } = {}) {
  if (next.toString() === query.toString()) {
    return;
  }
  const previous = query;
  query = next;
  writeQuery(query, { replace });
  syncControls({ syncInputs });
  try {
    await load();
  } catch (error) {
    if (isAborted(error)) {
      return;
    }
    query = previous;
    writeQuery(query, { replace: true });
    syncControls({ syncInputs: true });
  }
  updateEmptyState();
}

function scheduleSearch() {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => apply(queryFrom(filters), { replace: true }), SEARCH_DELAY_MS);
}

function searchNow(event) {
  event.preventDefault();
  clearTimeout(searchTimer);
  apply(queryFrom(filters));
}

async function loadMore() {
  const requested = query;
  more.disabled = true;
  more.setAttribute("aria-busy", "true");
  try {
    const page = await request(nextPageUrl, { key: "course-more" });
    if (query !== requested) {
      return;
    }
    const start = list.children.length + 1;
    list.append(...page.results.map((course, index) => courseRow(course, start + index)));
    shownRows = [...list.children];
    nextPageUrl = relativeUrl(page.next);
    updateMore(list.children.length, page.count);
  } catch (error) {
    if (!isAborted(error)) {
      more.focus();
    }
  } finally {
    more.disabled = false;
    more.removeAttribute("aria-busy");
  }
}

async function preview() {
  try {
    const facets = await request(`${FACETS_API}?${queryFrom(sheetForm)}`, { key: "course-preview" });
    updateCounts(sheetForm, facets);
    sheet.querySelector("[data-preview-count]").textContent = facets.count;
  } catch (error) {
    if (!isAborted(error)) {
      sheet.querySelector("[data-sheet-apply]").focus();
    }
  }
}

filters.addEventListener("change", (event) => {
  if (event.target.type === "checkbox") {
    apply(queryFrom(filters));
  }
});
filters.addEventListener("submit", searchNow);
headerSearch.addEventListener("submit", searchNow);
withinSearch.addEventListener("input", scheduleSearch);
headerSearchInput.addEventListener("input", scheduleSearch);

for (const link of orderingLinks) {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    if (!link.hasAttribute("aria-disabled")) {
      apply(withParams(query, { ordering: link.dataset.ordering, page: null }));
    }
  });
}
orderingSelect.addEventListener("change", () => {
  apply(withParams(query, { ordering: orderingSelect.value, page: null }));
});
pageSizeSelect.addEventListener("change", () => {
  apply(withParams(query, { page_size: pageSizeSelect.value, page: null }));
});
pagination.addEventListener("click", (event) => {
  const link = event.target.closest("a[href]");
  if (!link) {
    return;
  }
  event.preventDefault();
  apply(withParams(query, { page: new URL(link.href).searchParams.get("page") }));
  results.scrollIntoView({ block: "start" });
});
conditionChips.addEventListener("click", (event) => {
  const remove = event.target.closest("[data-remove-name]");
  if (!remove) {
    return;
  }
  const { removeName: name, removeValue: value } = remove.dataset;
  const next = new URLSearchParams(query);
  next.delete(name, value);
  next.delete("page");
  apply(next, { syncInputs: name === "search" });
  (conditionChips.querySelector("button") ?? headerSearchInput).focus();
});
more.addEventListener("click", loadMore);

document.querySelector('[data-dialog-open="course-filter-sheet"]').addEventListener("click", () => {
  fillForm(sheetForm, query);
  sheet.querySelector("[data-preview-count]").textContent = shownCount;
  preview();
});
sheetForm.addEventListener("change", preview);
sheet.querySelector("[data-sheet-reset]").addEventListener("click", () => {
  for (const input of sheetForm.querySelectorAll("input")) {
    input.checked = false;
  }
  preview();
});
sheetForm.addEventListener("submit", () => apply(queryFrom(sheetForm)));

onQueryChange((next) => {
  query = next;
  syncControls({ syncInputs: true });
  load().then(updateEmptyState, (error) => {
    if (!isAborted(error)) {
      updateEmptyState();
    }
  });
});
