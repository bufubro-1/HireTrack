import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';

const client = vi.hoisted(() => {
  import.meta.env.VITE_USE_MOCKS = 'false';
  return { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn() };
});
vi.mock('axios', async importOriginal => {
  const actual = await importOriginal<typeof import('axios')>();
  return { default: { ...actual.default, create: () => client } };
});

import App from './App';
import { getStaffApplication, getStaffApplicationPage } from './applications';
import { useAuth } from './auth';
import { useLanguage } from './i18n';

const httpError = (status: number) => ({ isAxiosError: true, response: { status } });

const sampleJob = {
  id: 'job-101',
  title: 'Backend Platform Engineer',
  description: 'Build reliable backend services.',
  status: 'published' as const,
  location: 'Istanbul (Hybrid)',
  employment_type: 'Full-time',
  qualifications: { required: ['Python'], preferred: ['FastAPI'] },
  created_at: '2026-11-10T08:00:00Z',
  updated_at: '2026-11-10T08:00:00Z',
};

const sampleApplication = {
  id: 'app-501',
  workflow_revision: 2,
  can_transition: true,
  job_id: 'job-101',
  candidate: {
    full_name: 'Synthetic Candidate One',
    email: 'candidate.one@example.test',
    phone: '+90 555 010 2030',
  },
  state: 'Applied' as const,
  created_at: '2026-11-10T09:15:00Z',
  updated_at: '2026-11-10T09:16:00Z',
  processing_status: 'completed' as const,
};

const secondApplication = {
  id: 'app-502',
  workflow_revision: 1,
  job_id: 'job-202',
  candidate: {
    full_name: 'Synthetic Candidate Two',
    email: 'candidate.two@example.test',
  },
  state: 'Screened' as const,
  created_at: '2026-11-10T10:00:00Z',
  updated_at: '2026-11-10T10:05:00Z',
  processing_status: 'uncertain' as const,
  processing_anomaly_code: 'LOW_CONFIDENCE',
};

const completedAssessment = {
  application_id: 'app-501',
  job_id: 'job-101',
  advisory_only: true as const,
  run_id: 'run-w6-001',
  created_at: '2026-11-10T09:16:00Z',
  processing_status: 'completed' as const,
  model_version: 'deterministic-parser-v1',
  prompt_version: 'w5-extractor-v1',
  schema_version: '1.0',
  profile: {
    skills: ['Python', 'FastAPI', 'PostgreSQL'],
    experience: [
      {
        title: 'Backend Engineer',
        start_year: 2022,
        end_year: null,
        skills_used: ['Python', 'FastAPI'],
      },
    ],
    education: [
      {
        degree_level: 'B.Sc.',
        field_of_study: 'Computer Engineering',
      },
    ],
    total_experience_years: 4,
  },
  criteria: [
    {
      criterion: 'Python backend service development',
      type: 'required' as const,
      result: 'met' as const,
      evidence_refs: ['Experience: Backend Engineer (2022-present)'],
    },
    {
      criterion: 'Distributed tracing experience',
      type: 'preferred' as const,
      result: 'not_met' as const,
      evidence_refs: [],
    },
  ],
  qualification_gaps: ['Distributed tracing experience not evidenced in resume text.'],
  uncertainty: 'Low uncertainty. Structured sections matched expected headers.',
  fit_rating: 86,
  rating_basis: 'Strong required criterion alignment with minor preferred gap.',
};

beforeEach(() => {
  client.get.mockReset();
  client.post.mockReset();
  client.put.mockReset();
  client.patch.mockReset();
  useAuth.setState({
    session: {
      user: { id: 'staff-1', email: 'recruiter@example.test', roles: ['recruiter'], active: true },
      token: 'recruiter-token',
      demo: false,
      expiresAt: Date.now() + 60_000,
    },
  });
});

afterEach(() => {
  cleanup();
  useAuth.getState().logout();
  useLanguage.setState({ language: 'en' });
  vi.restoreAllMocks();
});

function open(path = '/staff/applications') {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App/>
    </MemoryRouter>,
  );
}

it('lists live applications, resolves job titles, filters by stage on the server, and performs no storage writes', async () => {
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  const allApps = [sampleApplication, secondApplication];
  client.get.mockImplementation((url: string, config?: { params?: { job_id?: string; state?: string } }) => {
    if (url === '/applications') {
      const filtered = allApps.filter(
        item =>
          (!config?.params?.job_id || item.job_id === config.params.job_id) &&
          (!config?.params?.state || item.state === config.params.state),
      );
      return Promise.resolve({
        data: { items: filtered, filters: config?.params || {}, next_cursor: null },
      });
    }
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  open('/staff/applications');
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();
  expect(screen.getByText('Synthetic Candidate Two')).toBeTruthy();
  expect(screen.getAllByText('Backend Platform Engineer').length).toBeGreaterThan(0);
  expect(screen.getByText(/LOW_CONFIDENCE/)).toBeTruthy();

  const user = userEvent.setup();
  await user.selectOptions(screen.getByLabelText('Stage'), 'Screened');
  expect(await screen.findByText('Synthetic Candidate Two')).toBeTruthy();
  expect(screen.queryByText('Synthetic Candidate One')).toBeNull();
  expect(client.get).toHaveBeenCalledWith(
    '/applications',
    expect.objectContaining({ params: { state: 'Screened' } }),
  );

  await user.selectOptions(screen.getByLabelText('Stage'), 'Offer');
  expect(await screen.findByText('No applications match these filters.')).toBeTruthy();
  expect(client.get).toHaveBeenCalledWith(
    '/applications',
    expect.objectContaining({ params: { state: 'Offer' } }),
  );

  await user.click(screen.getByRole('button', { name: 'Clear filters' }));
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();
  const lastAppCall = client.get.mock.calls.filter(([path]) => path === '/applications').at(-1);
  expect(lastAppCall?.[1]).not.toHaveProperty('params');
  expect(storage).not.toHaveBeenCalled();
});

it('shows a closed requisition title in the hiring manager list, filter, and candidate detail', async () => {
  const session = useAuth.getState().session!;
  const closedJob = { ...sampleJob, title: 'Closed Platform Role', status: 'closed' };
  useAuth.setState({
    session: { ...session, user: { ...session.user, roles: ['hiring_manager'] } },
  });
  client.get.mockImplementation((url: string) => {
    if (url === '/applications') return Promise.resolve({ data: { items: [sampleApplication], filters: {}, next_cursor: null } });
    if (url === '/applications/app-501') return Promise.resolve({ data: sampleApplication });
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [closedJob], next_cursor: null } });
    if (url === '/jobs') return Promise.resolve({ data: { items: [] } });
    return Promise.reject(httpError(403));
  });

  open('/staff/applications');
  expect(await screen.findByRole('cell', { name: closedJob.title })).toBeTruthy();
  expect(screen.getByRole('option', { name: closedJob.title })).toBeTruthy();
  await userEvent.setup().click(screen.getByRole('link', { name: 'Review candidate: Synthetic Candidate One' }));
  expect(await screen.findByText(`${closedJob.title} · ${sampleApplication.id}`)).toBeTruthy();
  expect(client.get).toHaveBeenCalledWith('/requisitions', expect.objectContaining({
    headers: { Authorization: 'Bearer recruiter-token' },
  }));
});

