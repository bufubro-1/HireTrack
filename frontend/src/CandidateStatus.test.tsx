import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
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
import { useLanguage } from './i18n';

const httpError = (status: number) => ({ isAxiosError: true, response: { status } });
const APP_ID = '507f1f77bcf86cd799439012';
const view = {
  id: APP_ID, job_id: '507f1f77bcf86cd799439011', state: 'Screened' as const,
  created_at: '2026-11-10T09:15:00Z', updated_at: '2026-11-11T09:15:00Z',
};
const session = { access_token: 'candidate-token-synthetic', token_type: 'bearer', expires_in: 900 };

const viewCalls = () => client.get.mock.calls.filter(([url]) => String(url).includes('candidate-view'));
let viewQueue: Array<() => Promise<unknown>> = [];
const failNextView = (status: number) => { viewQueue.push(() => Promise.reject(httpError(status))); };

beforeEach(() => {
  viewQueue = [];
  client.get.mockReset(); client.post.mockReset();
  client.post.mockImplementation((url: string) => {
    if (url === '/candidate-access-requests') return Promise.resolve({ status: 202, data: '' });
    if (url === '/candidate-access-sessions') return Promise.resolve({ status: 200, data: session });
    return Promise.reject(new Error(`Unexpected POST ${url}`));
  });
  client.get.mockImplementation((url: string) => {
    if (url === `/applications/${APP_ID}/candidate-view`) return viewQueue.length ? viewQueue.shift()!() : Promise.resolve({ data: view });
    if (url === '/jobs') return Promise.resolve({ data: { items: [], next_cursor: null } });
    return Promise.reject(new Error(`Unexpected GET ${url}`));
  });
});
afterEach(() => { cleanup(); vi.useRealTimers(); useLanguage.setState({ language: 'en' }); vi.restoreAllMocks(); });

function open() {
  render(<MemoryRouter initialEntries={['/status']}><App /></MemoryRouter>);
}
async function requestCode(user: ReturnType<typeof userEvent.setup>) {
  await user.type(await screen.findByLabelText(/Application reference/), APP_ID);
  await user.type(screen.getByLabelText('Email address'), 'candidate@example.test');
  await user.click(screen.getByRole('button', { name: 'Send code' }));
}
async function exchange(user: ReturnType<typeof userEvent.setup>, code = '12345678') {
  await user.type(await screen.findByLabelText('One-time code'), code);
  await user.click(screen.getByRole('button', { name: 'Show status' }));
}

