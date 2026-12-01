import { ApiError, isAborted, request } from "../js/api.js";
import { clearFieldErrors, showFieldErrors } from "../js/form.js";
import { renderPagination } from "../js/pagination.js";
import { showToast } from "../js/toast.js";

const APPLICATIONS_URL = "/api/applications/";
const ADMIN_APPLICATIONS_URL = "/api/admin/applications/";
const BULK_STATUS_URL = "/api/admin/applications/bulk-status/";
const UNREACHABLE_URL = "http://127.0.0.1:9/";
const THROTTLE_ATTEMPTS = 12;

const toastDemos = {
  success: () =>
    showToast("Google Sheets로 49건을 내보냈습니다.", {
      action: { label: "시트 열기", href: "#c-toast", newTab: true },
    }),
  progress: () => showToast("내보내는 중입니다.", { kind: "progress" }),
  error: () => showToast("입력 내용을 확인해 주세요.", { kind: "error" }),
};

const fetchDemos = {
  async invalid() {
    const form = document.getElementById("c-apply");
    clearFieldErrors(form);
    try {
      await request(APPLICATIONS_URL, { method: "POST", body: { contact_date: "2000-01-01" } });
    } catch (error) {
      if (error instanceof ApiError && error.kind === "invalid") {
        const unmatched = showFieldErrors(form, error.fields);
        showToast("입력 내용을 확인해 주세요.", { kind: "error" });
        return `400: 필드 ${Object.keys(error.fields).length}개 오류, 입력칸에 없는 오류 ${unmatched.length}개`;
      }
      throw error;
    }
    return "400이 오지 않았습니다.";
  },
  async throttled() {
    for (let attempt = 1; attempt <= THROTTLE_ATTEMPTS; attempt += 1) {
      try {
        await request(APPLICATIONS_URL, { method: "POST", body: {} });
      } catch (error) {
        if (error instanceof ApiError && error.kind === "throttled") {
          showToast(`신청 요청이 너무 많습니다. ${error.retryAfter}초 후에 다시 시도해 주세요.`, { kind: "error" });
          return `429: ${attempt}번째 요청, Retry-After ${error.retryAfter}초`;
        }
        if (!(error instanceof ApiError && error.kind === "invalid")) {
          throw error;
        }
      }
    }
    return `${THROTTLE_ATTEMPTS}번 보냈지만 429가 오지 않았습니다.`;
  },
  async unauthenticated() {
    await request(ADMIN_APPLICATIONS_URL);
    return "401이 오지 않았습니다. 로그아웃한 상태에서 확인해 주세요.";
  },
  async forbidden() {
    await request(BULK_STATUS_URL, { method: "POST", body: {} });
    return "403이 오지 않았습니다. 상태 변경 권한이 없는 staff로 로그인해 확인해 주세요.";
  },
  async network() {
    await request(UNREACHABLE_URL);
    return "네트워크 오류가 나지 않았습니다.";
  },
  async abort() {
    const first = request(`${ADMIN_APPLICATIONS_URL}?demo=first`, { key: "demo" }).then(
      () => "첫 요청: 응답",
      (error) => (isAborted(error) ? "첫 요청: 취소됨" : `첫 요청: ${error.kind}`),
    );
    const second = request(`${ADMIN_APPLICATIONS_URL}?demo=second`, { key: "demo" }).then(
      () => "둘째 요청: 응답",
      (error) => `둘째 요청: ${error.kind}`,
    );
    return (await Promise.all([first, second])).join(", ");
  },
};

document.addEventListener("click", async (event) => {
  const toastButton = event.target.closest("[data-toast-demo]");
  if (toastButton) {
    toastDemos[toastButton.dataset.toastDemo]();
    return;
  }
  const paginationButton = event.target.closest("[data-pagination-demo]");
  if (paginationButton) {
    renderPagination(document.querySelector("[data-pagination]"), {
      page: Number(paginationButton.dataset.page),
      pageCount: Number(paginationButton.dataset.pageCount),
      hrefFor: (page) => `?page=${page}`,
    });
    return;
  }
  const fetchButton = event.target.closest("[data-fetch-demo]");
  if (fetchButton) {
    const log = fetchButton.closest("section").querySelector("[data-fetch-log]");
    log.value = await fetchDemos[fetchButton.dataset.fetchDemo]().catch(
      (error) => `${error.status || "-"}: ${error.kind ?? error.name}`,
    );
  }
});