it.each([
  ['missing candidate', { ...sampleApplication, candidate: null }],
  ['different application', secondApplication],
  ['invalid phone', { ...sampleApplication, candidate: { ...sampleApplication.candidate, phone: {} } }],
  ['unknown pipeline state', { ...sampleApplication, state: 'Unknown' }],
])('shows a retryable detail error for a response with %s', async (_case, invalidDetail) => {
  let detailAttempts = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') {
      detailAttempts += 1;
      return Promise.resolve({ data: detailAttempts === 1 ? invalidDetail : sampleApplication });
    }
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
  });

  open('/staff/applications/app-501');
  expect((await screen.findByRole('alert')).textContent).toContain('Applications could not be loaded right now.');
  expect(screen.queryByText('Synthetic Candidate Two')).toBeNull();
  expect(client.get.mock.calls.some(([path]) => path.endsWith('/assessment'))).toBe(false);

  await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }));
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();
  expect(detailAttempts).toBe(2);
});

it('accepts a canonical detail response for an uppercase ObjectId route', async () => {
  const id = '507f1f77bcf86cd799439011';
  client.get.mockResolvedValueOnce({ data: { ...sampleApplication, id } });
  await expect(getStaffApplication(id.toUpperCase(), new AbortController().signal)).resolves.toMatchObject({ id });
});

it('renders structured candidate profile, advisory fit rating, criteria alignment, and traceability on completed assessment', async () => {
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: sampleApplication });
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  open('/staff/applications/app-501');
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();
  expect(await screen.findByText(/86\/100/)).toBeTruthy();
  expect(screen.getByText('Advisory only')).toBeTruthy();
  expect(screen.getByText('Strong required criterion alignment with minor preferred gap.')).toBeTruthy();
  expect(screen.getByText('FastAPI')).toBeTruthy();
  expect(screen.getByText('Backend Engineer')).toBeTruthy();
  expect(screen.getByText('B.Sc.')).toBeTruthy();
  expect(screen.getByText('Python backend service development')).toBeTruthy();
  expect(screen.getByText('Distributed tracing experience not evidenced in resume text.')).toBeTruthy();
  expect(screen.getByText('run-w6-001')).toBeTruthy();
  expect(screen.getByText('deterministic-parser-v1')).toBeTruthy();
  expect(screen.getByText(/This screen provides evidence only/)).toBeTruthy();
  expect(storage).not.toHaveBeenCalled();
});

it('shows an experience entry whose resume does not state a start year, and still rejects a wrong year type (#99)', async () => {
  const withoutYear = {
    ...completedAssessment,
    profile: {
      ...completedAssessment.profile,
      experience: [
        { title: 'Backend Engineer', start_year: null, end_year: null, skills_used: ['Python'] },
        { title: 'Support Engineer', end_year: 2021, skills_used: [] },
      ],
    },
  };
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: sampleApplication });
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: withoutYear });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  open('/staff/applications/app-501');
  expect(await screen.findByText('Backend Engineer')).toBeTruthy();
  expect(screen.getByText('Support Engineer')).toBeTruthy();
  const text = document.body.textContent ?? '';
  expect(text).toContain('Dates not stated');
  expect(text).not.toContain('Start year not stated–Present');
  expect(text).toContain('Start year not stated–2021');
  expect(text).not.toMatch(/undefined|null|NaN/);
});

it('treats a start year of the wrong type as an invalid profile (#99)', async () => {
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: sampleApplication });
    if (url === '/applications/app-501/assessment') {
      return Promise.resolve({
        data: {
          ...completedAssessment,
          profile: {
            ...completedAssessment.profile,
            experience: [{ title: 'Backend Engineer', start_year: '2022', skills_used: [] }],
          },
        },
      });
    }
    return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
  });

  open('/staff/applications/app-501');
  expect((await screen.findByRole('alert')).textContent).toContain('The assessment could not be loaded.');
  expect(screen.queryByText('Backend Engineer')).toBeNull();
});

it('omits fit rating and surfaces diagnostic code and uncertainty guidance when assessment is uncertain or failed', async () => {
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-502') return Promise.resolve({ data: secondApplication });
    if (url === '/applications/app-502/assessment') {
      return Promise.resolve({
        data: {
          application_id: 'app-502',
          job_id: 'job-202',
          advisory_only: true,
          run_id: 'run-w6-002',
          created_at: '2026-11-10T10:05:00Z',
          processing_status: 'uncertain',
          anomaly_code: 'LOW_CONFIDENCE',
          qualification_gaps: [],
          uncertainty: 'Resume text was sparse; review the uploaded PDF manually before making a screening decision.',
          fit_rating: 99,
        },
      });
    }
    if (url === '/requisitions') return Promise.resolve({ data: { items: [], next_cursor: null } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  open('/staff/applications/app-502');
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate Two' })).toBeTruthy();
  expect(await screen.findByText(/Diagnostic code: LOW_CONFIDENCE/)).toBeTruthy();
  expect(screen.getByText(/Resume text was sparse; review the uploaded PDF manually/)).toBeTruthy();
  expect(screen.queryByText(/99\/100/)).toBeNull();
  expect(screen.queryByText(/Advisory fit rating/)).toBeNull();
});

it('handles 404 missing application, 403 forbidden, and 401 session revocation cleanly', async () => {
  client.get.mockRejectedValue(httpError(404));
  open('/staff/applications/missing-id');
  expect(await screen.findByText('Application not found.')).toBeTruthy();
  cleanup();

  client.get.mockRejectedValue(httpError(403));
  open('/staff/applications');
  expect(await screen.findByText('You do not have permission to view candidate applications.')).toBeTruthy();
  cleanup();

  client.get.mockRejectedValue(httpError(401));
  open('/staff/applications');
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeTruthy();
  expect(useAuth.getState().session).toBeNull();
});

it('cancels in-flight detail requests when navigating back to the application list', async () => {
  client.get.mockImplementation(() => new Promise(() => {}));
  open('/staff/applications/app-501');
  const detailCall = client.get.mock.calls.find(([path]) => path === '/applications/app-501');
  const signal = detailCall?.[1].signal as AbortSignal;
  await userEvent.setup().click(screen.getByRole('link', { name: /Back to applications/ }));
  expect(signal.aborted).toBe(true);
});

it('replays the identical operation_id on transition 503 retry, reconciles state via GET, and handles 409 conflict (#93)', async () => {
  let appGetCount = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') {
      appGetCount += 1;
      if (appGetCount === 1) return Promise.resolve({ data: sampleApplication });
      return Promise.resolve({ data: { ...sampleApplication, state: 'Screened', workflow_revision: 3 } });
    }
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  client.post
    .mockRejectedValueOnce(httpError(503))
    .mockResolvedValueOnce({
      data: { ...sampleApplication, state: 'Screened', workflow_revision: 3 },
    })
    .mockRejectedValueOnce(httpError(409));

  open('/staff/applications/app-501');
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();

  const user = userEvent.setup();
  await user.type(screen.getByLabelText('Decision rationale (optional)'), 'Strong backend fundamentals.');
  await user.click(screen.getByRole('button', { name: 'Record stage transition' }));

  expect(await screen.findByText(/Transition could not be confirmed/)).toBeTruthy();
  const firstPayload = client.post.mock.calls[0][1];
  expect(firstPayload).toMatchObject({
    expected_revision: 2,
    expected_state: 'Applied',
    target_state: 'Screened',
    reason: 'Strong backend fundamentals.',
  });
  expect(firstPayload.operation_id).toMatch(/^[0-9a-f-]{36}$/i);

  const rationale = screen.getByLabelText<HTMLTextAreaElement>('Decision rationale (optional)');
  const stage = screen.getByLabelText<HTMLSelectElement>('Next pipeline stage');
  expect(stage.disabled).toBe(true);
  await user.type(rationale, ' Unconfirmed edit.');
  expect(rationale.value).toBe('Strong backend fundamentals.');

  // Retry after 503 must reuse the exact same operation_id and body, then reconcile via GET
  await user.click(screen.getByRole('button', { name: 'Record stage transition' }));
  expect(await screen.findByText('Pipeline stage updated.')).toBeTruthy();
  expect(client.post.mock.calls[1][1]).toEqual(firstPayload);
  expect(appGetCount).toBe(2);

  // Next transition encountering 409 must show conflict alert
  await user.click(screen.getByRole('button', { name: 'Record stage transition' }));
  expect(await screen.findByText(/Application state or revision changed concurrently/)).toBeTruthy();
});

it('keeps unrelated panel reads from aborting a pending transition or leaving it permanently busy (#93)', async () => {
  const screenedApp = { ...sampleApplication, state: 'Screened' as const, workflow_revision: 3 };
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: screenedApp });
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    if (url === '/applications/app-501/scorecards') return Promise.resolve({ data: { items: [], workflow_revision: 3 } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  let resolveTransition!: (value: { data: Record<string, unknown> }) => void;
  let capturedSignal: AbortSignal | undefined;
  client.post.mockImplementationOnce((_url: string, _body: unknown, config?: { signal?: AbortSignal }) => {
    capturedSignal = config?.signal;
    return new Promise(resolve => {
      resolveTransition = resolve;
    });
  });

  open('/staff/applications/app-501');
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();

  const user = userEvent.setup();
  const transitionBtn = screen.getByRole('button', { name: 'Record stage transition' }) as HTMLButtonElement;
  await user.click(transitionBtn);
  expect(transitionBtn.disabled).toBe(true);

  await user.click(screen.getByRole('button', { name: 'Load interview scorecards' }));
  expect(await screen.findByText('No submitted interview scorecards yet.')).toBeTruthy();
  expect(capturedSignal?.aborted).toBe(false);

  resolveTransition({ data: { ...screenedApp, state: 'Technical Interview', workflow_revision: 4 } });
  expect(await screen.findByText('Pipeline stage updated.')).toBeTruthy();
  expect((screen.getByRole('button', { name: 'Record stage transition' }) as HTMLButtonElement).disabled).toBe(false);
});

it('refreshes current authorized state via GET after a replayed transition before offering the next stage (#93)', async () => {
  let appGetCount = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') {
      appGetCount += 1;
      if (appGetCount === 1) return Promise.resolve({ data: sampleApplication });
      return Promise.resolve({
        data: { ...sampleApplication, state: 'Technical Interview', workflow_revision: 4 },
      });
    }
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  // 1st POST lost (503), another user advances Screened -> Technical Interview (rev 4),
  // 2nd POST replays the original recorded Screened (rev 3) snapshot.
  client.post
    .mockRejectedValueOnce(httpError(503))
    .mockResolvedValueOnce({
      data: { ...sampleApplication, state: 'Screened', workflow_revision: 3 },
    });

  open('/staff/applications/app-501');
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();

  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: 'Record stage transition' }));
  expect(await screen.findByText(/Transition could not be confirmed/)).toBeTruthy();

  await user.click(screen.getByRole('button', { name: 'Record stage transition' }));
  expect(await screen.findByText('Pipeline stage updated.')).toBeTruthy();
  expect(appGetCount).toBe(2);

  const stageSelect = screen.getByLabelText('Next pipeline stage') as HTMLSelectElement;
  expect(stageSelect.value).toBe('Offer');
});

