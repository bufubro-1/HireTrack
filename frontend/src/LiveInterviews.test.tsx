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

const interviewerUserId = '65f1a2b3c4d5e6f7a8b9c0d1';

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

const interviewApplication = {
  id: 'app-701',
  workflow_revision: 3,
  job_id: 'job-101',
  candidate: {
    full_name: 'Assigned Interview Candidate',
    email: 'assigned.candidate@example.test',
  },
  state: 'Technical Interview' as const,
  created_at: '2026-11-12T09:00:00Z',
  updated_at: '2026-11-12T09:10:00Z',
  processing_status: 'completed' as const,
};

beforeEach(() => {
  client.get.mockReset();
  client.post.mockReset();
  client.put.mockReset();
  client.patch.mockReset();
  useAuth.setState({
    session: {
      user: {
        id: interviewerUserId,
        email: 'interviewer@example.test',
        display_name: 'Live Interviewer',
        roles: ['interviewer'],
        active: true,
      },
      token: 'interviewer-token',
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

function open(path = '/interviews') {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App/>
    </MemoryRouter>,
  );
}

it('lists assigned live interviews in Technical Interview and opens the scorecard (#94)', async () => {
  client.get.mockImplementation((url: string) => {
    if (url === '/applications') return Promise.resolve({ data: { items: [interviewApplication], filters: {}, next_cursor: null } });
    if (url === '/jobs') return Promise.resolve({ data: { items: [sampleJob] } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  open('/interviews');
  expect(await screen.findByText('Assigned Interview Candidate')).toBeTruthy();
  expect(screen.getByText('Backend Platform Engineer')).toBeTruthy();
  expect(screen.getByRole('link', { name: 'Open scorecard' })).toBeTruthy();
});

it('requests only the signed-in interviewer’s assignments when the user is also a recruiter (#94)', async () => {
  const session = useAuth.getState().session!;
  useAuth.setState({ session: { ...session, user: { ...session.user, roles: ['interviewer', 'recruiter'] } } });
  const unassignedApplication = {
    ...interviewApplication,
    id: 'app-702',
    candidate: { full_name: 'Unassigned Interview Candidate', email: 'unassigned@example.test' },
  };
  client.get.mockImplementation((url: string, config?: { params?: { scope?: string } }) => {
    if (url === '/applications') {
      const items = config?.params?.scope === 'assigned'
        ? [interviewApplication]
        : [interviewApplication, unassignedApplication];
      return Promise.resolve({ data: { items, filters: config?.params ?? {}, next_cursor: null } });
    }
    if (url === '/jobs') return Promise.resolve({ data: { items: [sampleJob] } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  open('/interviews');
  expect(await screen.findByText('Assigned Interview Candidate')).toBeTruthy();
  expect(screen.queryByText('Unassigned Interview Candidate')).toBeNull();
});

it.each(['before navigation', 'after opening'] as const)('blocks the dual-role scorecard editor when an assignment is revoked %s (#94)', async when => {
  const session = useAuth.getState().session!;
  useAuth.setState({ session: { ...session, user: { ...session.user, roles: ['interviewer', 'recruiter'] } } });
  const detailPath = '/applications/app-701';
  client.get.mockImplementation((url: string, config?: { params?: { scope?: string } }) => {
    if (url === detailPath) {
      if (when === 'before navigation' && config?.params?.scope === 'assigned') return Promise.reject(httpError(404));
      return Promise.resolve({ data: interviewApplication });
    }
    if (url === `${detailPath}/scorecards`) return Promise.resolve({ data: { items: [], workflow_revision: 3 } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  client.post.mockRejectedValueOnce(httpError(403));

  open('/interviews/app-701/scorecard');
  if (when === 'after opening') {
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Save draft' }));
  }
  await screen.findByText('You cannot access this assigned interview.');
  expect(screen.queryByRole('button', { name: 'Save draft' })).toBeNull();
  expect(screen.queryByLabelText(/Technical knowledge — Written justification/)).toBeNull();
});

it.each(['create', 'update'] as const)('preserves an uncertain draft %s until identical replay (#94)', async operation => {
  const criteria = { technical_knowledge: { rating: 4, justification: 'Reviewed API design.' } };
  const draft = {
    id: 'card-701', application_id: 'app-701', interviewer_id: interviewerUserId,
    format: 'versioned', read_only: false, version: 1, status: 'draft', previous_version_id: null,
    criteria,
  };
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-701') return Promise.resolve({ data: interviewApplication });
    return Promise.resolve({ data: { items: operation === 'update' ? [draft] : [], workflow_revision: 3 } });
  });
  const write = operation === 'update' ? client.patch : client.post;
  write.mockRejectedValueOnce(httpError(503)).mockResolvedValueOnce({ data: { ...draft, workflow_revision: 4 } });

  open('/interviews/app-701/scorecard');
  const justification = await screen.findByLabelText<HTMLTextAreaElement>('Technical knowledge — Written justification');
  const rating = screen.getByLabelText<HTMLSelectElement>('Technical knowledge — Rating (1–5)');
  const save = screen.getByRole('button', { name: 'Save draft' });
  const submit = screen.getByRole('button', { name: 'Submit scorecard' });
  const user = userEvent.setup();
  if (operation === 'create') await user.selectOptions(rating, '4');
  await user.clear(justification);
  await user.type(justification, 'Updated design feedback.');
  await user.click(save);
  await screen.findByText(/Scorecard action could not be confirmed/);

  await user.type(justification, ' New edit');
  await user.selectOptions(rating, '5');
  expect(justification.value).toBe('Updated design feedback.');
  expect(rating.value).toBe('4');
  expect(submit).toHaveProperty('disabled', true);
  expect(screen.getByRole('button', { name: 'Reload scorecard' })).toHaveProperty('disabled', true);
  client.get.mockResolvedValueOnce({ data: interviewApplication }).mockResolvedValueOnce({
    data: { items: [{ ...draft, criteria: { technical_knowledge: { rating: 4, justification: justification.value } } }], workflow_revision: 4 },
  });
  await user.click(save);
  await screen.findByText('Scorecard draft saved.');

  expect(write).toHaveBeenCalledTimes(2);
  expect(write.mock.calls[1].slice(0, 2)).toEqual(write.mock.calls[0].slice(0, 2));
  expect(justification.value).toBe('Updated design feedback.');
  await user.type(justification, ' New edit');
  expect(justification.value).toBe('Updated design feedback. New edit');
});

it('creates a partial 4-criterion draft, validates all 4 criteria on submit, replays 503 submit, and refreshes GET scorecards (#94)', async () => {
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  const cardId = '65f1a2b3c4d5e6f7a8b9c0f1';

  const partialDraftCard = {
    id: cardId,
    application_id: 'app-701',
    interviewer_id: interviewerUserId,
    format: 'versioned' as const,
    read_only: false,
    version: 1,
    status: 'draft' as const,
    previous_version_id: null,
    criteria: {
      technical_knowledge: { rating: 4, justification: 'Strong API design knowledge.' },
    },
    created_at: '2026-11-12T10:00:00Z',
    updated_at: '2026-11-12T10:01:00Z',
  };

  const fullCriteria = {
    technical_knowledge: { rating: 4, justification: 'Strong API design knowledge.' },
    problem_solving: { rating: 5, justification: 'Methodical root-cause isolation.' },
    solution_reasoning: { rating: 4, justification: 'Clear latency and consistency tradeoffs.' },
    technical_communication: { rating: 5, justification: 'Concise and structured explanations.' },
  };

  const submittedCard = {
    ...partialDraftCard,
    read_only: true,
    status: 'submitted' as const,
    criteria: fullCriteria,
    submitted_at: '2026-11-12T10:05:00Z',
  };

  let getCardsCount = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-701') return Promise.resolve({ data: interviewApplication });
    if (url === '/applications/app-701/scorecards') {
      getCardsCount += 1;
      if (getCardsCount === 1) return Promise.resolve({ data: { items: [], workflow_revision: 3 } });
      if (getCardsCount === 2) return Promise.resolve({ data: { items: [partialDraftCard], workflow_revision: 4 } });
      return Promise.resolve({ data: { items: [submittedCard], workflow_revision: 6 } });
    }
    if (url === '/jobs') return Promise.resolve({ data: { items: [sampleJob] } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  // 1st POST: createScorecardDraft receipt
  // 2nd POST: submitScorecardDraft fails with 503
  // 3rd POST: submitScorecardDraft succeeds on retry with identical operation_id
  client.post
    .mockResolvedValueOnce({
      data: {
        id: cardId,
        application_id: 'app-701',
        interviewer_id: interviewerUserId,
        version: 1,
        status: 'draft',
        previous_version_id: null,
        workflow_revision: 4,
      },
    })
    .mockRejectedValueOnce(httpError(503))
    .mockResolvedValueOnce({
      data: {
        id: cardId,
        application_id: 'app-701',
        interviewer_id: interviewerUserId,
        version: 1,
        status: 'submitted',
        previous_version_id: null,
        workflow_revision: 6,
      },
    });

  // PATCH: updateScorecardDraft receipt before submit
  client.patch.mockResolvedValueOnce({
    data: {
      id: cardId,
      application_id: 'app-701',
      interviewer_id: interviewerUserId,
      version: 1,
      status: 'draft',
      previous_version_id: null,
      workflow_revision: 5,
    },
  });

  open('/interviews/app-701/scorecard');
  expect(await screen.findByRole('heading', { name: 'Interview scorecard' })).toBeTruthy();

  const user = userEvent.setup();

  // Paste fixture justifications so the test focuses on saving and replaying the scorecard.
  await user.selectOptions(screen.getByLabelText('Technical knowledge — Rating (1–5)'), '4');
  await user.click(screen.getByLabelText('Technical knowledge — Written justification'));
  await user.paste(fullCriteria.technical_knowledge.justification);
  await user.click(screen.getByRole('button', { name: 'Save draft' }));

  expect(await screen.findByText('Scorecard draft saved.')).toBeTruthy();
  expect(client.post).toHaveBeenCalledWith(
    '/applications/app-701/scorecards',
    expect.objectContaining({
      expected_revision: 3,
      operation_id: expect.any(String),
      criteria: {
        technical_knowledge: { rating: 4, justification: 'Strong API design knowledge.' },
      },
    }),
    expect.anything(),
  );

  // Attempting to submit with incomplete criteria must be blocked locally
  await user.click(screen.getByRole('button', { name: 'Submit scorecard' }));
  expect(await screen.findByText(/All four criteria require an integer rating/)).toBeTruthy();

  // Fill remaining 3 criteria
  await user.selectOptions(screen.getByLabelText('Problem solving — Rating (1–5)'), '5');
  await user.click(screen.getByLabelText('Problem solving — Written justification'));
  await user.paste(fullCriteria.problem_solving.justification);
  await user.selectOptions(screen.getByLabelText('Solution reasoning — Rating (1–5)'), '4');
  await user.click(screen.getByLabelText('Solution reasoning — Written justification'));
  await user.paste(fullCriteria.solution_reasoning.justification);
  await user.selectOptions(screen.getByLabelText('Technical communication — Rating (1–5)'), '5');
  await user.click(screen.getByLabelText('Technical communication — Written justification'));
  await user.paste(fullCriteria.technical_communication.justification);

  // First submit attempt updates draft (PATCH rev 4 -> 5) and calls /submit (which fails 503)
  await user.click(screen.getByRole('button', { name: 'Submit scorecard' }));
  expect(await screen.findByText(/Scorecard action could not be confirmed/)).toBeTruthy();
  expect(client.patch).toHaveBeenCalledTimes(1);
  const firstSubmitCall = client.post.mock.calls[1];
  expect(firstSubmitCall[0]).toBe(`/applications/app-701/scorecards/${cardId}/submit`);
  expect(firstSubmitCall[1]).toMatchObject({ expected_revision: 5 });
  const justification = screen.getByLabelText<HTMLTextAreaElement>('Technical knowledge — Written justification');
  await user.type(justification, ' New edit');
  expect(justification.value).toBe('Strong API design knowledge.');
  expect(screen.getByRole('button', { name: 'Save draft' })).toHaveProperty('disabled', true);

  // Retrying submit after 503 must replay the exact same submit operation_id without calling PATCH again
  await user.click(screen.getByRole('button', { name: 'Submit scorecard' }));
  expect(await screen.findByText(/Submitted \(read-only\)/)).toBeTruthy();
  expect(client.patch).toHaveBeenCalledTimes(1);
  expect(client.post.mock.calls[2][1]).toEqual(firstSubmitCall[1]);
  expect(storage).not.toHaveBeenCalled();
});

it('displays legacy two-score scorecards as read-only and surfaces 409 conflicts (#94)', async () => {
  const legacyCard = {
    id: '65f1a2b3c4d5e6f7a8b9c0f0',
    application_id: 'app-701',
    interviewer_id: interviewerUserId,
    format: 'legacy' as const,
    read_only: true as const,
    technical_score: 4,
    communication_score: 5,
    feedback: 'Legacy two-rating feedback preserved.',
    created_at: '2026-11-01T10:00:00Z',
  };
  const reopenedDraft = {
    id: '65f1a2b3c4d5e6f7a8b9c0f2',
    application_id: 'app-701',
    interviewer_id: interviewerUserId,
    format: 'versioned' as const,
    read_only: false,
    version: 1,
    status: 'draft' as const,
    previous_version_id: legacyCard.id,
    criteria: {},
    created_at: '2026-11-12T11:00:00Z',
    updated_at: '2026-11-12T11:00:00Z',
  };

  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-701') return Promise.resolve({ data: interviewApplication });
    if (url === '/applications/app-701/scorecards') {
      return Promise.resolve({ data: { items: [legacyCard, reopenedDraft], workflow_revision: 7 } });
    }
    if (url === '/jobs') return Promise.resolve({ data: { items: [sampleJob] } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  client.patch.mockRejectedValueOnce(httpError(409));

  open('/interviews/app-701/scorecard');
  expect(await screen.findByText('Legacy read-only')).toBeTruthy();
  expect(screen.getByText('Legacy two-rating feedback preserved.')).toBeTruthy();

  const user = userEvent.setup();
  await user.selectOptions(screen.getByLabelText('Technical knowledge — Rating (1–5)'), '5');
  await user.click(screen.getByRole('button', { name: 'Save draft' }));
  expect(await screen.findByText(/Scorecard state or workflow revision changed concurrently/)).toBeTruthy();
});

it('preserves confirmed draft and submit receipts when the follow-up GET scorecards fails (#94)', async () => {
  const cardId = '65f1a2b3c4d5e6f7a8b9c0f9';
  const fullCriteria = {
    technical_knowledge: { rating: 4, justification: 'Solid systems design.' },
    problem_solving: { rating: 5, justification: 'Clear root-cause debugging.' },
    solution_reasoning: { rating: 4, justification: 'Explicit tradeoff analysis.' },
    technical_communication: { rating: 5, justification: 'Concise answers.' },
  };
  const draftCard = {
    id: cardId,
    application_id: 'app-701',
    interviewer_id: interviewerUserId,
    format: 'versioned' as const,
    read_only: false,
    version: 1,
    status: 'draft' as const,
    previous_version_id: null,
    criteria: fullCriteria,
    created_at: '2026-11-12T10:00:00Z',
    updated_at: '2026-11-12T10:01:00Z',
  };
  const submittedCard = {
    ...draftCard,
    read_only: true,
    status: 'submitted' as const,
    submitted_at: '2026-11-12T10:05:00Z',
  };

  let getCardsCount = 0;
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-701') return Promise.resolve({ data: interviewApplication });
    if (url === '/applications/app-701/scorecards') {
      getCardsCount += 1;
      if (getCardsCount === 1) return Promise.resolve({ data: { items: [], workflow_revision: 3 } });
      if (getCardsCount === 2) return Promise.reject(httpError(503));
      if (getCardsCount === 3) return Promise.resolve({ data: { items: [draftCard], workflow_revision: 4 } });
      if (getCardsCount === 4) return Promise.reject(httpError(503));
      return Promise.resolve({ data: { items: [submittedCard], workflow_revision: 5 } });
    }
    if (url === '/jobs') return Promise.resolve({ data: { items: [sampleJob] } });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });

  client.post
    .mockResolvedValueOnce({
      data: {
        id: cardId,
        application_id: 'app-701',
        interviewer_id: interviewerUserId,
        version: 1,
        status: 'draft',
        previous_version_id: null,
        workflow_revision: 4,
      },
    })
    .mockResolvedValueOnce({
      data: {
        id: cardId,
        application_id: 'app-701',
        interviewer_id: interviewerUserId,
        version: 1,
        status: 'submitted',
        previous_version_id: null,
        workflow_revision: 5,
      },
    });

  open('/interviews/app-701/scorecard');
  expect(await screen.findByRole('heading', { name: 'Interview scorecard' })).toBeTruthy();

  const user = userEvent.setup();
  await user.selectOptions(screen.getByLabelText('Technical knowledge — Rating (1–5)'), '4');
  await user.type(screen.getByLabelText('Technical knowledge — Written justification'), 'Solid systems design.');
  await user.selectOptions(screen.getByLabelText('Problem solving — Rating (1–5)'), '5');
  await user.type(screen.getByLabelText('Problem solving — Written justification'), 'Clear root-cause debugging.');
  await user.selectOptions(screen.getByLabelText('Solution reasoning — Rating (1–5)'), '4');
  await user.type(screen.getByLabelText('Solution reasoning — Written justification'), 'Explicit tradeoff analysis.');
  await user.selectOptions(screen.getByLabelText('Technical communication — Rating (1–5)'), '5');
  await user.type(screen.getByLabelText('Technical communication — Written justification'), 'Concise answers.');

  // Save draft: POST succeeds (rev 4), follow-up GET fails with 503
  await user.click(screen.getByRole('button', { name: 'Save draft' }));
  expect(await screen.findByText(/Scorecard action could not be confirmed/)).toBeTruthy();
  expect(client.post).toHaveBeenCalledTimes(1);

  // Clicking Save draft again retries only the GET, without issuing a duplicate create POST
  await user.click(screen.getByRole('button', { name: 'Save draft' }));
  expect(await screen.findByText('Scorecard draft saved.')).toBeTruthy();
  expect(client.post).toHaveBeenCalledTimes(1);

  // Submit scorecard: POST /submit succeeds (rev 5), follow-up GET fails with 503
  await user.click(screen.getByRole('button', { name: 'Submit scorecard' }));
  expect(await screen.findByText(/Could not refresh scorecard history/)).toBeTruthy();
  expect(client.post).toHaveBeenCalledTimes(2);
  expect(screen.queryByLabelText('Technical knowledge — Written justification')).toBeNull();
  expect(screen.queryByRole('button', { name: 'Save draft' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Submit scorecard' })).toBeNull();

  await user.click(screen.getByRole('button', { name: 'Refresh scorecard history' }));
  expect(await screen.findByText(/Submitted \(read-only\)/)).toBeTruthy();
  expect(client.post).toHaveBeenCalledTimes(2);
  expect(client.patch).not.toHaveBeenCalled();
});


it('reconciles a stage change instead of reporting incomplete criteria (#94)', async () => {
  let moved = false;
  const criteria = Object.fromEntries(['technical_knowledge', 'problem_solving', 'solution_reasoning', 'technical_communication'].map(key => [key, { rating: 4, justification: 'Synthetic evidence.' }]));
  client.get.mockImplementation((url: string) => {
    if (url === '/applications/app-701') return Promise.resolve({ data: { ...interviewApplication, state: moved ? 'Offer' : 'Technical Interview' } });
    if (url.endsWith('/scorecards')) return Promise.resolve({ data: { workflow_revision: 3, items: [{
      id: 'card-stage', application_id: 'app-701', interviewer_id: interviewerUserId,
      format: 'versioned', read_only: false, version: 1, status: 'draft', previous_version_id: null,
      criteria, created_at: interviewApplication.created_at, updated_at: interviewApplication.updated_at,
    }] } });
    return Promise.resolve({ data: { items: [sampleJob] } });
  });
  client.post.mockImplementation(() => { moved = true; return Promise.reject(httpError(422)); });
  open('/interviews/app-701/scorecard');
  await userEvent.setup().click(await screen.findByRole('button', { name: 'Submit scorecard' }));
  expect(await screen.findByText(/no longer in Technical Interview/)).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Submit scorecard' })).toBeNull();
});
