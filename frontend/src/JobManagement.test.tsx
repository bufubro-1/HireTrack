import { afterEach, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import App from './App';
import { startDemoSession, useAuth } from './auth';
import { useDemoJobs } from './jobs';
import { useLanguage } from './i18n';

afterEach(() => { cleanup(); useAuth.getState().logout(); useLanguage.setState({ language: 'en' }); });
function open(path = '/staff/jobs') {
  startDemoSession();
  render(<MemoryRouter initialEntries={[path]}><App/></MemoryRouter>);
}
async function completeJob(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText('Job title'), 'Demo Platform Engineer');
  await user.type(screen.getByLabelText('Job description'), 'Build reliable platforms with a collaborative team.');
  await user.type(screen.getByLabelText('Location'), 'Remote');
  await user.type(screen.getByLabelText('Employment type'), 'Full-time');
  await user.type(screen.getByLabelText('Required qualifications'), 'Python\nAPI development');
}
it('creates a draft, publishes it to the public portal, and closes it', async () => {
  const user = userEvent.setup(); open();
  await user.click(screen.getByRole('button', { name: 'Create job' }));
  await completeJob(user);
  await user.click(screen.getByRole('button', { name: 'Save demo draft' }));
  expect(screen.getByText('Draft')).toBeTruthy();
  const draft = useDemoJobs.getState().jobs.find(job => job.title === 'Demo Platform Engineer')!;
  expect(draft.status).toBe('draft');
  expect(draft.qualifications.required).toEqual(['Python', 'API development']);
  await user.click(screen.getByRole('link', { name: 'HireTrack Careers' }));
  expect(screen.queryByRole('heading', { name: 'Demo Platform Engineer' })).toBeNull();
  await user.click(screen.getByRole('link', { name: 'Recruitment workspace' }));
  await user.click(screen.getByRole('link', { name: 'Job openings' }));
  await user.click(screen.getByRole('button', { name: 'Publish demo job: Demo Platform Engineer' }));
  await user.click(screen.getByRole('link', { name: 'HireTrack Careers' }));
  expect(await screen.findByRole('heading', { name: 'Demo Platform Engineer' })).toBeTruthy();
  await user.click(screen.getByRole('link', { name: 'Recruitment workspace' }));
  await user.click(screen.getByRole('link', { name: 'Job openings' }));
  await user.click(screen.getByRole('button', { name: 'Close demo job: Demo Platform Engineer' }));
  expect(useDemoJobs.getState().jobs.find(job => job.id === draft.id)?.status).toBe('closed');
  await user.click(screen.getByRole('link', { name: 'HireTrack Careers' }));
  expect(screen.queryByRole('heading', { name: 'Demo Platform Engineer' })).toBeNull();
});
it('edits a published job without changing its publication state', async () => {
  const user = userEvent.setup(); open('/staff/jobs/demo-frontend/edit');
  await user.clear(screen.getByLabelText('Job title'));
  await user.type(screen.getByLabelText('Job title'), 'Senior Frontend Engineer');
  await user.click(screen.getByRole('button', { name: 'Save demo changes' }));
  expect(screen.getByRole('heading', { name: 'Senior Frontend Engineer' })).toBeTruthy();
  expect(useDemoJobs.getState().jobs.find(job => job.id === 'demo-frontend')?.status).toBe('published');
});
it('validates fields and oversized qualification entries in both languages', async () => {
  const user = userEvent.setup(); open('/staff/jobs/new');
  await user.click(screen.getByRole('button', { name: 'Save demo draft' }));
  expect(screen.getByText('Use 3–160 characters.')).toBeTruthy();
  expect(document.activeElement).toBe(screen.getByLabelText('Job title'));
  await user.type(screen.getByLabelText('Required qualifications'), 'x'.repeat(201));
  await user.click(screen.getByRole('button', { name: 'Save demo draft' }));
  expect(screen.getByText('Use at most 30 qualifications with 1–200 characters each.')).toBeTruthy();
  await user.selectOptions(screen.getByLabelText('Language'), 'tr');
  expect(screen.getByText('En fazla 30 nitelik, her biri 1–200 karakter olmalıdır.')).toBeTruthy();
  expect(useDemoJobs.getState().jobs).toHaveLength(3);
});
it('keeps hiring managers read-only, including direct edit routes', async () => {
  startDemoSession();
  const session = useAuth.getState().session!;
  useAuth.setState({ session: { ...session, user: { ...session.user, roles: ['hiring_manager'] } } });
  render(<MemoryRouter initialEntries={['/staff/jobs/demo-frontend/edit']}><App/></MemoryRouter>);
  expect(screen.getByRole('alert').textContent).toContain('cannot change');
  expect(screen.queryByLabelText('Job title')).toBeNull();
});
it('discards demo changes on sign out', async () => {
  const user = userEvent.setup(); open('/staff/jobs/demo-frontend/edit');
  await user.clear(screen.getByLabelText('Job title'));
  await user.type(screen.getByLabelText('Job title'), 'Temporary Demo Title');
  await user.click(screen.getByRole('button', { name: 'Save demo changes' }));
  await user.click(screen.getByRole('button', { name: 'Sign out' }));
  expect(useDemoJobs.getState().jobs.find(job => job.id === 'demo-frontend')?.title).toBe('Frontend Engineer');
});
