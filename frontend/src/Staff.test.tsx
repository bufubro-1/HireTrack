import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import App from './App';
import { useAuth } from './auth';
import { useLanguage } from './i18n';
import * as jobs from './jobs';

afterEach(() => { cleanup(); useAuth.getState().logout(); useLanguage.setState({ language: 'en' }); vi.restoreAllMocks(); });
function open(path = '/staff') { render(<MemoryRouter initialEntries={[path]}><App/></MemoryRouter>); }

it('redirects an unauthenticated visitor to staff sign in', async () => {
  open();
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeTruthy();
  expect(screen.queryByText('Sample Candidate A')).toBeNull();
  expect(screen.queryByLabelText('Password')).toBeNull();
});
it('opens a labeled demo, filters applications, and signs out', async () => {
  const user = userEvent.setup(); open();
  await user.click(await screen.findByRole('button', { name: 'Explore recruiter demo' }));
  expect(screen.getByRole('heading', { name: 'Your recruitment overview' })).toBeTruthy();
  expect(screen.getByText(/not linked to the candidate preview form/)).toBeTruthy();
  await user.selectOptions(screen.getByLabelText('Role'), 'demo-frontend');
  expect(screen.getByText('Sample Candidate A')).toBeTruthy();
  expect(screen.queryByText('Sample Candidate B')).toBeNull();
  await user.selectOptions(screen.getByLabelText('Stage'), 'Rejected');
  expect(screen.getByText('No applications match these filters.')).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Sign out' }));
  expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeTruthy();
  expect(useAuth.getState().session).toBeNull();
});
it('blocks an interviewer from the recruiter workspace', async () => {
  useAuth.setState({ session: { user: { id: 'test', email: 'interviewer@example.com', active: true, roles: ['interviewer'] }, token: null, demo: true, expiresAt: Date.now() + 60000 } });
  open();
  expect(await screen.findByRole('heading', { name: 'Your role cannot access this recruitment workspace.' })).toBeTruthy();
  expect(screen.queryByText('Sample Candidate A')).toBeNull();
});
it('does not display recruitment data after session expiration', async () => {
  useAuth.setState({ session: { user: { id: 'test', email: 'recruiter@example.com', active: true, roles: ['recruiter'] }, token: null, demo: true, expiresAt: Date.now() - 1 } });
  open();
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeTruthy();
  expect(screen.queryByText('Sample Candidate A')).toBeNull();
});
it('keeps staff sign in available when public jobs fail to load', async () => {
  vi.spyOn(jobs, 'listJobs').mockRejectedValue(new Error('offline'));
  open('/staff/login');
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeTruthy();
  expect(screen.queryByText('We could not load the job openings.')).toBeNull();
});
it('translates the staff workspace without changing stage values', async () => {
  const user = userEvent.setup(); open();
  await user.click(await screen.findByRole('button', { name: 'Explore recruiter demo' }));
  await user.selectOptions(screen.getByLabelText('Language'), 'tr');
  expect(screen.getByRole('heading', { name: 'İşe alım sürecine genel bakış' })).toBeTruthy();
  await user.selectOptions(screen.getByLabelText('Aşama'), 'Technical Interview');
  expect(screen.getByText('Sample Candidate C')).toBeTruthy();
  expect(screen.queryByText('Sample Candidate A')).toBeNull();
});
