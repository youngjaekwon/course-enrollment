import { showToast } from "./toast.js";

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);
const pending = new Map();

export class ApiError extends Error {
  constructor(kind, { status = 0, fields = {}, retryAfter = 0 } = {}) {
    super(kind);
    this.name = "ApiError";
    this.kind = kind;
    this.status = status;
    this.fields = fields;
    this.retryAfter = retryAfter;
  }
}

export async function request(url, { method = "GET", body, key, handlesNotFound = false } = {}) {
  pending.get(key)?.abort();
  const controller = new AbortController();
  if (key) {
    pending.set(key, controller);
  }
  try {
    const response = await send(url, method, body, controller.signal);
    if (!response.ok) {
      throw await errorFrom(response, handlesNotFound);
    }
    return response.status === 204 ? null : await response.json();
  } finally {
    if (pending.get(key) === controller) {
      pending.delete(key);
    }
  }
}

export function isAborted(error) {
  return error.name === "AbortError";
}

async function send(url, method, body, signal) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (!SAFE_METHODS.has(method)) {
    headers["X-CSRFToken"] = metaContent("csrf-token");
  }
  try {
    return await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      credentials: "same-origin",
      signal,
    });
  } catch (error) {
    if (isAborted(error)) {
      throw error;
    }
    showToast("서버에 연결하지 못했습니다. 인터넷 연결을 확인한 뒤 다시 시도해 주세요.", {
      kind: "error",
    });
    throw new ApiError("network");
  }
}

async function errorFrom(response, handlesNotFound) {
  const { status } = response;
  if (status === 400) {
    const fields = await response.json().catch(() => ({}));
    return new ApiError("invalid", { status, fields });
  }
  if (status === 429) {
    const retryAfter = Number.parseInt(response.headers.get("Retry-After"), 10) || 0;
    return new ApiError("throttled", { status, retryAfter });
  }
  if (status === 401) {
    notifyLoggedOut();
    return new ApiError("unauthenticated", { status });
  }
  if (status === 403) {
    notifyForbidden();
    return new ApiError("forbidden", { status });
  }
  if (status === 404 && handlesNotFound) {
    return new ApiError("failed", { status });
  }
  showToast("요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.", { kind: "error" });
  return new ApiError("failed", { status });
}

function notifyLoggedOut() {
  const loginUrl = metaContent("login-url");
  if (!loginUrl) {
    showRefreshToast();
    return;
  }
  const next = encodeURIComponent(location.pathname + location.search);
  showToast("로그인이 만료되었습니다. 다시 로그인해 주세요.", {
    kind: "error",
    action: { label: "다시 로그인", href: `${loginUrl}?next=${next}` },
  });
}

function notifyForbidden() {
  if (!metaContent("login-url")) {
    showRefreshToast();
    return;
  }
  showToast("이 작업을 할 권한이 없습니다. 권한이 필요하면 담당자에게 요청해 주세요.", {
    kind: "error",
  });
}

function showRefreshToast() {
  showToast("요청을 처리하지 못했습니다. 페이지를 새로 고친 뒤 다시 시도해 주세요.", {
    kind: "error",
  });
}

function metaContent(name) {
  return document.querySelector(`meta[name="${name}"]`)?.content ?? "";
}
