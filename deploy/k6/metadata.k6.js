// k6 metadata API workload for #103 (DEL-09-01, NFR-08).
// Target: p95 <= 1 s for the public metadata endpoints with 10 concurrent users over 5 minutes,
// and no failed request. Public, unauthenticated GETs only: no login, no upload, no candidate data.
//
//   k6 inspect -e STAGING_ORIGIN=https://<PublicIp> -e SYNTHETIC_JOB_ID=<24-hex id> deploy/k6/metadata.k6.js
//   k6 run --summary-export metadata-summary.json \
//     -e STAGING_ORIGIN=https://<PublicIp> -e SYNTHETIC_JOB_ID=<24-hex id> deploy/k6/metadata.k6.js
//
// Run it only against the approved synthetic staging revision, inside an approved QA window.
import http from 'k6/http';
import { check, sleep } from 'k6';

const ORIGIN = (__ENV.STAGING_ORIGIN || '').replace(/\/+$/, '');
const JOB_ID = __ENV.SYNTHETIC_JOB_ID || '';
// Only an HTTPS origin, or plain HTTP on loopback for a local dry run.
if (!/^https:\/\/[^/?#]+$/.test(ORIGIN) && !/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(ORIGIN)) {
  throw new Error('STAGING_ORIGIN must be https://<host> (or http://127.0.0.1:<port> locally), without a path');
}
if (!/^[0-9a-f]{24}$/.test(JOB_ID)) {
  throw new Error('SYNTHETIC_JOB_ID must be the 24-hex id of a published synthetic job');
}

const ENDPOINTS = {
  health: `${ORIGIN}/v1/health`,
  jobs: `${ORIGIN}/v1/jobs?limit=20`,
  job: `${ORIGIN}/v1/jobs/${JOB_ID}`,
};

export const options = {
  scenarios: {
    metadata: { executor: 'constant-vus', vus: 10, duration: '5m', gracefulStop: '10s' },
  },
  // A redirect would hide the real endpoint latency; count it as a failure instead.
  maxRedirects: 0,
  thresholds: {
    http_req_duration: ['p(95)<=1000'],
    'http_req_duration{endpoint:health}': ['p(95)<=1000'],
    'http_req_duration{endpoint:jobs}': ['p(95)<=1000'],
    'http_req_duration{endpoint:job}': ['p(95)<=1000'],
    http_req_failed: ['rate==0'],
    checks: ['rate==1'],
  },
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

export default function () {
  for (const [endpoint, url] of Object.entries(ENDPOINTS)) {
    const response = http.get(url, { tags: { endpoint }, headers: { Accept: 'application/json' } });
    check(response, { [`${endpoint} 200`]: (r) => r.status === 200 }, { endpoint });
  }
  sleep(1);
}
