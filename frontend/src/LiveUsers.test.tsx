import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';

const client = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), put: vi.fn() }));
vi.mock('axios', async importOriginal => {
  const actual = await importOriginal<typeof import('axios')>();
  return { default: { ...actual.default, create: () => client } };
});
vi.mock('./jobs', async importOriginal => ({ ...await importOriginal<typeof import('./jobs')>(), mockMode: false }));

import App from './App';
import { useAuth, type InternalUser } from './auth';
import { useLanguage } from './i18n';
import { createUser, listUsers, replaceUserRoles } from './users';

const adminUser: InternalUser = {
  id: 'admin-1',
  email: 'admin@example.test',
  display_name: 'Synthetic Admin',
  roles: ['administrator'],
  active: true,
};

const targetUser: InternalUser = {
  id: 'user-2',
  email: 'staff@example.test',
  display_name: 'Synthetic Staff',
  roles: ['recruiter'],
  active: true,
};

const allRoleRecords = [
  { name: 'recruiter' },
  { name: 'hiring_manager' },
  { name: 'interviewer' },
  { name: 'administrator' },
];

const httpError = (status: number, detail = 'Sensitive backend stack detail must stay hidden') => ({
  isAxiosError: true,
  response: { status, data: { detail } },
});

function setAdminSession(overrides?: Partial<InternalUser>) {
  useAuth.setState({
    session: {
      user: { ...adminUser, ...overrides },
      token: 'synthetic-admin-token',
      demo: false,
      expiresAt: Date.now() + 60_000,
    },
  });
}

function mockDirectory(getUsers: () => InternalUser[], getMe: () => InternalUser = () => adminUser) {
  client.get.mockImplementation((path: string) => {
    if (path === '/users') return Promise.resolve({ data: { items: getUsers() } });
    if (path === '/roles') return Promise.resolve({ data: allRoleRecords });
    if (path === '/auth/me') return Promise.resolve({ data: getMe() });
    return Promise.resolve({ data: { items: [], next_cursor: null } });
  });
}

function open(path = '/staff/users') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  client.get.mockReset();
  client.post.mockReset();
  client.put.mockReset();
  setAdminSession();
});

afterEach(() => {
  cleanup();
  useAuth.getState().logout();
  useLanguage.setState({ language: 'en' });
  vi.restoreAllMocks();
});

it('lists users, creates an account, clears sensitive inputs and persists across reload', async () => {
  const storageSet = vi.spyOn(Storage.prototype, 'setItem');
  let directory: InternalUser[] = [adminUser];
  const createdUser: InternalUser = {
    id: 'user-3',
    email: 'newstaff@example.test',
    display_name: 'New Synthetic Staff',
    roles: ['hiring_manager'],
    active: true,
  };
  mockDirectory(() => directory);
  client.post.mockImplementation(async () => {
    directory = [adminUser, createdUser];
    return { data: { ...createdUser, password_hash: 'hidden', _audit: [{ action: 'user.created' }] } };
  });

  const view = open();
  expect(await screen.findByText('Synthetic Admin')).toBeTruthy();

  const user = userEvent.setup();
  // This test exercises account creation, so enter fixture values without a timer per character.
  await user.click(screen.getByLabelText('Display name'));
  await user.paste(createdUser.display_name);
  await user.click(screen.getByLabelText('Work email'));
  await user.paste(createdUser.email);
  await user.click(screen.getByLabelText('Temporary password'));
  await user.paste('synthetic-pass-1234');
  await user.click(screen.getByLabelText('Assigned roles: Recruiter'));
  await user.click(screen.getByLabelText('Assigned roles: Hiring manager'));
  await user.click(screen.getByRole('button', { name: 'Create user' }));

  expect(await screen.findByText('Internal user created and verified.')).toBeTruthy();
  expect(await screen.findByText('newstaff@example.test')).toBeTruthy();
  expect((screen.getByLabelText('Temporary password') as HTMLInputElement).value).toBe('');
  expect((screen.getByLabelText('Work email') as HTMLInputElement).value).toBe('');
  expect(client.post).toHaveBeenCalledWith(
    '/users',
    {
      email: 'newstaff@example.test',
      display_name: 'New Synthetic Staff',
      password: 'synthetic-pass-1234',
      roles: ['hiring_manager'],
    },
    expect.objectContaining({
      signal: expect.any(AbortSignal),
      headers: { Authorization: 'Bearer synthetic-admin-token' },
    }),
  );
  expect(storageSet).not.toHaveBeenCalled();

  view.unmount();
  open();
  expect(await screen.findByText('New Synthetic Staff')).toBeTruthy();
  expect(screen.queryByText('hidden')).toBeNull();
});

