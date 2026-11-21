import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
const client = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }));
vi.mock('axios', async importOriginal => { const actual = await importOriginal<typeof import('axios')>(); return { default: { ...actual.default, create: () => client } }; });
vi.mock('./jobs', async importOriginal => ({ ...await importOriginal<typeof import('./jobs')>(), mockMode: false }));
import App from './App';
import { useAuth } from './auth';
import { useLanguage } from './i18n';
import { createRequisition, listRequisitions, publishRequisition } from './requisitions';
const draft = { id: 'synthetic-1', title: 'Synthetic opening', status: 'draft', location: 'Remote' };
const httpError = (status: number) => ({ isAxiosError: true, response: { status } });
beforeEach(() => {
  client.get.mockReset(); client.post.mockReset();
  client.get.mockResolvedValue({ data: { items: [] } });
  useAuth.setState({ session: { user: { id: 'synthetic-user', email: 'staff@example.test', roles: ['recruiter'], active: true }, token: 'synthetic-token', demo: false, expiresAt: Date.now() + 60000 } });
});
afterEach(() => { cleanup(); useAuth.getState().logout(); useLanguage.setState({ language: 'en' }); vi.restoreAllMocks(); });
function open(path = '/staff/jobs') { render(<MemoryRouter initialEntries={[path]}><App/></MemoryRouter>); }
async function fillDraft() {
  const user = userEvent.setup();
  await user.type(await screen.findByLabelText('Job title'), 'Synthetic opening');
  await user.type(screen.getByLabelText('Job description'), 'Synthetic description for frontend testing.');
  await user.type(screen.getByLabelText('Location'), 'Remote');
  await user.type(screen.getByLabelText('Employment type'), 'Full-time');
  return user;
}
it('navigates a live dual-role session from staff to assigned interviews without signing in again', async () => {
  const original = useAuth.getState().session!;
  const session = { ...original, user: { ...original.user, roles: ['recruiter', 'interviewer'] as const } };
  useAuth.setState({ session: { ...session, user: { ...session.user, roles: [...session.user.roles] } } });
  const authenticated = useAuth.getState().session;
  open('/staff');
  const link = await screen.findByRole('link', { name: 'Assigned interviews' });
  expect(link.getAttribute('href')).toBe('/interviews');
  await userEvent.setup().click(link);
  expect(await screen.findByRole('navigation', { name: 'Interview workspace' })).toBeTruthy();
  expect(useAuth.getState().session).toBe(authenticated);
  expect(screen.queryByRole('heading', { name: 'Welcome back' })).toBeNull();
  expect(client.post).not.toHaveBeenCalled();
});
it('loads protected paginated records without exposing demo candidates', async () => {
  client.get.mockResolvedValueOnce({ data: { items: [draft], next_cursor: 'cursor-1' } }).mockResolvedValueOnce({ data: { items: [{ ...draft, id: '2', title: 'Second opening' }], next_cursor: null } });
  open(); expect(await screen.findByText('Second opening')).toBeTruthy();
  expect(client.get).toHaveBeenNthCalledWith(2, '/requisitions', expect.objectContaining({ params: { cursor: 'cursor-1' }, headers: { Authorization: 'Bearer synthetic-token' } }));
  expect(screen.queryByText('Sample Candidate A')).toBeNull();
});
it('logs out when the server rejects a revoked session', async () => {
  client.get.mockRejectedValue(httpError(401)); open();
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeTruthy();
  expect(useAuth.getState().session).toBeNull();
});
it('denies a manager locally and shows a server 403 without mutation controls', async () => {
  const session = useAuth.getState().session!;
  useAuth.setState({ session: { ...session, user: { ...session.user, roles: ['hiring_manager'] } } });
  open(); expect(screen.getByText('You do not have permission to manage job openings.')).toBeTruthy();
  expect(client.get).not.toHaveBeenCalled(); cleanup();
  useAuth.setState({ session }); client.get.mockRejectedValue(httpError(403)); open();
  expect(await screen.findByText('You do not have permission to manage job openings.')).toBeTruthy();
  expect(screen.queryByRole('link', { name: 'Create job' })).toBeNull();
});
it('allows hiring managers to read requisitions without sending create or publish requests', async () => {
  const session = useAuth.getState().session!;
  useAuth.setState({ session: { ...session, user: { ...session.user, roles: ['hiring_manager'] } } });
  client.get.mockResolvedValueOnce({ data: { items: [draft], next_cursor: null } });
  const signal = new AbortController().signal;

  await expect(listRequisitions(signal)).resolves.toEqual([draft]);
  await expect(createRequisition({
    title: draft.title, description: 'Synthetic requisition', location: draft.location,
    employment_type: 'Full-time', qualifications: {},
  }, signal)).rejects.toMatchObject({ kind: 'denied' });
  await expect(publishRequisition(draft.id, signal)).rejects.toMatchObject({ kind: 'denied' });
  expect(client.post).not.toHaveBeenCalled();
});
it('retries a failed list and shows a Turkish empty state', async () => {
  useLanguage.setState({ language: 'tr' });
  client.get.mockRejectedValueOnce(new Error('offline')).mockResolvedValue({ data: { items: [] } });
  open(); await screen.findByRole('alert');
  await userEvent.setup().click(screen.getByRole('button', { name: 'İlanları yenile' }));
  expect(await screen.findByText('Henüz ilan yok.')).toBeTruthy();
});
it('creates one draft, clears the successful form and sends no browser storage writes', async () => {
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  client.post.mockResolvedValue({ data: draft }); open('/staff/jobs/new'); const user = await fillDraft();
  await user.click(screen.getByRole('button', { name: 'Save draft' }));
  expect(await screen.findByText('Draft saved.')).toBeTruthy();
  expect((screen.getByLabelText('Job title') as HTMLInputElement).value).toBe('');
  expect(client.post).toHaveBeenCalledTimes(1);
  expect(client.post).toHaveBeenCalledWith('/requisitions', expect.objectContaining({ title: 'Synthetic opening', qualifications: { required: [], preferred: [] } }), expect.objectContaining({ signal: expect.any(AbortSignal), headers: { Authorization: 'Bearer synthetic-token' } }));
  expect(storage).not.toHaveBeenCalled();
});
it('retains form input when the API returns 422', async () => {
  client.post.mockRejectedValue(httpError(422)); open('/staff/jobs/new'); const user = await fillDraft();
  await user.click(screen.getByRole('button', { name: 'Save draft' }));
  expect(await screen.findByText(/The server rejected this draft/)).toBeTruthy();
  expect((screen.getByLabelText('Job title') as HTMLInputElement).value).toBe('Synthetic opening');
  expect(screen.queryByText('Draft saved.')).toBeNull();
});
it('publishes only a draft and refreshes server state', async () => {
  client.get.mockResolvedValueOnce({ data: { items: [draft] } }).mockResolvedValue({ data: { items: [{ ...draft, status: 'published' }] } });
  client.post.mockResolvedValue({ data: { ...draft, status: 'published' } }); open();
  await userEvent.setup().click(await screen.findByRole('button', { name: 'Publish job: Synthetic opening' }));
  expect(await screen.findByText('Job published.')).toBeTruthy();
  await waitFor(() => expect(screen.queryByRole('button', { name: 'Publish job: Synthetic opening' })).toBeNull());
  expect(client.post).toHaveBeenCalledWith('/requisitions/synthetic-1/publish', {}, expect.objectContaining({ headers: { Authorization: 'Bearer synthetic-token' } }));
});
it('cancels an in-flight mutation when leaving the form', async () => {
  client.post.mockImplementation(() => new Promise(() => {})); open('/staff/jobs/new'); const user = await fillDraft();
  await user.click(screen.getByRole('button', { name: 'Save draft' }));
  const signal = client.post.mock.calls[0][2].signal as AbortSignal;
  await user.click(screen.getByRole('link', { name: 'Cancel' }));
  expect(signal.aborted).toBe(true);
});
it('rejects repeated pagination cursors instead of looping', async () => {
  client.get.mockResolvedValue({ data: { items: [], next_cursor: 'same' } });
  await expect(listRequisitions(new AbortController().signal)).rejects.toThrow('unavailable');
  expect(client.get).toHaveBeenCalledTimes(2);
});
it('signs in through the API and lands on live job management', async () => {
  const profile = useAuth.getState().session!.user;
  useAuth.getState().logout();
  client.post.mockResolvedValue({ data: { access_token: 'synthetic-login-token', token_type: 'bearer', expires_in: 900 } });
  client.get.mockResolvedValueOnce({ data: profile }).mockResolvedValue({ data: { items: [] } });
  open('/staff/login'); const user = userEvent.setup();
  await user.type(screen.getByLabelText('Work email'), 'staff@example.test');
  await user.type(screen.getByLabelText('Password'), 'synthetic-password-123');
  await user.click(screen.getByRole('button', { name: 'Sign in' }));
  expect(await screen.findByText('No job openings yet.')).toBeTruthy();
  expect(useAuth.getState().session?.token).toBe('synthetic-login-token');
  expect(screen.queryByText('Sample Candidate A')).toBeNull();
});
it('clears a rejected password and leaves the user unauthenticated', async () => {
  useAuth.getState().logout(); client.post.mockRejectedValue(httpError(401)); open('/staff/login');
  const user = userEvent.setup();
  await user.type(screen.getByLabelText('Work email'), 'staff@example.test');
  await user.type(screen.getByLabelText('Password'), 'synthetic-password-123');
  await user.click(screen.getByRole('button', { name: 'Sign in' }));
  await screen.findByRole('alert');
  expect((screen.getByLabelText('Password') as HTMLInputElement).value).toBe('');
  expect(useAuth.getState().session).toBeNull();
});
