import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import userEvent from '@testing-library/user-event';
import axios from 'axios';
import App from './App';
import { useAuth } from './auth';

afterEach(() => { cleanup(); useAuth.getState().logout(); vi.restoreAllMocks(); });

it('loads protected requisitions using the live session token', async () => {
  const get = vi.spyOn(axios, 'get').mockResolvedValue({ data: { items: [{ id: '1', title: 'Synthetic opening', status: 'draft' }] } });
  useAuth.setState({ session: { user: { id: '1', email: 'staff@example.test', roles: ['recruiter'], active: true }, token: 'synthetic-token', demo: false, expiresAt: Date.now() + 60000 } });
  render(<MemoryRouter initialEntries={['/staff/jobs']}><App/></MemoryRouter>);
  expect(await screen.findByText('Synthetic opening — draft')).toBeTruthy();
  expect(get.mock.calls[0][1]?.headers).toEqual({ Authorization: 'Bearer synthetic-token' });
});

it('creates a draft using the protected API and reloads the list', async () => {
  const get = vi.spyOn(axios, 'get').mockResolvedValueOnce({ data: { items: [] } }).mockResolvedValueOnce({ data: { items: [{ id: '2', title: 'Created role', status: 'draft' }] } }).mockResolvedValue({ data: { items: [{ id: '2', title: 'Created role', status: 'published' }] } });
  const post = vi.spyOn(axios, 'post').mockResolvedValue({ data: { id: '2', status: 'draft' } });
  useAuth.setState({ session: { user: { id: '1', email: 'staff@example.test', roles: ['recruiter'], active: true }, token: 'synthetic-token', demo: false, expiresAt: Date.now() + 60000 } });
  const user = userEvent.setup();
  render(<MemoryRouter initialEntries={['/staff/jobs']}><App/></MemoryRouter>);
  await user.type(await screen.findByLabelText('Job title'), 'Created role');
  await user.type(screen.getByLabelText('Job description'), 'A synthetic description for testing.');
  await user.type(screen.getByLabelText('Location'), 'Remote');
  await user.type(screen.getByLabelText('Employment type'), 'Full-time');
  await user.type(screen.getByLabelText('Required qualifications (one per line)'), 'Python');
  await user.click(screen.getByRole('button', { name: 'Save draft' }));
  expect(await screen.findByText('Created role — draft')).toBeTruthy();
  expect(post).toHaveBeenCalledWith(expect.stringContaining('/requisitions'), expect.objectContaining({ title: 'Created role', qualifications: { required: ['Python'], preferred: [] } }), expect.objectContaining({ headers: { Authorization: 'Bearer synthetic-token' } }));
  await user.click(screen.getByRole('button', { name: 'Publish Created role' }));
  expect(await screen.findByText('Created role — published')).toBeTruthy();
  expect(post).toHaveBeenCalledWith(expect.stringContaining('/requisitions/2/publish'), {}, expect.objectContaining({ headers: { Authorization: 'Bearer synthetic-token' } }));
  expect(get).toHaveBeenCalledTimes(3);
});