it('preserves the exact pending transition payload when a scorecard panel read advances workflow_revision before retry (#93)', async () => {
  let appGetCount = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') {
      appGetCount += 1;
      if (appGetCount === 1) {
        return Promise.resolve({ data: { ...sampleApplication, workflow_revision: 3 } });
      }
      return Promise.resolve({
        data: { ...sampleApplication, state: 'Technical Interview', workflow_revision: 5 },
      });
    }
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    if (url === '/applications/app-501/scorecards') {
      return Promise.resolve({ data: { items: [], workflow_revision: 4 } });
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  client.post
    .mockRejectedValueOnce(httpError(503))
    .mockResolvedValueOnce({
      data: { ...sampleApplication, state: 'Screened', workflow_revision: 4 },
    });

  open('/staff/applications/app-501');
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();

  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: 'Record stage transition' }));
  expect(await screen.findByText(/Transition could not be confirmed/)).toBeTruthy();

  await user.click(screen.getByRole('button', { name: 'Load interview scorecards' }));
  expect(await screen.findByText('No submitted interview scorecards yet.')).toBeTruthy();

  await user.click(screen.getByRole('button', { name: 'Record stage transition' }));
  expect(await screen.findByText('Pipeline stage updated.')).toBeTruthy();

  expect(client.post).toHaveBeenCalledTimes(2);
  expect(client.post.mock.calls[0][0]).toBe('/applications/app-501/transitions');
  expect(client.post.mock.calls[1][0]).toBe('/applications/app-501/transitions');
  expect(client.post.mock.calls[1][1]).toEqual(client.post.mock.calls[0][1]);
  expect(client.post.mock.calls[1][1]).toEqual(
    expect.objectContaining({
      expected_revision: 3,
      expected_state: 'Applied',
      target_state: 'Screened',
      operation_id: expect.any(String),
    }),
  );
  expect(appGetCount).toBe(3);
  expect((screen.getByLabelText('Next pipeline stage') as HTMLSelectElement).value).toBe('Offer');
});

it('retains reopen confirmation when the follow-up GET scorecards fails (#94)', async () => {
  const interviewApp = { ...sampleApplication, state: 'Technical Interview' as const, workflow_revision: 4 };
  const interviewerId = '65f1a2b3c4d5e6f7a8b9c0d1';
  const submittedCard = {
    id: '65f1a2b3c4d5e6f7a8b9c0d9',
    application_id: 'app-501',
    interviewer_id: interviewerId,
    format: 'versioned' as const,
    read_only: true, can_reopen: true,
    version: 1,
    status: 'submitted' as const,
    previous_version_id: null,
    criteria: {
      technical_knowledge: { rating: 4, justification: 'Solid Python design.' },
      problem_solving: { rating: 4, justification: 'Clear debugging steps.' },
      solution_reasoning: { rating: 5, justification: 'Explained tradeoffs well.' },
      technical_communication: { rating: 4, justification: 'Structured answers.' },
    },
    created_at: '2026-11-12T10:00:00Z',
    updated_at: '2026-11-12T10:05:00Z',
    submitted_at: '2026-11-12T10:05:00Z',
  };

  let scorecardsCall = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: interviewApp });
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    if (url === '/applications/app-501/scorecards') {
      scorecardsCall += 1;
      if (scorecardsCall === 1) return Promise.resolve({ data: { items: [submittedCard], workflow_revision: 4 } });
      if (scorecardsCall === 2) return Promise.reject(httpError(503));
      return Promise.resolve({
        data: {
          items: [submittedCard],
          workflow_revision: 5,
        },
      });
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  client.post.mockResolvedValueOnce({
    data: {
      id: '65f1a2b3c4d5e6f7a8b9c0da',
      application_id: 'app-501',
      interviewer_id: interviewerId,
      version: 2,
      status: 'draft',
      previous_version_id: submittedCard.id,
      workflow_revision: 5,
    },
  });

  open('/staff/applications/app-501');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Load interview scorecards' }));
  const submittedTime = await screen.findByText(/Nov 12, 2026.*10:05/);
  expect(submittedTime.getAttribute('datetime')).toBe(submittedCard.submitted_at);
  await user.click(await screen.findByRole('button', { name: 'Reopen scorecard' }));

  expect(await screen.findByText(/Scorecard action could not be completed/)).toBeTruthy();
  expect(client.post).toHaveBeenCalledTimes(1);
  expect(screen.queryByRole('button', { name: 'Reopen scorecard' })).toBeNull();

  await user.click(screen.getByRole('button', { name: 'Load interview scorecards' }));
  expect(await screen.findByText(/Scorecard reopened as a new editable draft version/)).toBeTruthy();
  expect(client.post).toHaveBeenCalledTimes(1);
  expect(screen.queryByRole('button', { name: 'Reopen scorecard' })).toBeNull();
});