it('updates user roles, persists on reload, and refreshes current authority when self-demoted', async () => {
  let directory: InternalUser[] = [adminUser, targetUser];
  let meUser: InternalUser = adminUser;
  mockDirectory(() => directory, () => meUser);
  client.put.mockImplementation(async (path: string, body: { roles: InternalUser['roles'] }) => {
    const id = path.split('/')[2];
    directory = directory.map(item => (item.id === id ? { ...item, roles: body.roles } : item));
    const updated = directory.find(item => item.id === id)!;
    if (id === adminUser.id) meUser = updated;
    return { data: updated };
  });

  const view = open();
  await screen.findByText('staff@example.test');

  const user = userEvent.setup();
  await user.click(screen.getByLabelText('Interviewer for staff@example.test'));
  await user.click(screen.getByRole('button', { name: 'Save roles: staff@example.test' }));

  expect(await screen.findByText('Role assignments updated and current permissions refreshed.')).toBeTruthy();
  expect(client.put).toHaveBeenCalledWith(
    '/users/user-2/roles',
    { roles: ['recruiter', 'interviewer'] },
    expect.objectContaining({ headers: { Authorization: 'Bearer synthetic-admin-token' } }),
  );
  expect(client.get.mock.calls.some(([url]) => url === '/auth/me')).toBe(true);

  view.unmount();
  open();
  await screen.findByText('staff@example.test');
  expect((screen.getByLabelText('Interviewer for staff@example.test') as HTMLInputElement).checked).toBe(true);

  await user.click(screen.getByLabelText('Recruiter for admin@example.test'));
  await user.click(screen.getByLabelText('Administrator for admin@example.test'));
  await user.click(screen.getByRole('button', { name: 'Save roles: admin@example.test' }));

  expect(await screen.findByText('You do not have administrator permission to manage internal users and roles.')).toBeTruthy();
  expect(useAuth.getState().session?.user.roles).toEqual(['recruiter']);
  expect(screen.queryByRole('button', { name: 'Create user' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Save roles: staff@example.test' })).toBeNull();
});

it('handles invalid input, 409 duplicate email, 422 server validation and 404 missing user safely', async () => {
  mockDirectory(() => [adminUser, targetUser]);
  open();
  await screen.findByText('staff@example.test');

  const user = userEvent.setup();
  await user.type(screen.getByLabelText('Display name'), 'Duplicate Staff');
  await user.type(screen.getByLabelText('Work email'), 'staff@example.test');
  await user.type(screen.getByLabelText('Temporary password'), 'é'.repeat(40));
  await user.click(screen.getByRole('button', { name: 'Create user' }));

  expect(await screen.findByText(/max 72 bytes/i)).toBeTruthy();
  expect((screen.getByLabelText('Temporary password') as HTMLInputElement).value).toBe('');
  expect(client.post).not.toHaveBeenCalled();

  client.post.mockRejectedValueOnce(httpError(409, 'E11000 duplicate key mongodb://secret-host'));
  await user.type(screen.getByLabelText('Temporary password'), 'synthetic-pass-1234');
  await user.click(screen.getByRole('button', { name: 'Create user' }));

  expect(await screen.findByText('An internal user with that work email already exists.')).toBeTruthy();
  expect(screen.queryByText(/secret-host/)).toBeNull();
  expect((screen.getByLabelText('Temporary password') as HTMLInputElement).value).toBe('');

  client.post.mockRejectedValueOnce(httpError(422, 'pydantic raw trace'));
  await user.type(screen.getByLabelText('Temporary password'), 'synthetic-pass-1234');
  await user.click(screen.getByRole('button', { name: 'Create user' }));

  expect(await screen.findByText(/The server rejected the user or role request/)).toBeTruthy();
  expect(screen.queryByText(/pydantic/)).toBeNull();

  client.put.mockRejectedValueOnce(httpError(404, 'missing id'));
  await user.click(screen.getByRole('button', { name: 'Save roles: staff@example.test' }));
  expect(await screen.findByText('The selected user no longer exists. Refresh the user list.')).toBeTruthy();
});

it('denies non-admin locally in UI and enforces server 403 and 401 without leaking diagnostics', async () => {
  setAdminSession({ roles: ['recruiter'] });
  open();
  expect(screen.getByText('You do not have administrator permission to manage internal users and roles.')).toBeTruthy();
  expect(client.get.mock.calls.filter(([url]) => url === '/users' || url === '/roles')).toEqual([]);
  expect(screen.queryByRole('button', { name: 'Create user' })).toBeNull();

  // Direct client calls must still hit the server and map 403/401 safely.
  client.get.mockRejectedValueOnce(httpError(403, 'forbidden secret'));
  await expect(listUsers(new AbortController().signal)).rejects.toThrow('denied');
  client.post.mockRejectedValueOnce(httpError(403));
  await expect(createUser({ email: 'a@b.test', display_name: 'A', password: 'synthetic-pass-1234', roles: ['recruiter'] }, new AbortController().signal)).rejects.toThrow('denied');
  client.put.mockRejectedValueOnce(httpError(403));
  await expect(replaceUserRoles('user-2', ['interviewer'], new AbortController().signal)).rejects.toThrow('denied');

  cleanup();
  setAdminSession();
  client.get.mockImplementation((path: string) => {
    if (path === '/users') return Promise.reject(httpError(403, 'db traceback'));
    if (path === '/roles') return Promise.resolve({ data: allRoleRecords });
    return Promise.resolve({ data: { items: [], next_cursor: null } });
  });
  open();
  expect(await screen.findByText('You do not have administrator permission to manage internal users and roles.')).toBeTruthy();
  expect(screen.queryByText(/db traceback/)).toBeNull();
  expect(screen.queryByRole('button', { name: 'Create user' })).toBeNull();

  cleanup();
  setAdminSession();
  client.get.mockImplementation((path: string) => {
    if (path === '/users' || path === '/roles') return Promise.reject(httpError(401));
    return Promise.resolve({ data: { items: [], next_cursor: null } });
  });
  open();
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeTruthy();
  expect(useAuth.getState().session).toBeNull();
});

it('recovers from server errors in Turkish without exposing internal details', async () => {
  useLanguage.setState({ language: 'tr' });
  let failUsers = true;
  client.get.mockImplementation((path: string) => {
    if (path === '/users') {
      if (failUsers) {
        failUsers = false;
        return Promise.reject(httpError(503, 'mongodb://internal-cluster/traceback'));
      }
      return Promise.resolve({ data: { items: [adminUser, targetUser] } });
    }
    if (path === '/roles') return Promise.resolve({ data: allRoleRecords });
    return Promise.resolve({ data: { items: [], next_cursor: null } });
  });

  open();
  expect(await screen.findByText('Kullanıcılar ve roller şu anda yüklenemedi. Lütfen tekrar dene.')).toBeTruthy();
  expect(screen.queryByText(/internal-cluster/)).toBeNull();

  await userEvent.setup().click(screen.getByRole('button', { name: 'Kullanıcıları yenile' }));
  await waitFor(() => expect(screen.getByText('staff@example.test')).toBeTruthy());
});

it('verifies persistence on manual refresh after post-create reload fails or omits the new user', async () => {
  const pendingUser: InternalUser = {
    id: 'user-99',
    email: 'pending@example.test',
    display_name: 'Pending User',
    roles: ['recruiter'],
    active: true,
  };
  const delayedUser: InternalUser = {
    id: 'user-100',
    email: 'delayed@example.test',
    display_name: 'Delayed User',
    roles: ['recruiter'],
    active: true,
  };
  let failReload = false;
  let directory: InternalUser[] = [adminUser];
  client.get.mockImplementation((path: string) => {
    if (path === '/users') {
      if (failReload) return Promise.reject(httpError(503));
      return Promise.resolve({ data: { items: directory } });
    }
    if (path === '/roles') return Promise.resolve({ data: allRoleRecords });
    return Promise.resolve({ data: { items: [], next_cursor: null } });
  });
  client.post
    .mockResolvedValueOnce({ data: pendingUser })
    .mockResolvedValueOnce({ data: delayedUser });

  open();
  await screen.findByText('Synthetic Admin');

  const user = userEvent.setup();
  failReload = true;
  await user.type(screen.getByLabelText('Display name'), 'Pending User');
  await user.type(screen.getByLabelText('Work email'), 'pending@example.test');
  await user.type(screen.getByLabelText('Temporary password'), 'synthetic-pass-1234');
  await user.click(screen.getByRole('button', { name: 'Create user' }));

  expect(await screen.findByText('Internal user created, but directory verification failed. Refresh to verify persistence.')).toBeTruthy();
  expect(screen.queryByText('Internal user created and verified.')).toBeNull();

  failReload = false;
  directory = [adminUser, pendingUser];
  await user.click(screen.getByRole('button', { name: 'Refresh users' }));

  expect(await screen.findByText('Internal user created and verified.')).toBeTruthy();
  expect(screen.queryByText('Internal user created, but directory verification failed. Refresh to verify persistence.')).toBeNull();
  expect(screen.getByText('pending@example.test')).toBeTruthy();

  await user.type(screen.getByLabelText('Display name'), 'Delayed User');
  await user.type(screen.getByLabelText('Work email'), 'delayed@example.test');
  await user.type(screen.getByLabelText('Temporary password'), 'synthetic-pass-1234');
  await user.click(screen.getByRole('button', { name: 'Create user' }));

  expect(await screen.findByText('Internal user created, but the reloaded directory did not include the account yet. Refresh to verify.')).toBeTruthy();
  expect(screen.queryByText('Internal user created and verified.')).toBeNull();

  directory = [adminUser, pendingUser, delayedUser];
  await user.click(screen.getByRole('button', { name: 'Refresh users' }));

  expect(await screen.findByText('Internal user created and verified.')).toBeTruthy();
  expect(screen.queryByText('Internal user created, but the reloaded directory did not include the account yet. Refresh to verify.')).toBeNull();
  expect(screen.getByText('delayed@example.test')).toBeTruthy();
});

it('confirms deactivation, blocks self/inactive rows and reloads the inactive server state (#96)', async () => {
  const inactive = { ...targetUser, id: 'inactive-3', email: 'inactive@example.test', active: false };
  let directory = [adminUser, targetUser, inactive];
  mockDirectory(() => directory);
  let finish: (value: unknown) => void = () => {};
  client.post.mockImplementation(() => new Promise(resolve => { finish = resolve; }));
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  const view = open();
  await screen.findByText(targetUser.email);
  expect((screen.getByRole('button', { name: 'Deactivate account: admin@example.test' }) as HTMLButtonElement).disabled).toBe(true);
  expect((screen.getByRole('button', { name: 'Deactivate account: inactive@example.test' }) as HTMLButtonElement).disabled).toBe(true);
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }));
  expect(client.post).not.toHaveBeenCalled();
  await user.click(screen.getByRole('button', { name: 'Cancel deactivation' }));
  expect(screen.queryByRole('button', { name: 'Confirm deactivation' })).toBeNull();
  await user.click(screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }));
  await user.click(screen.getByRole('button', { name: 'Confirm deactivation' }));
  expect((screen.getByRole('button', { name: 'Confirm deactivation' }) as HTMLButtonElement).disabled).toBe(true);
  expect(client.post).toHaveBeenCalledTimes(1);
  expect(client.post).toHaveBeenCalledWith('/users/user-2/deactivate', undefined, expect.objectContaining({ headers: { Authorization: 'Bearer synthetic-admin-token' } }));
  directory = [adminUser, { ...targetUser, active: false }, inactive];
  finish({ data: { ...targetUser, active: false, password_hash: 'hidden', _audit: [] } });
  await screen.findByText('Account deactivation confirmed by the server.');
  await waitFor(() => expect((screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }) as HTMLButtonElement).disabled).toBe(true));
  expect(screen.queryByText('hidden')).toBeNull();
  expect(storage).not.toHaveBeenCalled();
  view.unmount(); open();
  await screen.findByText(targetUser.email);
  expect((screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }) as HTMLButtonElement).disabled).toBe(true);
});

