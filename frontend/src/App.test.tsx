import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import App from './App';
import { useLanguage } from './i18n';
import * as jobs from './jobs';
afterEach(() => { cleanup(); useLanguage.setState({ language: 'en' }); vi.restoreAllMocks(); });
it('filters roles by skills and clears empty results', async () => {
  const user = userEvent.setup(); render(<MemoryRouter><App/></MemoryRouter>);
  await screen.findByText('Frontend Engineer');
  await user.type(screen.getByRole('textbox'), 'TypeScript');
  expect(screen.queryByText('Backend Engineer')).toBeNull();
  await user.clear(screen.getByRole('textbox')); await user.type(screen.getByRole('textbox'), 'missing-skill');
  expect(screen.getByText('No roles match your search.')).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Clear filters' }));
  expect(screen.getByText('Backend Engineer')).toBeTruthy();
});
it('opens role details and switches interface language', async () => {
  const user = userEvent.setup(); render(<MemoryRouter><App/></MemoryRouter>);
  await user.click(await screen.findByRole('link', { name: 'View role: Frontend Engineer' }));
  expect(screen.getByRole('heading', { name: 'Required qualifications' })).toBeTruthy();
  await user.selectOptions(screen.getByRole('combobox'), 'tr');
  expect(screen.getByRole('heading', { name: 'Gerekli nitelikler' })).toBeTruthy();
  expect(document.documentElement.lang).toBe('tr');
});
it('shows an unknown role without offering an application', async () => {
  render(<MemoryRouter initialEntries={['/jobs/unknown']}><App/></MemoryRouter>);
  expect(await screen.findByRole('heading', { name: 'This job opening was not found.' })).toBeTruthy();
  expect(screen.queryByText('Application form coming next')).toBeNull();
});
it('allows retry after a service failure', async () => {
  const user = userEvent.setup(); vi.spyOn(jobs, 'listJobs').mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce(jobs.demoJobs);
  render(<MemoryRouter><App/></MemoryRouter>);
  await user.click(await screen.findByRole('button', { name: 'Try again' }));
  expect(await screen.findByText('Frontend Engineer')).toBeTruthy();
});
it('keeps application status lookup unavailable in the preview and out of the header', async () => {
  render(<MemoryRouter initialEntries={['/status']}><App/></MemoryRouter>);
  expect(await screen.findByText(/available only in the live service/)).toBeTruthy();
  expect(screen.queryByLabelText(/Application reference/)).toBeNull();
  expect(screen.queryByRole('link', { name: 'Check application status' })).toBeNull();
});
