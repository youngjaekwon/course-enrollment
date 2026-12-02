import { cloneTemplate } from "./template.js";

const PAGES_ON_EACH_SIDE = 3;
const PAGES_ON_ENDS = 2;
const ELLIPSIS = "…";

export function renderPagination(nav, { page, pageCount, hrefFor }) {
  const pages = nav.querySelector(".pagination__pages");
  const items = elidedPages(page, pageCount).map((number) => pageItem(number, page, hrefFor));
  pages.replaceChildren(...items);
  nav.querySelector('[data-slot="status"]').textContent = `${page} / ${pageCount}`;
  nav.querySelector(".pagination__step--previous").replaceWith(stepItem("previous", page > 1, hrefFor(page - 1)));
  nav.querySelector(".pagination__step--next").replaceWith(stepItem("next", page < pageCount, hrefFor(page + 1)));
  nav.hidden = pageCount <= 1;
}

function elidedPages(page, pageCount) {
  if (pageCount <= (PAGES_ON_EACH_SIDE + PAGES_ON_ENDS) * 2) {
    return range(1, pageCount);
  }
  const head =
    page > 1 + PAGES_ON_EACH_SIDE + PAGES_ON_ENDS + 1
      ? [...range(1, PAGES_ON_ENDS), ELLIPSIS, ...range(page - PAGES_ON_EACH_SIDE, page)]
      : range(1, page);
  const tail =
    page < pageCount - PAGES_ON_EACH_SIDE - PAGES_ON_ENDS - 1
      ? [...range(page + 1, page + PAGES_ON_EACH_SIDE), ELLIPSIS, ...range(pageCount - PAGES_ON_ENDS + 1, pageCount)]
      : range(page + 1, pageCount);
  return [...head, ...tail];
}

function pageItem(number, page, hrefFor) {
  if (number === ELLIPSIS) {
    return cloneTemplate("pagination-ellipsis");
  }
  if (number === page) {
    return cloneTemplate("pagination-current", { number });
  }
  const link = cloneTemplate("pagination-page", { number });
  link.href = hrefFor(number);
  return link;
}

function stepItem(direction, enabled, href) {
  const step = cloneTemplate(enabled ? `pagination-${direction}` : `pagination-${direction}-disabled`);
  if (enabled) {
    step.href = href;
  }
  return step;
}

function range(start, end) {
  return Array.from({ length: Math.max(end - start + 1, 0) }, (_, index) => start + index);
}

export function withPage(query, number) {
  const next = new URLSearchParams(query);
  if (number > 1) {
    next.set("page", number);
  } else {
    next.delete("page");
  }
  return next;
}

export function onPageLinkClick(nav, go) {
  nav.addEventListener("click", (event) => {
    const link = event.target.closest("a[href]");
    if (!link) {
      return;
    }
    event.preventDefault();
    go(new URLSearchParams(new URL(link.href).search));
  });
}