it('completes request, exchange and own-status read with memory-only credentials and no AI data', async () => {
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  client.get.mockResolvedValue({ data: { ...view, ai_rating: 97, scorecard: 'internal', resume_url: 'https://example.test/r.pdf' } });
  const user = userEvent.setup();
  open();
  await requestCode(user);

  expect(client.post).toHaveBeenCalledWith('/candidate-access-requests', { application_id: APP_ID, email: 'candidate@example.test' }, expect.anything());
  expect(await screen.findByText(/If the details match an application, a one-time code will be sent/)).toBeTruthy();
  expect(screen.queryByText(/was sent|has been sent|delivered to/i)).toBeNull();
  expect((screen.getByRole('button', { name: 'Request a new code' }) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.getByText(/You can request a new code in \d+ seconds/)).toBeTruthy();

  await exchange(user);
  expect(client.post).toHaveBeenCalledWith('/candidate-access-sessions', { application_id: APP_ID, code: '12345678' }, expect.anything());
  expect(await screen.findByText('Screened')).toBeTruthy();
  expect(client.get).toHaveBeenCalledWith(`/applications/${APP_ID}/candidate-view`, expect.objectContaining({ headers: { Authorization: 'Bearer candidate-token-synthetic' } }));
  expect(screen.getByText(APP_ID)).toBeTruthy();
  expect(screen.queryByText(/97|internal|resume/i)).toBeNull();
  expect(document.body.textContent).not.toContain('candidate-token-synthetic');
  expect(document.body.textContent).not.toContain('12345678');
  expect(document.body.textContent).not.toContain('candidate@example.test');
  expect(storage).not.toHaveBeenCalled();

  await user.click(screen.getByRole('button', { name: 'Finish and clear' }));
  expect(await screen.findByRole('button', { name: 'Send code' })).toBeTruthy();
  expect((screen.getByLabelText(/Application reference/) as HTMLInputElement).value).toBe('');
});

it('validates required fields and shows sanitized request failures', async () => {
  const user = userEvent.setup();
  open();
  await user.click(await screen.findByRole('button', { name: 'Send code' }));
  expect(screen.getAllByText('This field is required.')).toHaveLength(2);
  expect(client.post).not.toHaveBeenCalled();

  await user.type(screen.getByLabelText(/Application reference/), APP_ID);
  await user.type(screen.getByLabelText('Email address'), 'not-an-email');
  await user.click(screen.getByRole('button', { name: 'Send code' }));
  expect(screen.getByText('Enter a valid email address.')).toBeTruthy();

  await user.clear(screen.getByLabelText('Email address'));
  await user.type(screen.getByLabelText('Email address'), 'candidate@example.test');
  client.post.mockRejectedValueOnce(httpError(422));
  await user.click(screen.getByRole('button', { name: 'Send code' }));
  expect(await screen.findByText(/Check the application reference and email address/)).toBeTruthy();

  client.post.mockRejectedValueOnce(httpError(503));
  await user.click(screen.getByRole('button', { name: 'Send code' }));
  expect(await screen.findByText('The service is unavailable right now. Try again shortly.')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Send code' })).toBeTruthy();
});

it('treats every invalid, expired, used or exhausted code the same and clears the typed code', async () => {
  const user = userEvent.setup();
  open();
  await requestCode(user);
  client.post.mockImplementation((url: string) => url === '/candidate-access-sessions' ? Promise.reject(httpError(401)) : Promise.resolve({ status: 202, data: '' }));
  await exchange(user, '00000000');

  expect(await screen.findByText(/invalid, expired, or already used/)).toBeTruthy();
  expect((screen.getByLabelText('One-time code') as HTMLInputElement).value).toBe('');
  expect(viewCalls()).toHaveLength(0);
  expect(screen.queryByText('Screened')).toBeNull();
});

it('asks for a fresh code when an exchange outcome is unconfirmed and never replays the code', async () => {
  const user = userEvent.setup();
  open();
  await requestCode(user);
  client.post.mockImplementation((url: string) => url === '/candidate-access-sessions' ? Promise.reject(new Error('network lost')) : Promise.resolve({ status: 202, data: '' }));
  await exchange(user);

  expect(await screen.findByText(/could not confirm the code/)).toBeTruthy();
  expect(client.post.mock.calls.filter(([url]) => url === '/candidate-access-sessions')).toHaveLength(1);
  expect(viewCalls()).toHaveLength(0);
  expect((screen.getByLabelText('One-time code') as HTMLInputElement).value).toBe('');
});

it('retries only the status read with the held token after a 503 and never exchanges the code twice', async () => {
  failNextView(503);
  const user = userEvent.setup();
  open();
  await requestCode(user);
  await exchange(user);

  expect(await screen.findByText('The service is unavailable right now. Try again shortly.')).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Try again' }));
  expect(await screen.findByText('Screened')).toBeTruthy();
  expect(client.post.mock.calls.filter(([url]) => url === '/candidate-access-sessions')).toHaveLength(1);
  expect(viewCalls()).toHaveLength(2);
  expect(viewCalls()[1][1].headers).toEqual({ Authorization: 'Bearer candidate-token-synthetic' });
});

it('returns to the request step when the own-read session is rejected or the application is outside scope', async () => {
  failNextView(401);
  const user = userEvent.setup();
  open();
  await requestCode(user);
  await exchange(user);
  expect(await screen.findByText(/secure session expired/)).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Send code' })).toBeTruthy();
  expect(screen.queryByText('Screened')).toBeNull();
  cleanup();

  failNextView(404);
  open();
  await requestCode(user);
  await exchange(user);
  expect(await screen.findByText('No application was found for this session.')).toBeTruthy();
  expect(screen.queryByText('Screened')).toBeNull();
});

it('enforces the 60-second resend wait and the 900-second session expiry', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
  open();
  await requestCode(user);
  const resend = await screen.findByRole('button', { name: 'Request a new code' }) as HTMLButtonElement;
  expect(resend.disabled).toBe(true);

  await act(async () => { vi.advanceTimersByTime(61_000); });
  await waitFor(() => expect((screen.getByRole('button', { name: 'Request a new code' }) as HTMLButtonElement).disabled).toBe(false));

  await exchange(user);
  expect(await screen.findByText('Screened')).toBeTruthy();
  await act(async () => { vi.advanceTimersByTime(900_000); });
  expect(await screen.findByText(/secure session expired/)).toBeTruthy();
  expect(screen.queryByText('Screened')).toBeNull();
});

it('localizes the lookup to Turkish', async () => {
  useLanguage.setState({ language: 'tr' });
  open();
  expect(await screen.findByRole('heading', { name: 'Başvuru durumunu sorgula' })).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Kod gönder' })).toBeTruthy();
});

it('disables request inputs while a verification code request is in flight', async () => {
  let resolveRequest!: () => void;
  client.post.mockImplementationOnce(() => new Promise(resolve => { resolveRequest = () => resolve({ status: 202, data: {} }); }));
  const user = userEvent.setup();
  open();
  await user.type(await screen.findByLabelText('Application reference'), APP_ID);
  await user.type(screen.getByLabelText('Email address'), 'candidate@example.test');
  await user.click(screen.getByRole('button', { name: 'Send code' }));

  expect((screen.getByLabelText('Application reference') as HTMLInputElement).disabled).toBe(true);
  expect((screen.getByLabelText('Email address') as HTMLInputElement).disabled).toBe(true);

  await act(async () => { resolveRequest(); });
  expect(await screen.findByLabelText('One-time code')).toBeTruthy();
});

it('aborts a pending status read when the session expires', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  let resolveRetry!: (value: unknown) => void;
  let readAttempt = 0;
  client.get.mockImplementation((url: string) => {
    if (!url.includes('candidate-view')) return Promise.resolve({ data: { items: [], next_cursor: null } });
    readAttempt += 1;
    if (readAttempt === 1) return Promise.reject(httpError(503));
    return new Promise(resolve => { resolveRetry = resolve; });
  });
  client.post
    .mockResolvedValueOnce({ status: 202, data: {} })
    .mockResolvedValueOnce({ status: 200, data: { access_token: 'tok-1', token_type: 'bearer', expires_in: 900 } });

  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
  open();
  await requestCode(user);
  await exchange(user);
  await user.click(await screen.findByRole('button', { name: 'Try again' }));

  await waitFor(() => expect(viewCalls()).toHaveLength(2));
  const retrySignal = viewCalls()[1][1].signal as AbortSignal;
  expect(retrySignal.aborted).toBe(false);

  await act(async () => { vi.advanceTimersByTime(900_000); });
  expect(retrySignal.aborted).toBe(true);
  expect(await screen.findByText(/secure session expired/)).toBeTruthy();

  await act(async () => {
    resolveRetry({ status: 200, data: { application_id: APP_ID, state: 'Offer', updated_at: '2026-11-12T10:00:00Z' } });
  });
  expect(screen.queryByText('Offer')).toBeNull();
});
