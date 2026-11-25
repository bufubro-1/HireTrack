// Expanded multi-endpoint k6 workload for HireTrack (#76, #103, #213, NFR-08).
// Exercises 13 distinct endpoints across public reads, bcrypt JWT login, authenticated reads,
// combined application filtering/pagination, candidate application creation (POST),
// human-initiated pipeline transition (POST Applied -> Screened), scoped audit & notification reads,
// and administrator user listing.
//
// Run ONLY against an isolated synthetic environment (never production or real candidate data).
// All credentials and IDs are supplied via environment variables; no secrets are stored here.
//
// Example:
//   k6 run --summary-export k6-authenticated-raw.json \
//     -e API_ORIGIN="http://127.0.0.1:18080" \
//     -e SYNTHETIC_JOB_ID="<24-hex published job id>" \
//     -e RECRUITER_EMAIL="recruiter@example.com" \
//     -e RECRUITER_PASSWORD="<synthetic-password>" \
//     -e ADMIN_EMAIL="admin@example.com" \
//     -e ADMIN_PASSWORD="<synthetic-password>" \
//     deploy/k6/authenticated_workflow.k6.js
import http from 'k6/http';
import { check, sleep } from 'k6';

const ORIGIN = (__ENV.API_ORIGIN || __ENV.STAGING_ORIGIN || '').replace(/\/+$/, '');
const JOB_ID = __ENV.SYNTHETIC_JOB_ID || '';
const RECRUITER_EMAIL = __ENV.RECRUITER_EMAIL || '';
const RECRUITER_PASSWORD = __ENV.RECRUITER_PASSWORD || '';
const ADMIN_EMAIL = __ENV.ADMIN_EMAIL || '';
const ADMIN_PASSWORD = __ENV.ADMIN_PASSWORD || '';
const DURATION = __ENV.WORKLOAD_DURATION || '3m';

if (!/^https?:\/\/[a-zA-Z0-9._-]+(:\d+)?$/.test(ORIGIN)) {
  throw new Error('API_ORIGIN must be an http(s)://<host>[:port] origin without a path');
}
if (!/^[0-9a-f]{24}$/.test(JOB_ID)) {
  throw new Error('SYNTHETIC_JOB_ID must be the 24-hex id of a published synthetic job');
}
if (!RECRUITER_EMAIL || !RECRUITER_PASSWORD || !ADMIN_EMAIL || !ADMIN_PASSWORD) {
  throw new Error('RECRUITER_EMAIL, RECRUITER_PASSWORD, ADMIN_EMAIL, and ADMIN_PASSWORD are required');
}

function makeUuidV4() {
  const hex = '0123456789abcdef';
  let out = '';
  for (let i = 0; i < 36; i++) {
    if (i === 8 || i === 13 || i === 18 || i === 23) {
      out += '-';
    } else if (i === 14) {
      out += '4';
    } else if (i === 19) {
      out += hex[8 + Math.floor(Math.random() * 4)];
    } else {
      out += hex[Math.floor(Math.random() * 16)];
    }
  }
  return out;
}