it('manages interviewer assignments, loads scorecards, and reopens a submitted scorecard (#93/#94)', async () => {
  const interviewApp = { ...sampleApplication, state: 'Technical Interview' as const, workflow_revision: 4 };
  const interviewerId = '65f1a2b3c4d5e6f7a8b9c0d1';
  let interviewerReads = 0;
  const concurrentInterviewerId = '65f1a2b3c4d5e6f7a8b9c0e3';
  const submittedCard = {
    id: '65f1a2b3c4d5e6f7a8b9c0d9',
    application_id: 'app-501',
    interviewer_id: interviewerId,
    format: 'versioned' as const,
    read_only: true, can_reopen: true,
    version: 1,
    status: 'submitted' as const,
    previous_version_id: null,
    criteria: {
      technical_knowledge: { rating: 4, justification: 'Solid Python design.' },
      problem_solving: { rating: 4, justification: 'Clear debugging steps.' },
      solution_reasoning: { rating: 5, justification: 'Explained tradeoffs well.' },
      technical_communication: { rating: 4, justification: 'Structured answers.' },
    },
    created_at: '2026-11-12T10:00:00Z',
    updated_at: '2026-11-12T10:05:00Z',
    submitted_at: '2026-11-12T10:05:00Z',
  };

  let scorecardsCall = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications') return Promise.resolve({ data: { items: [interviewApp], next_cursor: null } });
    if (url === '/applications/app-501') return Promise.resolve({ data: interviewApp });
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    if (url === '/applications/app-501/interviewers') {
      interviewerReads += 1;
      if (interviewerReads === 2) return Promise.reject(httpError(503));
      return Promise.resolve({ data: {
        application_id: 'app-501',
        interviewer_ids: interviewerReads === 1 ? [] : [concurrentInterviewerId],
        workflow_revision: interviewerReads === 1 ? 4 : 6,
      } });
    }
    if (url === '/applications/app-501/scorecards') {
      scorecardsCall += 1;
      return Promise.resolve({
        data: {
          items: [submittedCard],
          workflow_revision: scorecardsCall === 1 ? 6 : 7,
        },
      });
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  client.put.mockRejectedValueOnce(httpError(503)).mockResolvedValueOnce({
    data: { application_id: 'app-501', interviewer_ids: [interviewerId], workflow_revision: 5 },
  });
  client.post.mockResolvedValueOnce({
    data: {
      id: '65f1a2b3c4d5e6f7a8b9c0da',
      application_id: 'app-501',
      interviewer_id: interviewerId,
      version: 2,
      status: 'draft',
      previous_version_id: submittedCard.id,
      workflow_revision: 7,
    },
  });

  open('/staff/applications/app-501');
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();

  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: 'Manage interviewers' }));
  const input = await screen.findByLabelText<HTMLInputElement>(/Assigned interviewer user IDs/);
  await user.type(input, interviewerId);
  await user.click(screen.getByRole('button', { name: 'Save interviewers' }));
  await screen.findByRole('alert');
  await user.type(input, ', 65f1a2b3c4d5e6f7a8b9c0ee');
  expect(input.disabled).toBe(true);
  expect(input.value).toBe(interviewerId);
  await user.click(screen.getByRole('button', { name: 'Save interviewers' }));
  await screen.findByRole('alert');
  expect(input.disabled).toBe(true);
  await user.click(screen.getByRole('button', { name: 'Try again' }));
  expect(await screen.findByText('Interviewer assignments updated.')).toBeTruthy();
  expect(input.value).toBe(concurrentInterviewerId);
  expect(input.disabled).toBe(false);
  expect(client.put.mock.calls.map(call => call[1])).toEqual([client.put.mock.calls[0][1], client.put.mock.calls[0][1]]);
  expect(client.put).toHaveBeenCalledWith(
    '/applications/app-501/interviewers',
    expect.objectContaining({ expected_revision: 4, interviewer_ids: [interviewerId], operation_id: expect.any(String) }),
    expect.anything(),
  );

  await user.click(screen.getByRole('button', { name: 'Load interview scorecards' }));
  expect(await screen.findByText(/Solid Python design\./)).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Reopen scorecard' }));
  expect(await screen.findByText(/Scorecard reopened as a new editable draft version/)).toBeTruthy();
  expect(client.post).toHaveBeenCalledWith(
    `/applications/app-501/scorecards/${submittedCard.id}/reopen`,
    expect.objectContaining({ expected_revision: 6, operation_id: expect.any(String) }),
    expect.anything(),
  );
  expect(screen.queryByRole('button', { name: 'Reopen scorecard' })).toBeNull();

  await user.click(screen.getByRole('button', { name: 'Load interview scorecards' }));
  expect(await screen.findByText(/Solid Python design\./)).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Reopen scorecard' })).toBeNull();

  // Navigate away and return (remount LiveCandidateDetailContent): reopen suppression must survive remount (#94)
  await user.click(screen.getByRole('link', { name: /Back to applications/ }));
  const returnLink = await screen.findByRole('link', { name: 'Review candidate: Synthetic Candidate One' });
  await user.click(returnLink);
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Load interview scorecards' }));
  expect(await screen.findByText(/Solid Python design\./)).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Reopen scorecard' })).toBeNull();
  expect(client.post).toHaveBeenCalledTimes(1);
});

it('suppresses Reopen scorecard on a fresh mount when GET scorecards reports an existing replacement draft via superseded metadata (#94)', async () => {
  const interviewApp = { ...sampleApplication, state: 'Technical Interview' as const, workflow_revision: 6 };
  const submittedCard = {
    id: '65f1a2b3c4d5e6f7a8b9c0d9',
    application_id: 'app-501',
    interviewer_id: '65f1a2b3c4d5e6f7a8b9c0d1',
    format: 'versioned' as const,
    read_only: true, can_reopen: true,
    superseded: true,
    version: 1,
    status: 'submitted' as const,
    previous_version_id: null,
    criteria: {
      technical_knowledge: { rating: 4, justification: 'Solid Python design.' },
      problem_solving: { rating: 4, justification: 'Clear debugging steps.' },
      solution_reasoning: { rating: 5, justification: 'Explained tradeoffs well.' },
      technical_communication: { rating: 4, justification: 'Structured answers.' },
    },
    created_at: '2026-11-12T10:00:00Z',
    updated_at: '2026-11-12T10:05:00Z',
    submitted_at: '2026-11-12T10:05:00Z',
  };

  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: interviewApp });
    if (url === '/applications/app-501/assessment') return Promise.resolve({ data: completedAssessment });
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    if (url === '/applications/app-501/scorecards') {
      return Promise.resolve({ data: { items: [submittedCard], workflow_revision: 6 } });
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  open('/staff/applications/app-501');
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();

  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: 'Load interview scorecards' }));
  expect(await screen.findByText(/Solid Python design\./)).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Reopen scorecard' })).toBeNull();
});

it.each([false, true])('gates hiring manager transitions on the API permission (%s) (#93)', async canTransition => {
  const session = useAuth.getState().session!;
  useAuth.setState({ session: { ...session, user: { ...session.user, roles: ['hiring_manager'] } } });
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: { ...sampleApplication, can_transition: canTransition } });
    if (url.endsWith('/assessment')) return Promise.resolve({ data: completedAssessment });
    return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
  });
  open('/staff/applications/app-501');
  await screen.findByRole('heading', { name: 'Synthetic Candidate One' });
  expect(Boolean(screen.queryByRole('button', { name: 'Record stage transition' }))).toBe(canTransition);
});

