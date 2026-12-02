import http from "k6/http";

export const BASE_URL = "http://nginx";
export const HEADERS = {
  Host: "localhost",
  "X-Forwarded-Proto": "https",
  "Content-Type": "application/json",
};

export function courseSlugs() {
  const response = http.get(`${BASE_URL}/api/courses/`, { headers: HEADERS, tags: { name: "setup" } });
  return response.json("results").map((course) => course.slug);
}

const SEOUL_OFFSET_MS = 9 * 60 * 60 * 1000;

function seoulToday() {
  return new Date(Date.now() + SEOUL_OFFSET_MS).toISOString().slice(0, 10);
}

export function postApplication(slug, email) {
  const payload = {
    course: slug,
    name: "부하테스트",
    phone: "010-1234-5678",
    email,
    postal_code: "06236",
    address: "서울특별시 강남구 테헤란로 152",
    contact_date: seoulToday(),
    privacy_agreed: true,
  };
  return http.post(`${BASE_URL}/api/applications/`, JSON.stringify(payload), {
    headers: HEADERS,
    tags: { name: "apply" },
  });
}
