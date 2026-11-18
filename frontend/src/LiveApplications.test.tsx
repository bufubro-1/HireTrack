import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';

const client = vi.hoisted(() => {
  import.meta.env.VITE_USE_MOCKS = 'false';
  return { get: vi.fn(), post: vi.fn(), put: vi.fn() };
});
vi.mock('axios', async importOriginal => {
  const actual = await importOriginal<typeof import('axios')>();
  return { default: { ...actual.default, create: () => client } };
});

import App from './App';
import { listStaffApplications } from './applications';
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
    if (url === '/applications') return Promise.resolve({ data: { items: [sampleApplication], filters: {}, next_cursor: null } });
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

  await expect(listStaffApplications(new AbortController().signal)).rejects.toMatchObject({
    kind: 'unavailable',
  });
  expect(client.get).toHaveBeenCalledTimes(1);
});

it('stops on a repeated cursor and forwards the same filters on the next page', async () => {
  const filters = { job_id: sampleApplication.job_id, state: sampleApplication.state };
  client.get.mockResolvedValue({ data: { items: [sampleApplication], filters, next_cursor: 'next-page' } });

  await expect(listStaffApplications(new AbortController().signal, filters)).rejects.toMatchObject({
    kind: 'unavailable',
  });
  expect(client.get).toHaveBeenCalledTimes(2);
  expect(client.get).toHaveBeenNthCalledWith(
    2, '/applications', expect.objectContaining({ params: { ...filters, cursor: 'next-page' } }),
  );
});

it('rejects a malformed row on a later page without returning partial results', async () => {
  client.get
    .mockResolvedValueOnce({ data: { items: [sampleApplication], next_cursor: 'next-page' } })
    .mockResolvedValueOnce({ data: { items: [{ ...secondApplication, candidate: null }], next_cursor: null } });

  await expect(listStaffApplications(new AbortController().signal)).rejects.toMatchObject({
    kind: 'unavailable',
  });
  expect(client.get).toHaveBeenCalledTimes(2);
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