it('replays the same responsible manager assignment after a lost response (#93)', async () => {
  const managerId = '65f1a2b3c4d5e6f7a8b9c0e2';
  const concurrentManagerId = '65f1a2b3c4d5e6f7a8b9c0e3';
  let managerReads = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    if (url === '/requisitions/job-101/responsible-managers') {
      managerReads += 1;
      if (managerReads === 2) return Promise.reject(httpError(503));
      return Promise.resolve({ data: {
        job_id: 'job-101', manager_ids: managerReads === 1 ? [] : [concurrentManagerId],
        workflow_revision: managerReads === 1 ? 0 : 2,
      } });
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  client.put.mockRejectedValueOnce(httpError(503)).mockResolvedValueOnce({
    data: { job_id: 'job-101', manager_ids: [managerId], workflow_revision: 1 },
  });

  open('/staff/jobs');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Responsible hiring managers: Backend Platform Engineer' }));
  const input = await screen.findByLabelText<HTMLInputElement>(/Hiring manager user IDs/);
  await user.type(input, managerId);
  await user.click(screen.getByRole('button', { name: 'Save responsible managers' }));
  await screen.findByRole('alert');
  await user.type(input, ', 65f1a2b3c4d5e6f7a8b9c0ee');
  expect(input.disabled).toBe(true);
  expect(input.value).toBe(managerId);
  await user.click(screen.getByRole('button', { name: 'Save responsible managers' }));
  await screen.findByRole('alert');
  expect(input.disabled).toBe(true);
  await user.click(screen.getByRole('button', { name: 'Reload managers' }));
  expect(await screen.findByText('Responsible hiring managers updated.')).toBeTruthy();
  expect(input.value).toBe(concurrentManagerId);
  expect(input.disabled).toBe(false);
  expect(client.put.mock.calls.map(call => call[1])).toEqual([client.put.mock.calls[0][1], client.put.mock.calls[0][1]]);
  expect(client.put).toHaveBeenCalledWith(
    '/requisitions/job-101/responsible-managers',
    expect.objectContaining({ expected_revision: 0, manager_ids: [managerId], operation_id: expect.any(String) }),
    expect.anything(),
  );
});

it.each([
  ['an unavailable', () => Promise.reject(httpError(503))],
  ['a malformed', () => Promise.resolve({ data: null })],
  ['an invalid-profile', () => Promise.resolve({ data: { ...completedAssessment, profile: null } })],
] as const)('keeps authorized application details available while retrying %s assessment', async (_case, failAssessment) => {
  const detailPath = '/applications/app-501';
  const assessmentPath = `${detailPath}/assessment`;
  let assessmentAttempts = 0;
  client.get.mockImplementation((url: string) => {
    if (url === detailPath) return Promise.resolve({ data: sampleApplication });
    if (url === assessmentPath) {
      assessmentAttempts += 1;
      return assessmentAttempts === 1
        ? failAssessment()
        : Promise.resolve({ data: completedAssessment });
    }
    return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
  });

  open(`/staff${detailPath}`);
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();
  expect((await screen.findByRole('alert')).textContent).toContain('The assessment could not be loaded.');
  expect(screen.getByText(sampleApplication.candidate.email)).toBeTruthy();
  expect(screen.queryByText(/86\/100/)).toBeNull();

  await userEvent.setup().click(screen.getByRole('button', { name: 'Retry assessment' }));
  expect(await screen.findByText(/86\/100/)).toBeTruthy();
  expect(client.get.mock.calls.filter(([path]) => path === detailPath)).toHaveLength(1);
  expect(assessmentAttempts).toBe(2);
});

it('clears the candidate details when the assessment request revokes the session', async () => {
  let revoke!: () => void;
  const assessment = new Promise((_resolve, reject) => {
    revoke = () => reject(httpError(401));
  });
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: sampleApplication });
    if (url === '/applications/app-501/assessment') return assessment;
    return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
  });

  open('/staff/applications/app-501');
  expect(await screen.findByText(sampleApplication.candidate.email)).toBeTruthy();
  // Reject only after the component has requested the assessment, so the rejection always has a handler.
  await waitFor(() => expect(client.get.mock.calls.some(([path]) => path === '/applications/app-501/assessment')).toBe(true));
  revoke();
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeTruthy();
  expect(screen.queryByText(sampleApplication.candidate.email)).toBeNull();
  expect(useAuth.getState().session).toBeNull();
});

it('renders the first application page while its continuation is still pending', async () => {
  let finishContinuation!: () => void;
  const continuation = new Promise(resolve => {
    finishContinuation = () => resolve({ data: { items: [secondApplication], next_cursor: null } });
  });
  client.get.mockImplementation((url: string, config) => {
    if (url === '/applications') {
      return config?.params?.cursor ? continuation : Promise.resolve({
        data: { items: [sampleApplication], next_cursor: 'page-two' },
      });
    }
    return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
  });

  open();
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();
  expect(screen.queryByText('Synthetic Candidate Two')).toBeNull();

  finishContinuation();
  expect(await screen.findByText('Synthetic Candidate Two')).toBeTruthy();
  expect(screen.getAllByText('Synthetic Candidate One')).toHaveLength(1);
});

it('keeps successful filtered rows and retries only the failed continuation', async () => {
  let continuationAttempts = 0;
  client.get.mockImplementation((url: string, config) => {
    if (url !== '/applications') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    if (config?.params?.cursor) {
      continuationAttempts += 1;
      return continuationAttempts === 1
        ? Promise.reject(httpError(503))
        : Promise.resolve({ data: { items: [secondApplication], next_cursor: null } });
    }
    return Promise.resolve({
      data: { items: [sampleApplication], next_cursor: config?.params?.state ? 'page-two' : null },
    });
  });

  open();
  await screen.findByText('Synthetic Candidate One');
  const user = userEvent.setup();
  await user.selectOptions(screen.getByLabelText('Stage'), 'Screened');
  await screen.findByRole('alert');
  expect(screen.getByText('Synthetic Candidate One')).toBeTruthy();

  await user.click(screen.getByRole('button', { name: 'Try again' }));
  expect(await screen.findByText('Synthetic Candidate Two')).toBeTruthy();
  expect(screen.getAllByText('Synthetic Candidate One')).toHaveLength(1);
  expect(client.get.mock.calls.filter(([path]) => path === '/applications').map(([, config]) => config?.params)).toEqual([
    undefined,
    { state: 'Screened' },
    { state: 'Screened', cursor: 'page-two' },
    { state: 'Screened', cursor: 'page-two' },
  ]);
});

it('removes already loaded application rows when the continuation is forbidden', async () => {
  let deny!: () => void;
  const continuation = new Promise((_resolve, reject) => {
    deny = () => reject(httpError(403));
  });
  client.get.mockImplementation((url: string, config) => {
    if (url !== '/applications') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    return config?.params?.cursor ? continuation : Promise.resolve({
      data: { items: [sampleApplication], next_cursor: 'page-two' },
    });
  });

  open();
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();
  deny();
  expect(await screen.findByText('You do not have permission to view candidate applications.')).toBeTruthy();
  expect(screen.queryByText('Synthetic Candidate One')).toBeNull();
  expect(screen.queryByLabelText('Stage')).toBeNull();
});

