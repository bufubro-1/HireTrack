import { afterEach, beforeEach, expect, it, vi } from 'vitest';
const client = vi.hoisted(() => ({ post: vi.fn(), get: vi.fn() }));
vi.mock('axios', () => ({ default: { create: () => client, isAxiosError: (err: unknown) => Boolean((err as { isAxiosError?: boolean } | null)?.isAxiosError) } }));
const user = { id: 'test-user', email: 'recruiter@example.com', roles: ['recruiter'], active: true };
beforeEach(() => { vi.resetModules(); vi.stubEnv('VITE_USE_MOCKS', 'false'); client.post.mockReset(); client.get.mockReset(); });
afterEach(() => { vi.unstubAllEnvs(); vi.restoreAllMocks(); });

it('verifies the profile before keeping a live token only in memory', async () => {
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  client.post.mockResolvedValue({ data: { access_token: 'synthetic-token', token_type: 'bearer', expires_in: 3600 } });
  client.get.mockResolvedValue({ data: user });
  const auth = await import('./auth');
  const controller = new AbortController();
  await auth.login('recruiter@example.com', 'synthetic-password', controller.signal);
  expect(client.post).toHaveBeenCalledWith('/auth/login', { email: 'recruiter@example.com', password: 'synthetic-password' }, { signal: controller.signal });
  expect(client.get).toHaveBeenCalledWith('/auth/me', { signal: controller.signal, headers: { Authorization: 'Bearer synthetic-token' } });
  expect(auth.useAuth.getState().session?.demo).toBe(false);
  expect(storage).not.toHaveBeenCalled();
  auth.useAuth.getState().logout();
  expect(auth.useAuth.getState().session).toBeNull();
});
it('blocks demo sessions in live mode', async () => {
  const auth = await import('./auth');
  expect(() => auth.startDemoSession()).toThrow('Demo sessions are disabled');
  expect(auth.useAuth.getState().session).toBeNull();
});
it('does not authenticate an inactive profile', async () => {
  client.post.mockResolvedValue({ data: { access_token: 'synthetic-token', token_type: 'bearer', expires_in: 3600 } });
  client.get.mockResolvedValue({ data: { ...user, active: false } });
  const auth = await import('./auth');
  await expect(auth.login(user.email, 'synthetic-password', new AbortController().signal)).rejects.toThrow('Invalid or inactive account');
  expect(auth.useAuth.getState().session).toBeNull();
});
it('rejects invalid token expiry before requesting a profile', async () => {
  client.post.mockResolvedValue({ data: { access_token: 'synthetic-token', token_type: 'bearer', expires_in: -1 } });
  const auth = await import('./auth');
  await expect(auth.login(user.email, 'synthetic-password', new AbortController().signal)).rejects.toThrow('Invalid authentication response');
  expect(client.get).not.toHaveBeenCalled();
  expect(auth.useAuth.getState().session).toBeNull();
});
it('refreshes current authority via /auth/me and clears revoked sessions', async () => {
  const auth = await import('./auth');
  auth.useAuth.setState({ session: { user: { ...user, roles: ['administrator'] }, token: 'synthetic-token', demo: false, expiresAt: Date.now() + 60000 } });
  client.get.mockResolvedValueOnce({ data: { ...user, roles: ['recruiter'] } });
  const updated = await auth.refreshSessionUser(new AbortController().signal);
  expect(updated.roles).toEqual(['recruiter']);
  expect(auth.useAuth.getState().session?.user.roles).toEqual(['recruiter']);
  expect(auth.isAdministrator(auth.useAuth.getState().session!.user)).toBe(false);

  client.get.mockRejectedValueOnce({ isAxiosError: true, response: { status: 401 } });
  await expect(auth.refreshSessionUser(new AbortController().signal)).rejects.toBeTruthy();
  expect(auth.useAuth.getState().session).toBeNull();

  auth.useAuth.setState({ session: { user: { ...user, roles: ['administrator'] }, token: 'synthetic-token', demo: false, expiresAt: Date.now() + 60000 } });
  client.get.mockResolvedValueOnce({ data: { ...user, active: false } });
  await expect(auth.refreshSessionUser(new AbortController().signal)).rejects.toThrow('Invalid or inactive account');
  expect(auth.useAuth.getState().session).toBeNull();
});