export const options = {
  scenarios: {
    authenticated_workflow: {
      executor: 'constant-vus',
      vus: 8,
      duration: DURATION,
      gracefulStop: '10s',
      exec: 'workflowIteration',
    },
    staff_login: {
      executor: 'constant-vus',
      vus: 2,
      duration: DURATION,
      gracefulStop: '10s',
      exec: 'loginIteration',
    },
  },
  maxRedirects: 0,
  thresholds: {
    http_req_duration: ['p(95)<=1000'],
    'http_req_duration{endpoint:health}': ['p(95)<=1000'],
    'http_req_duration{endpoint:jobs_list}': ['p(95)<=1000'],
    'http_req_duration{endpoint:job_detail}': ['p(95)<=1000'],
    'http_req_duration{endpoint:auth_login}': ['p(95)<=1000'],
    'http_req_duration{endpoint:auth_me}': ['p(95)<=1000'],
    'http_req_duration{endpoint:requisitions_list}': ['p(95)<=1000'],
    'http_req_duration{endpoint:application_create}': ['p(95)<=1000'],
    'http_req_duration{endpoint:applications_filtered}': ['p(95)<=1000'],
    'http_req_duration{endpoint:application_detail}': ['p(95)<=1000'],
    'http_req_duration{endpoint:application_transition}': ['p(95)<=1000'],
    'http_req_duration{endpoint:audit_records}': ['p(95)<=1000'],
    'http_req_duration{endpoint:notification_events}': ['p(95)<=1000'],
    'http_req_duration{endpoint:admin_users}': ['p(95)<=1000'],
    http_req_failed: ['rate==0'],
    checks: ['rate==1'],
  },
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

function loginAs(email, password) {
  const res = http.post(
    `${ORIGIN}/v1/auth/login`,
    JSON.stringify({ email, password }),
    { headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, tags: { endpoint: 'setup_login' } },
  );
  if (res.status !== 200) {
    throw new Error(`Setup login failed for ${email}: HTTP ${res.status}`);
  }
  const body = res.json();
  if (!body || !body.access_token) {
    throw new Error(`Setup login missing access_token for ${email}`);
  }
  return body.access_token;
}

export function setup() {
  const recruiterToken = loginAs(RECRUITER_EMAIL, RECRUITER_PASSWORD);
  const adminToken = loginAs(ADMIN_EMAIL, ADMIN_PASSWORD);
  return { recruiterToken, adminToken };
}

export function workflowIteration(data) {
  const recruiterHeaders = {
    Accept: 'application/json',
    Authorization: `Bearer ${data.recruiterToken}`,
  };
  const recruiterJsonHeaders = {
    'Content-Type': 'application/json',
    Accept: 'application/json',
    Authorization: `Bearer ${data.recruiterToken}`,
  };
  const adminHeaders = {
    Accept: 'application/json',
    Authorization: `Bearer ${data.adminToken}`,
  };

  // 1-3. Public read endpoints
  const healthRes = http.get(`${ORIGIN}/v1/health`, {
    headers: { Accept: 'application/json' },
    tags: { endpoint: 'health' },
  });
  check(healthRes, { 'health 200': (r) => r.status === 200 }, { endpoint: 'health' });

  const jobsRes = http.get(`${ORIGIN}/v1/jobs?limit=20`, {
    headers: { Accept: 'application/json' },
    tags: { endpoint: 'jobs_list' },
  });
  check(jobsRes, { 'jobs_list 200': (r) => r.status === 200 }, { endpoint: 'jobs_list' });

  const jobRes = http.get(`${ORIGIN}/v1/jobs/${JOB_ID}`, {
    headers: { Accept: 'application/json' },
    tags: { endpoint: 'job_detail' },
  });
  check(jobRes, { 'job_detail 200': (r) => r.status === 200 }, { endpoint: 'job_detail' });

  // 4-5. Authenticated staff identity and requisition management reads
  const meRes = http.get(`${ORIGIN}/v1/auth/me`, {
    headers: recruiterHeaders,
    tags: { endpoint: 'auth_me' },
  });
  check(meRes, { 'auth_me 200': (r) => r.status === 200 }, { endpoint: 'auth_me' });

  const reqsRes = http.get(`${ORIGIN}/v1/requisitions?limit=20`, {
    headers: recruiterHeaders,
    tags: { endpoint: 'requisitions_list' },
  });
  check(reqsRes, { 'requisitions_list 200': (r) => r.status === 200 }, { endpoint: 'requisitions_list' });

  // 6. Public candidate application submission write (strictly synthetic)
  const createPayload = JSON.stringify({
    job_id: JOB_ID,
    candidate: {
      full_name: `Synthetic Candidate ${__VU}-${__ITER}`,
      email: `synth-vu${__VU}-it${__ITER}@example.com`,
    },
  });
  const createRes = http.post(`${ORIGIN}/v1/applications`, createPayload, {
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    tags: { endpoint: 'application_create' },
  });
  const createdOk = check(
    createRes,
    { 'application_create 201': (r) => r.status === 201 },
    { endpoint: 'application_create' },
  );

  // 7. Authenticated filtered & paginated application list (UC-06)
  const listRes = http.get(
    `${ORIGIN}/v1/applications?limit=20&job_id=${JOB_ID}&state=Applied`,
    { headers: recruiterHeaders, tags: { endpoint: 'applications_filtered' } },
  );
  check(listRes, { 'applications_filtered 200': (r) => r.status === 200 }, { endpoint: 'applications_filtered' });

  if (createdOk) {
    const appId = createRes.json('application.id');

    // 8. Authenticated application detail read
    const detailRes = http.get(`${ORIGIN}/v1/applications/${appId}`, {
      headers: recruiterHeaders,
      tags: { endpoint: 'application_detail' },
    });
    check(detailRes, { 'application_detail 200': (r) => r.status === 200 }, { endpoint: 'application_detail' });

    // 9. Human-initiated pipeline transition write (Applied -> Screened, UC-04)
    const transitionPayload = JSON.stringify({
      operation_id: makeUuidV4(),
      expected_revision: 0,
      expected_state: 'Applied',
      target_state: 'Screened',
      reason: 'Synthetic load-test recruiter screening',
    });
    const transRes = http.post(`${ORIGIN}/v1/applications/${appId}/transitions`, transitionPayload, {
      headers: recruiterJsonHeaders,
      tags: { endpoint: 'application_transition' },
    });
    check(
      transRes,
      { 'application_transition 200': (r) => r.status === 200 && r.json('state') === 'Screened' },
      { endpoint: 'application_transition' },
    );

    // 10. Scoped canonical audit record read (UC-07 / FR-18)
    const auditRes = http.get(`${ORIGIN}/v1/applications/${appId}/audit-records`, {
      headers: recruiterHeaders,
      tags: { endpoint: 'audit_records' },
    });
    check(auditRes, { 'audit_records 200': (r) => r.status === 200 }, { endpoint: 'audit_records' });

    // 11. Candidate-safe notification event read (UC-08 / FR-15)
    const notifRes = http.get(`${ORIGIN}/v1/applications/${appId}/notification-events`, {
      headers: recruiterHeaders,
      tags: { endpoint: 'notification_events' },
    });
    check(notifRes, { 'notification_events 200': (r) => r.status === 200 }, { endpoint: 'notification_events' });
  }

  // 12. Administrator-only RBAC user list read (UC-07 / FR-17)
  const usersRes = http.get(`${ORIGIN}/v1/users`, {
    headers: adminHeaders,
    tags: { endpoint: 'admin_users' },
  });
  check(usersRes, { 'admin_users 200': (r) => r.status === 200 }, { endpoint: 'admin_users' });

  sleep(0.5);
}

export function loginIteration() {
  // 13. Staff authentication endpoint (bcrypt work factor 12 + JWT issuance)
  const res = http.post(
    `${ORIGIN}/v1/auth/login`,
    JSON.stringify({ email: RECRUITER_EMAIL, password: RECRUITER_PASSWORD }),
    {
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      tags: { endpoint: 'auth_login' },
    },
  );
  check(
    res,
    { 'auth_login 200': (r) => r.status === 200 && Boolean(r.json('access_token')) },
    { endpoint: 'auth_login' },
  );
  sleep(1.5);
}
