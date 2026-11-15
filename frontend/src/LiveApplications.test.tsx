import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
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

it('uses public /jobs lookup instead of recruiter-only /requisitions when signed in as hiring_manager', async () => {
  const session = useAuth.getState().session!;
  useAuth.setState({
    session: { ...session, user: { ...session.user, roles: ['hiring_manager'] } },
  });
  client.get.mockImplementation((url: string) => {
    if (url === '/applications') return Promise.resolve({ data: { items: [sampleApplication], filters: {} } });
    if (url === '/jobs') return Promise.resolve({ data: { items: [sampleJob] } });
    return Promise.reject(httpError(403));
  });

  open('/staff/applications');
  expect(await screen.findByText('Synthetic Candidate One')).toBeTruthy();
  expect(client.get).toHaveBeenCalledWith('/jobs', expect.anything());
  expect(client.get).not.toHaveBeenCalledWith('/requisitions', expect.anything());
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
  expect(screen.getByText('Advisory only')).toBeTruthy();
  expect(screen.getByText(/86\/100/)).toBeTruthy();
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
  expect(screen.getByText(/Diagnostic code: LOW_CONFIDENCE/)).toBeTruthy();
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
  const signal = client.get.mock.calls[0][1].signal as AbortSignal;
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
  expect(appGetCount).toBe(2);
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
    read_only: true,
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
  const submittedCard = {
    id: '65f1a2b3c4d5e6f7a8b9c0d9',
    application_id: 'app-501',
    interviewer_id: interviewerId,
    format: 'versioned' as const,
    read_only: true,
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
      return Promise.resolve({ data: { application_id: 'app-501', interviewer_ids: [], workflow_revision: 4 } });
    }
    if (url === '/applications/app-501/scorecards') {
      scorecardsCall += 1;
      return Promise.resolve({
        data: {
          items: [submittedCard],
          workflow_revision: scorecardsCall === 1 ? 5 : 6,
        },
      });
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  client.put.mockResolvedValueOnce({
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
      workflow_revision: 6,
    },
  });

  open('/staff/applications/app-501');
  expect(await screen.findByRole('heading', { name: 'Synthetic Candidate One' })).toBeTruthy();

  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: 'Manage interviewers' }));
  const input = await screen.findByLabelText(/Assigned interviewer user IDs/);
  await user.type(input, interviewerId);
  await user.click(screen.getByRole('button', { name: 'Save interviewers' }));
  expect(await screen.findByText('Interviewer assignments updated.')).toBeTruthy();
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
    expect.objectContaining({ expected_revision: 5, operation_id: expect.any(String) }),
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
    read_only: true,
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

it('assigns responsible hiring managers on /staff/jobs for a recruiter (#93)', async () => {
  const managerId = '65f1a2b3c4d5e6f7a8b9c0e2';
  client.get.mockImplementation((url: string) => {
    if (url === '/requisitions') return Promise.resolve({ data: { items: [sampleJob], next_cursor: null } });
    if (url === '/requisitions/job-101/responsible-managers') {
      return Promise.resolve({ data: { job_id: 'job-101', manager_ids: [], workflow_revision: 0 } });
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  client.put.mockResolvedValueOnce({
    data: { job_id: 'job-101', manager_ids: [managerId], workflow_revision: 1 },
  });

  open('/staff/jobs');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Responsible hiring managers: Backend Platform Engineer' }));
  const input = await screen.findByLabelText(/Hiring manager user IDs/);
  await user.type(input, managerId);
  await user.click(screen.getByRole('button', { name: 'Save responsible managers' }));
  expect(await screen.findByText('Responsible hiring managers updated.')).toBeTruthy();
  expect(client.put).toHaveBeenCalledWith(
    '/requisitions/job-101/responsible-managers',
    expect.objectContaining({ expected_revision: 0, manager_ids: [managerId], operation_id: expect.any(String) }),
    expect.anything(),
  );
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