it('cancels a pending continuation when a new filter replaces its results', async () => {
  let finishContinuation!: () => void;
  const continuation = new Promise(resolve => {
    finishContinuation = () => resolve({ data: { items: [secondApplication], next_cursor: null } });
  });
  client.get.mockImplementation((url: string, config) => {
    if (url !== '/applications') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    if (config?.params?.cursor) return continuation;
    return Promise.resolve({ data: config?.params?.state
      ? { items: [], next_cursor: null }
      : { items: [sampleApplication], next_cursor: 'page-two' },
    });
  });

  open();
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();
  const pendingCall = client.get.mock.calls.find(([path, config]) => path === '/applications' && config?.params?.cursor);
  await userEvent.setup().selectOptions(screen.getByLabelText('Stage'), 'Offer');
  expect(await screen.findByText('No applications match these filters.')).toBeTruthy();

  expect(pendingCall?.[1].signal.aborted).toBe(true);
  await act(async () => finishContinuation());
  expect(screen.queryByText('Synthetic Candidate One')).toBeNull();
  expect(screen.queryByText('Synthetic Candidate Two')).toBeNull();
});

it('loads all paginated /applications pages and applies server-side job_id/state filters (PR #63 / #86)', async () => {
  const secondJob = { ...sampleJob, id: 'job-202', title: 'Platform Security Engineer' };
  const firstPage = Array.from({ length: 20 }, (_, index) => ({
    ...sampleApplication,
    id: `app-${String(index + 1).padStart(3, '0')}`,
    job_id: index === 0 ? 'job-202' : 'job-101',
    state: 'Applied' as const,
    candidate: { full_name: `Early Candidate ${index + 1}`, email: `early${index + 1}@example.test` },
  }));
  const newestApplication = {
    ...sampleApplication,
    id: 'app-021',
    job_id: 'job-101',
    state: 'Screened' as const,
    candidate: { full_name: 'Twenty First Candidate', email: 'candidate21@example.test' },
  };
  const allApps = [...firstPage, newestApplication];

  client.get.mockImplementation((url: string, config?: { params?: { cursor?: string; job_id?: string; state?: string } }) => {
    if (url === '/applications') {
      const params = config?.params;
      if (params?.job_id || params?.state) {
        const filtered = allApps.filter(
          item =>
            (!params.job_id || item.job_id === params.job_id) &&
            (!params.state || item.state === params.state),
        );
        return Promise.resolve({
          data: { items: filtered, filters: { ...(params.job_id ? { job_id: params.job_id } : {}), ...(params.state ? { state: params.state } : {}) }, next_cursor: null },
        });
      }
      if (!params?.cursor) {
        return Promise.resolve({ data: { items: firstPage, filters: {}, next_cursor: 'app-020' } });
      }
      if (params.cursor === 'app-020') {
        return Promise.resolve({ data: { items: [newestApplication], filters: {}, next_cursor: null } });
      }
    }
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob, secondJob], next_cursor: null } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  open('/staff/applications');
  expect(await screen.findByText('Twenty First Candidate')).toBeTruthy();

  const user = userEvent.setup();
  await user.selectOptions(screen.getByLabelText('Stage'), 'Screened');
  expect(await screen.findByText('Twenty First Candidate')).toBeTruthy();
  expect(screen.queryByText('Early Candidate 1')).toBeNull();
  expect(client.get).toHaveBeenCalledWith(
    '/applications',
    expect.objectContaining({ params: { state: 'Screened' } }),
  );

  await user.selectOptions(screen.getByLabelText('Role'), 'job-101');
  expect(await screen.findByText('Twenty First Candidate')).toBeTruthy();
  expect(client.get).toHaveBeenCalledWith(
    '/applications',
    expect.objectContaining({ params: { job_id: 'job-101', state: 'Screened' } }),
  );

  const roleSelect = screen.getByLabelText('Role') as HTMLSelectElement;
  expect(Array.from(roleSelect.options).map(option => option.value)).toEqual(['', 'job-101', 'job-202']);

  const detailLink = screen.getByRole('link', { name: 'Review candidate: Twenty First Candidate' });
  expect(detailLink.getAttribute('href')).toBe('/staff/applications/app-021');
});

it.each([
  ['missing', undefined],
  ['empty', ''],
  ['non-string', 123],
  ['overlong', '1234567890123456789012345'],
])('rejects a page when its continuation cursor is %s', async (_kind, cursor) => {
  client.get.mockResolvedValueOnce({
    data: { items: [sampleApplication], filters: {}, ...(cursor === undefined ? {} : { next_cursor: cursor }) },
  });
  client.get.mockResolvedValue({ data: { items: [secondApplication], filters: {}, next_cursor: null } });

  await expect(getStaffApplicationPage(new AbortController().signal)).rejects.toMatchObject({
    kind: 'unavailable',
  });
  expect(client.get).toHaveBeenCalledTimes(1);
});

it('keeps the first page and stops when the continuation repeats its cursor', async () => {
  client.get.mockImplementation((url: string) => {
    if (url === '/applications') return Promise.resolve({ data: { items: [sampleApplication], next_cursor: 'next-page' } });
    return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
  });

  open();
  expect(await screen.findByText('Some applications could not be loaded.')).toBeTruthy();
  expect(screen.getAllByText('Synthetic Candidate One')).toHaveLength(1);
  expect(client.get.mock.calls.filter(([path]) => path === '/applications')).toHaveLength(2);
});

it('keeps the first page when the next page contains a malformed row', async () => {
  client.get.mockImplementation((url: string, config) => {
    if (url !== '/applications') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    return config?.params?.cursor
      ? Promise.resolve({ data: { items: [{ ...secondApplication, candidate: null }], next_cursor: null } })
      : Promise.resolve({ data: { items: [sampleApplication], next_cursor: 'next-page' } });
  });

  open();
  expect(await screen.findByText('Some applications could not be loaded.')).toBeTruthy();
  expect(screen.getByText('Synthetic Candidate One')).toBeTruthy();
  expect(screen.queryByText('Synthetic Candidate Two')).toBeNull();
});

it('recovers from a failed filtered request by clearing the filter', async () => {
  client.get.mockImplementation((url: string, config?: { params?: { state?: string } }) => {
    if (url === '/applications' && config?.params?.state) return Promise.reject(httpError(503));
    if (url === '/applications') {
      return Promise.resolve({ data: { items: [sampleApplication], filters: {}, next_cursor: null } });
    }
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  open();
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();

  const user = userEvent.setup();
  await user.selectOptions(screen.getByLabelText('Stage'), 'Screened');
  expect(await screen.findByText('Applications could not be loaded right now.')).toBeTruthy();
  expect(screen.queryByText('Synthetic Candidate One')).toBeNull();

  await user.selectOptions(screen.getByLabelText('Stage'), '');
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();
});

it('recovers job labels and options on a full refresh after the initial job lookup fails', async () => {
  const anotherJob = { ...sampleJob, id: 'job-never-applied', title: 'Synthetic Role Without Applications' };
  let jobLookups = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/requisitions') {
      jobLookups += 1;
      return jobLookups === 1
        ? Promise.reject(httpError(503))
        : Promise.resolve({ data: { items: [sampleJob, anotherJob], next_cursor: null } });
    }
    return Promise.resolve({ data: { items: [sampleApplication], next_cursor: null } });
  });

  open();
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();
  expect(screen.queryByRole('option', { name: anotherJob.title })).toBeNull();
  await userEvent.setup().click(screen.getByRole('button', { name: 'Refresh applications' }));
  expect(await screen.findByRole('option', { name: anotherJob.title })).toBeTruthy();
  expect(jobLookups).toBe(2);
});

it('clears private requisition titles after a refresh is denied access to requisitions', async () => {
  const draftJob = { ...sampleJob, id: 'job-private', title: 'Synthetic Private Role', status: 'draft' };
  let allowRequisitions = true;
  client.get.mockImplementation((url: string) => {
    if (url === '/requisitions') {
      return allowRequisitions
        ? Promise.resolve({ data: { items: [draftJob], next_cursor: null } })
        : Promise.reject(httpError(403));
    }
    return Promise.resolve({ data: { items: [sampleApplication], next_cursor: null } });
  });

  open();
  expect(await screen.findByRole('option', { name: draftJob.title })).toBeTruthy();
  allowRequisitions = false;
  await userEvent.setup().click(screen.getByRole('button', { name: 'Refresh applications' }));

  await waitFor(() => expect(screen.queryByRole('option', { name: draftJob.title })).toBeNull());
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();
});


