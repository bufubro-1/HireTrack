import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import App from './App';
import { startDemoSession, useAuth } from './auth';
import { useLanguage } from './i18n';
import * as data from './demo-applications';

afterEach(() => { cleanup(); useAuth.getState().logout(); useLanguage.setState({ language: 'en' }); vi.restoreAllMocks(); data.demoApplications[2].stage = 'Technical Interview'; });
function open(path: string) { render(<MemoryRouter initialEntries={[path]}><App/></MemoryRouter>); }

it('opens the interviewer demo with only the assigned candidate', async () => {
  const user = userEvent.setup(); open('/staff/login');
  await user.click(await screen.findByRole('button', { name: 'Explore interviewer demo' }));
  expect(screen.getByRole('heading', { name: 'Assigned interviews' })).toBeTruthy();
  expect(screen.getByText('Sample Candidate C')).toBeTruthy();
  expect(screen.queryByText('Sample Candidate A')).toBeNull();
});
it('denies a recruiter and an unassigned interviewer direct scorecard access', () => {
  startDemoSession(); open('/interviews/demo-app-3/scorecard');
  expect(screen.getByRole('alert').textContent).toContain('You cannot access');
  cleanup(); startDemoSession('interviewer'); open('/interviews/demo-app-1/scorecard');
  expect(screen.getByRole('alert').textContent).toContain('You cannot access');
  expect(screen.queryByLabelText('Written feedback')).toBeNull();
});
it('validates feedback, permits editing, and clears the completed demo without a stage transition', async () => {
  const user = userEvent.setup(); startDemoSession('interviewer'); open('/interviews/demo-app-3/scorecard');
  await user.click(screen.getByRole('button', { name: 'Review demo scorecard' }));
  const field = screen.getByLabelText('Written feedback');
  expect(document.activeElement).toBe(field);
  expect(field.getAttribute('aria-invalid')).toBe('true');
  await user.type(field, 'Synthetic evidence for review.');
  await user.click(screen.getByRole('button', { name: 'Review demo scorecard' }));
  await user.click(screen.getByRole('button', { name: 'Edit feedback' }));
  expect((screen.getByLabelText('Written feedback') as HTMLTextAreaElement).value).toBe('Synthetic evidence for review.');
  await user.click(screen.getByRole('button', { name: 'Review demo scorecard' }));
  await user.click(screen.getByRole('button', { name: 'Finish demo' }));
  expect(screen.getByRole('heading', { name: 'Scorecard demo completed' })).toBeTruthy();
  expect(screen.queryByText('Synthetic evidence for review.')).toBeNull();
  expect(data.demoApplications[2].stage).toBe('Technical Interview');
});
it('rechecks the application stage before completing the scorecard demo', async () => {
  const user = userEvent.setup(); startDemoSession('interviewer'); open('/interviews/demo-app-3/scorecard');
  await user.type(screen.getByLabelText('Written feedback'), 'Synthetic evidence.');
  await user.click(screen.getByRole('button', { name: 'Review demo scorecard' }));
  data.demoApplications[2].stage = 'Screened';
  await user.click(screen.getByRole('button', { name: 'Finish demo' }));
  expect(screen.getByRole('alert').textContent).toContain('no longer in Technical Interview');
  expect(screen.queryByRole('heading', { name: 'Scorecard demo completed' })).toBeNull();
});
it('shows an empty assignment state in Turkish', () => {
  startDemoSession('interviewer');
  const session = useAuth.getState().session!;
  useAuth.setState({ session: { ...session, user: { ...session.user, id: 'unassigned' } } });
  useLanguage.setState({ language: 'tr' }); open('/interviews');
  expect(screen.getByText('Atanmış görüşme yok.')).toBeTruthy();
});
it('keeps uncertain and failed assessments available for human review', async () => {
  startDemoSession(); open('/staff/applications/demo-app-2');
  expect(await screen.findByText(/A reliable fit rating is not available/)).toBeTruthy();
  cleanup(); open('/staff/applications/demo-app-4');
  expect(await screen.findByText('Resume processing failed. The application is preserved for manual review.')).toBeTruthy();
  expect(screen.getByRole('heading', { name: 'Sample Candidate D' })).toBeTruthy();
});
it('recovers from a candidate detail load error and handles a missing record', async () => {
  const user = userEvent.setup();
  vi.spyOn(data, 'getDemoApplication').mockRejectedValueOnce(new Error('offline'));
  startDemoSession(); open('/staff/applications/demo-app-1');
  expect(await screen.findByText('The candidate could not be loaded.')).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Try again' }));
  expect(await screen.findByRole('heading', { name: 'Sample Candidate A' })).toBeTruthy();
  cleanup(); open('/staff/applications/missing');
  expect(await screen.findByText('Application not found.')).toBeTruthy();
});
it('redirects an expired interviewer session before rendering candidate data', async () => {
  startDemoSession('interviewer');
  useAuth.setState({ session: { ...useAuth.getState().session!, expiresAt: Date.now() - 1 } });
  open('/interviews/demo-app-3/scorecard');
  expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeTruthy();
  expect(screen.queryByText('Sample Candidate C')).toBeNull();
});
