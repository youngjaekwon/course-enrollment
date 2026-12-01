import { check } from "k6";

import { courseSlugs, postApplication } from "./lib.js";

const LIMIT_PER_MINUTE = 10;

export const options = {
  iterations: 1,
  thresholds: { checks: ["rate==1"] },
};

export default function () {
  const [slug] = courseSlugs();
  const runId = Date.now();
  const email = `k6-limit-${runId}@example.com`;

  const first = postApplication(slug, email);
  const duplicate = postApplication(slug, email.toUpperCase());
  const rest = Array.from({ length: LIMIT_PER_MINUTE - 2 }, (_, i) =>
    postApplication(slug, `k6-limit-${runId}-${i}@example.com`),
  );
  const over = postApplication(slug, `k6-limit-${runId}-over@example.com`);

  check(first, { "첫 신청 201": (r) => r.status === 201 });
  check(duplicate, {
    "대소문자만 다른 같은 이메일 400": (r) => r.status === 400 && r.json("email") !== undefined,
  });
  check(rest, { "분당 10번째 요청까지 201": (rs) => rs.every((r) => r.status === 201) });
  check(over, {
    "11번째 요청 429와 Retry-After": (r) => r.status === 429 && r.headers["Retry-After"] !== undefined,
  });
}