it.each([[409, 'Only non-administrator accounts can be deactivated. Refresh the list; the account may have changed roles.'], [404, 'The selected user no longer exists. Refresh the user list.']] as const)('handles deactivation %s without claiming success (#96)', async (status, message) => {
  mockDirectory(() => [adminUser, targetUser]);
  client.post.mockRejectedValueOnce(httpError(status, 'private backend diagnostic'));
  open(); await screen.findByText(targetUser.email);
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }));
  await user.click(screen.getByRole('button', { name: 'Confirm deactivation' }));
  await screen.findByText(message);
  expect(screen.queryByText('Account deactivation confirmed by the server.')).toBeNull();
  expect(screen.queryByText('private backend diagnostic')).toBeNull();
});

it('replays an unconfirmed deactivation after 503 and preserves a confirmed receipt if refresh fails (#96)', async () => {
  let failRead = false;
  client.get.mockImplementation((path: string) => path === '/users' && failRead ? Promise.reject(httpError(503)) : Promise.resolve({ data: path === '/users' ? { items: [adminUser, targetUser] } : allRoleRecords }));
  client.post.mockRejectedValueOnce(httpError(503)).mockImplementationOnce(() => {
    failRead = true;
    return Promise.resolve({ data: { ...targetUser, active: false } });
  });
  open(); await screen.findByText(targetUser.email);
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }));
  await user.click(screen.getByRole('button', { name: 'Confirm deactivation' }));
  await screen.findByText('Deactivation could not be confirmed. Retry the same action or refresh the user list.');
  await user.click(screen.getByRole('button', { name: 'Confirm deactivation' }));
  await screen.findByText('Account deactivation confirmed by the server.');
  await screen.findByText('Could not load users and roles right now. Please try again.');
  expect(client.post.mock.calls[1].slice(0, 2)).toEqual(client.post.mock.calls[0].slice(0, 2));
});

