import { check } from 'k6';
import exec from 'k6/execution';

import { courseSlugs, postApplication } from './lib.js';

export const options = {
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
  scenarios: {
    target: {
      executor: 'constant-arrival-rate',
      rate: 20,
      timeUnit: '1s',
      duration: '1m',
      preAllocatedVUs: 20,
      maxVUs: 100,
    },
    stress: {
      executor: 'ramping-arrival-rate',
      startTime: '1m',
      startRate: 20,
      timeUnit: '1s',
      stages: [{ duration: '2m', target: 400 }],
      preAllocatedVUs: 50,
      maxVUs: 300,
    },
  },
  thresholds: {
    'http_req_failed{scenario:target}': ['rate<0.01'],
    'http_req_duration{scenario:target,name:apply}': ['p(95)<500'],
    'http_req_failed{scenario:stress}': ['rate>=0'],
    'http_req_duration{scenario:stress}': ['max>=0'],
    'http_reqs{scenario:stress}': ['count>=0'],
  },
};

export function setup() {
  return { slug: courseSlugs()[0], runId: Date.now() };
}

export default function ({ slug, runId }) {
  const email = `k6-${runId}-${exec.scenario.name}-${exec.scenario.iterationInTest}@example.com`;
  check(postApplication(slug, email), { '신청 201': (r) => r.status === 201 });
}
