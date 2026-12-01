import { check } from "k6";
import http from "k6/http";

import { BASE_URL, courseSlugs, HEADERS } from "./lib.js";

export const options = {
  summaryTrendStats: ["avg", "p(50)", "p(95)", "p(99)", "max"],
  scenarios: {
    target: {
      executor: "constant-arrival-rate",
      rate: 50,
      timeUnit: "1s",
      duration: "1m",
      preAllocatedVUs: 50,
      maxVUs: 200,
    },
    stress: {
      executor: "ramping-arrival-rate",
      startTime: "1m",
      startRate: 50,
      timeUnit: "1s",
      stages: [{ duration: "2m", target: 1000 }],
      preAllocatedVUs: 100,
      maxVUs: 500,
    },
  },
  thresholds: {
    "http_req_failed{scenario:target}": ["rate<0.01"],
    "http_req_duration{scenario:target,name:list}": ["p(95)<200"],
    "http_req_duration{scenario:target,name:detail}": ["p(95)<200"],
    "http_req_failed{scenario:stress}": ["rate>=0"],
    "http_req_duration{scenario:stress}": ["max>=0"],
    "http_reqs{scenario:stress}": ["count>=0"],
  },
};

export function setup() {
  return { slugs: courseSlugs() };
}

export default function ({ slugs }) {
  const slug = slugs[Math.floor(Math.random() * slugs.length)];
  const list = http.get(`${BASE_URL}/api/courses/`, { headers: HEADERS, tags: { name: "list" } });
  const detail = http.get(`${BASE_URL}/api/courses/${encodeURIComponent(slug)}/`, {
    headers: HEADERS,
    tags: { name: "detail" },
  });
  check(list, { "목록 200": (r) => r.status === 200 });
  check(detail, { "상세 200": (r) => r.status === 200 });
}