it.each([401, 403])('handles deactivation permission rejection %s (#96)', async status => {
  mockDirectory(() => [adminUser, targetUser]);
  client.post.mockRejectedValueOnce(httpError(status));
  open(); await screen.findByText(targetUser.email);
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }));
  await user.click(screen.getByRole('button', { name: 'Confirm deactivation' }));
  if (status === 401) {
    await screen.findByRole('heading', { name: 'Welcome back' });
    expect(useAuth.getState().session).toBeNull();
  } else {
    await screen.findByText('You do not have administrator permission to manage internal users and roles.');
    expect(screen.queryByRole('button', { name: `Deactivate account: ${targetUser.email}` })).toBeNull();
  }
});

it('localizes deactivation confirmation and success in Turkish (#96)', async () => {
  useLanguage.setState({ language: 'tr' });
  let target = targetUser;
  mockDirectory(() => [adminUser, target]);
  client.post.mockImplementation(() => {
    target = { ...targetUser, active: false };
    return Promise.resolve({ data: target });
  });
  open(); await screen.findByText(targetUser.email);
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: `Hesabı devre dışı bırak: ${targetUser.email}` }));
  await user.click(screen.getByRole('button', { name: 'Devre dışı bırakmayı onayla' }));
  await screen.findByText('Hesabın devre dışı bırakıldığı sunucu tarafından doğrulandı.');
});