it('preserves an uncertain transition through candidate refresh (#93)', async () => {
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: sampleApplication });
    if (url.endsWith('/assessment')) return Promise.resolve({ data: completedAssessment });
    return Promise.resolve({ data: { items: [sampleJob] } });
  });
  client.post.mockRejectedValue(httpError(503));
  open('/staff/applications/app-501');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Record stage transition' }));
  await screen.findByText(/Transition could not be confirmed/);
  const original = client.post.mock.calls[0][1];
  await user.click(screen.getByRole('button', { name: 'Reload candidate details' }));
  await user.click(await screen.findByRole('button', { name: 'Record stage transition' }));
  expect(client.post.mock.calls[1][1]).toEqual(original);
});

it('keeps an uncertain reopen when another card is clicked or details refresh (#94)', async () => {
  const cards = ['card-a', 'card-b'].map((id, index) => ({
    id, application_id: 'app-501', interviewer_id: 'interviewer-' + index,
    format: 'versioned', read_only: true, can_reopen: true, version: 1,
    status: 'submitted', previous_version_id: null, criteria: {},
    created_at: sampleApplication.created_at, updated_at: sampleApplication.updated_at,
  }));
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: { ...sampleApplication, state: 'Technical Interview' } });
    if (url.endsWith('/scorecards')) return Promise.resolve({ data: { items: cards, workflow_revision: 2 } });
    if (url.endsWith('/assessment')) return Promise.resolve({ data: completedAssessment });
    return Promise.resolve({ data: { items: [sampleJob] } });
  });
  client.post.mockRejectedValue(httpError(503));
  open('/staff/applications/app-501');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Load interview scorecards' }));
  await user.click((await screen.findAllByRole('button', { name: 'Reopen scorecard' }))[0]);
  await screen.findByText(/Scorecard action could not be completed/);
  const original = client.post.mock.calls[0];
  await user.click(screen.getAllByRole('button', { name: 'Reopen scorecard' })[1]);
  expect(client.post).toHaveBeenCalledTimes(1);
  await user.click(screen.getAllByRole('button', { name: 'Reopen scorecard' })[0]);
  expect(client.post.mock.calls[1][1]).toEqual(original[1]);
  cards.forEach(card => { card.can_reopen = false; });
  await user.click(screen.getByRole('button', { name: 'Load interview scorecards' }));
  await waitFor(() => expect(screen.queryByRole('button', { name: 'Reopen scorecard' })).toBeNull());
  await user.click(screen.getByRole('button', { name: 'Retry unconfirmed reopening' }));
  expect(client.post.mock.calls[2][1]).toEqual(original[1]);
});

it('keeps submitted history without offering reopen after assignment revocation (#94)', async () => {
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: { ...sampleApplication, state: 'Technical Interview' } });
    if (url.endsWith('/scorecards')) return Promise.resolve({ data: { workflow_revision: 2, items: [{
      id: 'card-revoked', application_id: 'app-501', interviewer_id: 'former-interviewer',
      format: 'versioned', read_only: true, can_reopen: false, version: 1, status: 'submitted',
      previous_version_id: null, criteria: {}, created_at: sampleApplication.created_at, updated_at: sampleApplication.updated_at,
    }] } });
    if (url.endsWith('/assessment')) return Promise.resolve({ data: completedAssessment });
    return Promise.resolve({ data: { items: [sampleJob] } });
  });
  open('/staff/applications/app-501');
  await userEvent.setup().click(await screen.findByRole('button', { name: 'Load interview scorecards' }));
  await screen.findByText(/Interviewer: former-interviewer/);
  expect(screen.queryByRole('button', { name: 'Reopen scorecard' })).toBeNull();
});


it('requires current state before a new transition after a conflict (#93)', async () => {
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: sampleApplication });
    if (url.endsWith('/assessment')) return Promise.resolve({ data: completedAssessment });
    return Promise.resolve({ data: { items: [sampleJob] } });
  });
  client.post.mockRejectedValue(httpError(409));
  open('/staff/applications/app-501');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Record stage transition' }));
  await screen.findByText(/Application state or revision changed concurrently/);
  expect(screen.getByRole('button', { name: 'Record stage transition' })).toHaveProperty('disabled', true);
});


it.each(['managers', 'interviewers'] as const)('requires a current assignment read after a %s conflict (#93/#94)', async kind => {
  const isManager = kind === 'managers';
  client.get.mockImplementation((url: string) => {
    if (url.endsWith('/responsible-managers')) return Promise.resolve({ data: { manager_ids: [], workflow_revision: 2 } });
    if (url.endsWith('/interviewers')) return Promise.resolve({ data: { interviewer_ids: [], workflow_revision: 2 } });
    if (url === '/applications/app-501') return Promise.resolve({ data: { ...sampleApplication, state: 'Technical Interview' } });
    if (url.endsWith('/assessment')) return Promise.resolve({ data: completedAssessment });
    return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
  });
  client.put.mockRejectedValue(httpError(409));
  open(isManager ? '/staff/jobs' : '/staff/applications/app-501');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: isManager ? 'Responsible hiring managers: Backend Platform Engineer' : 'Manage interviewers' }));
  const input = await screen.findByLabelText<HTMLInputElement>(isManager ? /Hiring manager user IDs/ : /Assigned interviewer user IDs/);
  await user.type(input, '65f1a2b3c4d5e6f7a8b9c0e2');
  const save = screen.getByRole('button', { name: isManager ? 'Save responsible managers' : 'Save interviewers' });
  await user.click(save);
  await screen.findByRole('alert');
  expect(input.disabled).toBe(true);
  expect(save).toHaveProperty('disabled', true);
  await user.click(screen.getByRole('button', { name: isManager ? 'Reload managers' : 'Try again' }));
  await waitFor(() => expect(input.disabled).toBe(false));
  expect(input.value).toBe('');
  expect(client.put).toHaveBeenCalledTimes(1);
});


it.each(['Offer', 'Rejected'] as const)('keeps uncertain %s confirmation reachable after a terminal-state refresh (#93)', async target => {
  let moved = false;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: { ...sampleApplication, state: moved ? target : 'Technical Interview', workflow_revision: moved ? 3 : 2 } });
    if (url.endsWith('/assessment')) return Promise.resolve({ data: completedAssessment });
    return Promise.resolve({ data: { items: [sampleJob] } });
  });
  client.post.mockImplementationOnce(() => { moved = true; return Promise.reject(httpError(503)); })
    .mockResolvedValueOnce({ data: { ...sampleApplication, state: target, workflow_revision: 3 } });
  open('/staff/applications/app-501');
  const user = userEvent.setup();
  await user.selectOptions(await screen.findByLabelText('Next pipeline stage'), target);
  await user.click(screen.getByRole('button', { name: 'Record stage transition' }));
  await screen.findByText(/Transition could not be confirmed/);
  const original = client.post.mock.calls[0][1];
  await user.click(screen.getByRole('button', { name: 'Reload candidate details' }));
  await user.click(await screen.findByRole('button', { name: 'Retry unconfirmed transition' }));
  await screen.findByText('Pipeline stage updated.');
  expect(client.post.mock.calls[1][1]).toEqual(original);
  expect(screen.queryByRole('button', { name: 'Retry unconfirmed transition' })).toBeNull();
});

