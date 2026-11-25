// @vitest-environment-options {"url":"https://hiretrack.test/"}
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

const api = vi.hoisted(() => ({ post: vi.fn(), get: vi.fn() }));
vi.mock('axios', () => ({ default: { create: () => api, isAxiosError: (error: unknown) => Boolean((error as { isAxiosError?: boolean })?.isAxiosError) } }));
const token = { data: { access_token: 'synthetic-token', token_type: 'bearer', expires_in: 900 } };
const profile = { data: { id: 'staff', active: true, roles: ['recruiter'] } };

beforeEach(() => {
  vi.resetModules();
  vi.stubEnv('VITE_USE_MOCKS', 'false');
  vi.stubEnv('VITE_API_BASE_URL', '/v1');
  api.post.mockReset();
  api.get.mockReset();
  sessionStorage.clear();
});

afterEach(() => { cleanup(); vi.unstubAllEnvs(); });

async function openProtectedRoute() {
  const { SessionGate } = await import('./SessionGate');
  const { signOut } = await import('./auth');
  return render(<MemoryRouter initialEntries={['/staff/applications']}><Routes>
    <Route path="/staff/applications" element={<SessionGate persona="recruitment">
      <h1>Protected applications</h1><button onClick={signOut}>Sign out</button>
    </SessionGate>} />
    <Route path="/staff/login" element={<h1>Staff login</h1>} />
  </Routes></MemoryRouter>);
}

it('keeps the protected route and verifies current staff authority before rendering', async () => {
  let finishProfile!: (response: typeof profile) => void;
  api.post.mockResolvedValue(token);
  api.get.mockReturnValue(new Promise<typeof profile>(resolve => { finishProfile = resolve; }));
  await openProtectedRoute();
  expect(screen.queryByRole('heading', { name: 'Protected applications' })).toBeNull();
  expect(screen.queryByRole('heading', { name: 'Staff login' })).toBeNull();
  expect(api.post).toHaveBeenCalledWith('/auth/restore');
  finishProfile(profile);
  expect(await screen.findByRole('heading', { name: 'Protected applications' })).toBeTruthy();
});

it.each([401, 403])('redirects after a definitive restoration denial (%i)', async status => {
  api.post.mockRejectedValue({ isAxiosError: true, response: { status } });
  await openProtectedRoute();
  expect(await screen.findByRole('heading', { name: 'Staff login' })).toBeTruthy();
  expect(api.get).not.toHaveBeenCalled();
});

it('keeps the route and allows retry after a temporary restoration failure', async () => {
  api.post.mockRejectedValueOnce(new Error('Network unavailable')).mockResolvedValueOnce(token);
  api.get.mockResolvedValue(profile);
  await openProtectedRoute();
  await userEvent.click(await screen.findByRole('button', { name: 'Retry' }));
  expect(await screen.findByRole('heading', { name: 'Protected applications' })).toBeTruthy();
});

it('keeps access blocked while a failed server logout is retried and after reload', async () => {
  const denied = { isAxiosError: true, response: { status: 401 } };
  api.post.mockResolvedValueOnce(token)
    .mockRejectedValueOnce(new Error('Network unavailable'))
    .mockResolvedValueOnce({ status: 204 })
    .mockRejectedValueOnce(denied);
  api.get.mockResolvedValue(profile);
  const view = await openProtectedRoute();
  await userEvent.click(await screen.findByRole('button', { name: 'Sign out' }));
  expect(screen.queryByRole('heading', { name: 'Protected applications' })).toBeNull();
  await userEvent.click(await screen.findByRole('button', { name: 'Retry' }));
  expect(await screen.findByRole('heading', { name: 'Staff login' })).toBeTruthy();
  expect(api.post.mock.calls).toEqual([['/auth/restore'], ['/auth/logout'], ['/auth/logout']]);

  view.unmount();
  vi.resetModules();
  await openProtectedRoute();
  expect(await screen.findByRole('heading', { name: 'Staff login' })).toBeTruthy();
  expect(api.post).toHaveBeenLastCalledWith('/auth/restore');
});

it('blocks restore when a reload interrupts a pending logout', async () => {
  api.post.mockResolvedValueOnce(token).mockReturnValueOnce(new Promise(() => {}));
  api.get.mockResolvedValue(profile);
  const view = await openProtectedRoute();
  await userEvent.click(await screen.findByRole('button', { name: 'Sign out' }));
  view.unmount();

  vi.resetModules();
  await openProtectedRoute();
  expect(await screen.findByRole('button', { name: 'Retry' })).toBeTruthy();
  expect(api.post.mock.calls).toEqual([['/auth/restore'], ['/auth/logout']]);
  expect(sessionStorage.getItem('hiretrack.staffSignoutPending')).toBe('1');
});

it('returns to sign-in after a forbidden logout and blocks restore on reload', async () => {
  api.post.mockResolvedValueOnce(token)
    .mockRejectedValueOnce({ isAxiosError: true, response: { status: 403 } })
    .mockResolvedValue(token);
  api.get.mockResolvedValue(profile);
  const view = await openProtectedRoute();
  await userEvent.click(await screen.findByRole('button', { name: 'Sign out' }));
  expect(await screen.findByRole('heading', { name: 'Staff login' })).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Retry' })).toBeNull();

  view.unmount();
  vi.resetModules();
  await openProtectedRoute();
  expect(await screen.findByRole('heading', { name: 'Staff login' })).toBeTruthy();
  expect(api.post.mock.calls).toEqual([['/auth/restore'], ['/auth/logout']]);
});

it('clears a denied logout marker only after login issues a replacement cookie', async () => {
  sessionStorage.setItem('hiretrack.staffSignoutPending', 'blocked');
  api.post.mockResolvedValueOnce(token)
    .mockResolvedValueOnce({ ...token, headers: { 'x-staff-session-restorable': 'true' } })
    .mockResolvedValueOnce(token);
  api.get.mockResolvedValue(profile);
  const signIn = async () => {
    const { login } = await import('./auth');
    await login('staff@example.com', 'synthetic-password-123', new AbortController().signal);
    vi.resetModules();
  };

  await signIn();
  const withoutCookie = await openProtectedRoute();
  expect(await screen.findByRole('heading', { name: 'Staff login' })).toBeTruthy();
  withoutCookie.unmount();

  await signIn();
  await openProtectedRoute();
  expect(await screen.findByRole('heading', { name: 'Protected applications' })).toBeTruthy();
  expect(api.post.mock.calls.map(([path]) => path)).toEqual(['/auth/login', '/auth/login', '/auth/restore']);
});