it.each([
  { ...targetUser, id: 'other-user', active: false },
  { ...targetUser, active: true },
  { ...targetUser, active: 'false' },
])('rejects an unverified deactivation receipt (#96)', async receipt => {
  const { deactivateUser } = await import('./users');
  client.post.mockResolvedValue({ data: receipt });
  await expect(deactivateUser(targetUser.id, new AbortController().signal)).rejects.toThrow('unavailable');
});

it('discloses a deactivation receipt that the refreshed list cannot verify (#96)', async () => {
  mockDirectory(() => [adminUser, targetUser]);
  client.post.mockResolvedValue({ data: { ...targetUser, active: false } });
  open(); await screen.findByText(targetUser.email);
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }));
  await user.click(screen.getByRole('button', { name: 'Confirm deactivation' }));
  await screen.findByText('The server confirmed deactivation, but the refreshed list did not confirm the inactive state. Refresh again to verify.');
});

it('aborts an in-flight deactivation when leaving user management (#96)', async () => {
  mockDirectory(() => [adminUser, targetUser]);
  let finish: (value: unknown) => void = () => {};
  client.post.mockImplementation(() => new Promise(resolve => { finish = resolve; }));
  const view = open(); await screen.findByText(targetUser.email);
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }));
  await user.click(screen.getByRole('button', { name: 'Confirm deactivation' }));
  const signal = client.post.mock.calls[0][2].signal as AbortSignal;
  view.unmount();
  expect(signal.aborted).toBe(true);
  finish({ data: { ...targetUser, active: false } });
  await Promise.resolve();
  expect(client.post).toHaveBeenCalledTimes(1);
});