// Synthetic Phase A responses from #186 at 47fb358; not backend acceptance.
function historyResponse(status = 'processing') {
  return {
    application_id: 'app-501', job_id: 'job-101', advisory_only: true,
    run_id: 'new-run', created_at: '2026-11-21T10:00:00Z', processing_status: status,
    latest_run: { run_id: 'new-run', run_kind: 'reanalysis', processing_status: status,
      anomaly_code: status === 'failed' ? 'PROCESSING_INTERRUPTED' : null,
      requested_at: '2026-11-21T10:00:00Z', finished_at: status === 'failed' ? '2026-11-21T10:01:00Z' : null },
    last_successful: { state: 'available', unavailable_reason: null,
      run_id: completedAssessment.run_id, result_date: '2026-11-10T09:17:00Z',
      processing_status: 'completed', is_latest: false,
      provenance: { resume_version_is_current: true, job_criteria_is_current: false },
      assessment: completedAssessment },
  };
}
function mockHistoryResponse(response: unknown) {
  client.get.mockImplementation((url: string) => Promise.resolve({ data:
    url === '/applications/app-501' ? sampleApplication : url.endsWith('/assessment') ? response : { items: [sampleJob], next_cursor: null } }));
}
it.each(['pending', 'processing', 'failed'])('keeps a dated result separate from a newer %s run (#92)', async status => {
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  mockHistoryResponse(historyResponse(status));
  open('/staff/applications/app-501');
  expect(await screen.findByText('86/100')).toBeTruthy();
  expect(screen.getByText('Last published assessment')).toBeTruthy();
  expect(screen.getByText('2026-11-10T09:17:00Z').getAttribute('datetime')).toBe('2026-11-10T09:17:00Z');
  expect(screen.getByText('Latest analysis')).toBeTruthy();
  expect(screen.getByText('new-run')).toBeTruthy();
  expect(screen.getByText(status[0].toUpperCase() + status.slice(1))).toBeTruthy();
  expect(screen.getByText('Older input version')).toBeTruthy();
  expect(storage).not.toHaveBeenCalled();
  expect(client.post).not.toHaveBeenCalled();
});
it.each(['none', 'unavailable'])('hides stale top-level content for %s history (#92)', async state => {
  mockHistoryResponse({ ...completedAssessment, ...historyResponse(), last_successful: { state, unavailable_reason: state === 'unavailable' ? 'schema_mismatch' : null } });
  open('/staff/applications/app-501');
  expect(await screen.findByText(state === 'none' ? 'No published assessment is available.' : 'The published assessment could not be verified.')).toBeTruthy();
  expect(screen.getByText('Processing')).toBeTruthy();
  expect(screen.queryByText('86/100')).toBeNull();
  expect(screen.queryByText('FastAPI')).toBeNull();
  expect(screen.queryByText('Failed')).toBeNull();
});
it('waits before a run exists without inventing provenance (#92)', async () => {
  mockHistoryResponse({ ...historyResponse('pending'), run_id: 'not-started', latest_run: null, last_successful: { state: 'none', unavailable_reason: null } });
  open('/staff/applications/app-501');
  expect(await screen.findByText('No published assessment is available.')).toBeTruthy();
  expect(screen.getByText('Resume analysis is queued. Human review can continue.')).toBeTruthy();
});
it('selects published uncertainty and hides its rating (#92)', async () => {
  const r = historyResponse('uncertain');
  mockHistoryResponse({ ...r, latest_run: { ...r.latest_run, anomaly_code: 'LOW_CONFIDENCE', finished_at: '2026-11-21T10:02:00Z' },
    last_successful: { ...r.last_successful, run_id: 'new-run', processing_status: 'uncertain', is_latest: true, result_date: '2026-11-21T10:02:00Z',
      assessment: { ...completedAssessment, run_id: 'new-run', processing_status: 'uncertain', uncertainty: 'Synthetic published uncertainty.', anomaly_code: 'LOW_CONFIDENCE' } } });
  open('/staff/applications/app-501');
  expect(await screen.findByText('Synthetic published uncertainty.')).toBeTruthy();
  expect(screen.getByText('2026-11-21T10:02:00Z')).toBeTruthy();
  expect(screen.queryByText('86/100')).toBeNull();
  expect(screen.queryByText('Latest analysis')).toBeNull();
});
it('localizes unknown provenance without claiming a match (#92)', async () => {
  useLanguage.setState({ language: 'tr' });
  const r = historyResponse();
  mockHistoryResponse({ ...r, last_successful: { ...r.last_successful, provenance: { resume_version_is_current: null, job_criteria_is_current: null } } });
  open('/staff/applications/app-501');
  expect(await screen.findByText('Son yayımlanan değerlendirme')).toBeTruthy();
  expect(screen.getAllByText('Girdi sürümü kaydedilmemiş veya güncel sürüm kullanılamıyor.')).toHaveLength(2);
  expect(screen.queryByText('Güncel girdi sürümü')).toBeNull();
});
it.each(['application', 'job', 'run', 'date', 'calendarDate', 'provenance', 'profile', 'is_latest'])('rejects invalid %s in history safely (#92)', async field => {
  const r = historyResponse();
  const changes = {
    application: { assessment: { ...completedAssessment, application_id: 'other-app' } },
    job: { assessment: { ...completedAssessment, job_id: 'other-job' } },
    run: { run_id: 'wrong-run' }, date: { result_date: 'not-a-date' }, provenance: { provenance: { resume_version_is_current: true } },
    calendarDate: { result_date: '2026-02-30T09:17:00Z' },
    profile: { assessment: { ...completedAssessment, profile: null } }, is_latest: { is_latest: true },
  };
  mockHistoryResponse({ ...r, last_successful: { ...r.last_successful, ...changes[field as keyof typeof changes] } });
  open('/staff/applications/app-501');
  expect(await screen.findByText('The assessment could not be loaded.')).toBeTruthy();
  expect(screen.queryByText('86/100')).toBeNull();
  expect(screen.getByText(sampleApplication.candidate.email)).toBeTruthy();
});

it.each(['missingLatest', 'missingResult', 'runMismatch', 'statusMismatch', 'unknownState', 'emptyRun'])('rejects incomplete or inconsistent %s metadata (#92)', async field => {
  const r = historyResponse();
  const changes = {
    missingLatest: { latest_run: undefined }, missingResult: { last_successful: undefined },
    runMismatch: { latest_run: { ...r.latest_run, run_id: 'other-run' } },
    statusMismatch: { latest_run: { ...r.latest_run, processing_status: 'failed' } },
    unknownState: { last_successful: { state: 'unknown' } },
    emptyRun: { run_id: '', latest_run: { ...r.latest_run, run_id: '' } },
  };
  mockHistoryResponse({ ...r, ...changes[field as keyof typeof changes] });
  open('/staff/applications/app-501');
  expect(await screen.findByText('The assessment could not be loaded.')).toBeTruthy();
  expect(screen.queryByText('86/100')).toBeNull();
});

it('retries an unavailable published result without changing the latest run (#92)', async () => {
  let attempts = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-501') return Promise.resolve({ data: sampleApplication });
    if (url.endsWith('/assessment')) return Promise.resolve({ data: ++attempts === 1
      ? { ...historyResponse(), last_successful: { state: 'unavailable', unavailable_reason: 'reference_missing' } }
      : historyResponse() });
    return Promise.resolve({ data: { items: [sampleJob] } });
  });
  open('/staff/applications/app-501');
  expect(await screen.findByText('The published assessment could not be verified.')).toBeTruthy();
  await userEvent.setup().click(screen.getByRole('button', { name: 'Retry assessment' }));
  expect(await screen.findByText('86/100')).toBeTruthy();
  expect(screen.getByText('Processing')).toBeTruthy();
  expect(client.get.mock.calls.filter(([url]) => url.endsWith('/assessment'))).toHaveLength(2);
  expect(client.post).not.toHaveBeenCalled();
});