it.each(['en', 'tr'] as const)('disables deactivation for every administrator role in %s (#96 Option A)', async language => {
  useLanguage.setState({ language });
  const otherAdmin: InternalUser = { ...targetUser, id: 'admin-2', email: 'other-admin@example.test', roles: ['administrator'] };
  const multiAdmin: InternalUser = { ...targetUser, id: 'admin-3', email: 'multi-admin@example.test', roles: ['recruiter', 'administrator'] };
  mockDirectory(() => [adminUser, otherAdmin, multiAdmin, targetUser]);
  open(); await screen.findByText(targetUser.email);
  const label = language === 'en' ? 'Deactivate account' : 'Hesabı devre dışı bırak';
  const user = userEvent.setup();
  for (const account of [adminUser, otherAdmin, multiAdmin]) {
    const button = screen.getByRole('button', { name: `${label}: ${account.email}` }) as HTMLButtonElement;
    expect(button.disabled).toBe(true);
    await user.click(button);
  }
  expect((screen.getByRole('button', { name: `${label}: ${targetUser.email}` }) as HTMLButtonElement).disabled).toBe(false);
  expect(client.post).not.toHaveBeenCalled();
});

it.each(['create', 'roles'])('clears previous deactivation verification after invalid %s input (#242)', async action => {
  mockDirectory(() => [adminUser, targetUser]);
  client.post.mockResolvedValue({ data: { ...targetUser, active: false } });
  open(); await screen.findByText(targetUser.email);
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: `Deactivate account: ${targetUser.email}` }));
  await user.click(screen.getByRole('button', { name: 'Confirm deactivation' }));
  const message = 'The server confirmed deactivation, but the refreshed list did not confirm the inactive state. Refresh again to verify.';
  await screen.findByText(message);
  if (action === 'create') {
    await user.click(screen.getByRole('button', { name: 'Create user' }));
    await screen.findByText(/Enter a display name, valid work email/);
  } else {
    await user.click(screen.getByLabelText(`Recruiter for ${targetUser.email}`));
    await user.click(screen.getByRole('button', { name: `Save roles: ${targetUser.email}` }));
    await screen.findByText('Select at least one role before saving.');
  }
  await user.click(screen.getByRole('button', { name: 'Refresh users' }));
  await screen.findByText(targetUser.email);
  expect(screen.queryByText(message)).toBeNull();
  expect(client.post).toHaveBeenCalledTimes(1);
});

it('keeps Turkish server conflict handling when a target is promoted to administrator (#96)', async () => {
  useLanguage.setState({ language: 'tr' });
  mockDirectory(() => [adminUser, targetUser]);
  client.post.mockRejectedValueOnce(httpError(409, 'private role update detail'));
  open(); await screen.findByText(targetUser.email);
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: `Hesabı devre dışı bırak: ${targetUser.email}` }));
  await user.click(screen.getByRole('button', { name: 'Devre dışı bırakmayı onayla' }));
  await screen.findByText('Yalnız yönetici olmayan hesaplar devre dışı bırakılabilir. Listeyi yenile; hesabın rolleri değişmiş olabilir.');
  expect(screen.queryByText('private role update detail')).toBeNull();
});
