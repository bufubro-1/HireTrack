import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import App from './App';
import { useLanguage } from './i18n';

afterEach(() => { cleanup(); useLanguage.setState({ language: 'en' }); vi.restoreAllMocks(); });
function openForm() { render(<MemoryRouter initialEntries={['/jobs/demo-frontend/apply']}><App /></MemoryRouter>); }
async function fillContact(user: ReturnType<typeof userEvent.setup>) {
  await user.type(await screen.findByLabelText('Full name'), 'Demo Candidate');
  await user.type(screen.getByLabelText('Email address'), 'candidate@example.com');
}
const pdf = () => new File(['%PDF-1.4 synthetic sample'], 'sample.pdf', { type: 'application/pdf' });

it('validates required fields and focuses the first error', async () => {
  const user = userEvent.setup(); openForm();
  await user.click(await screen.findByRole('button', { name: 'Review demo application' }));
  expect(screen.getAllByText('This field is required.')).toHaveLength(2);
  expect(screen.getByText('Select a PDF resume to continue.')).toBeTruthy();
  expect(document.activeElement).toBe(screen.getByLabelText('Full name'));
});
it('rejects non-PDF and empty files, and permits removing a valid selection', async () => {
  const user = userEvent.setup({ applyAccept: false }); openForm();
  const input = await screen.findByLabelText('Choose a PDF resume');
  await user.upload(input, new File(['text'], 'resume.txt', { type: 'text/plain' }));
  expect(screen.getByText(/Choose a non-empty PDF/)).toBeTruthy();
  await user.upload(input, new File([], 'empty.pdf', { type: 'application/pdf' }));
  expect(screen.queryByRole('button', { name: 'Remove file' })).toBeNull();
  await user.upload(input, pdf());
  expect(screen.getByText(/Selected file: sample.pdf/)).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Remove file' }));
  expect((input as HTMLInputElement).value).toBe('');
});
it('supports review/edit and clears data on demo completion without transmitting it', async () => {
  const user = userEvent.setup(); openForm();
  await fillContact(user);
  await user.upload(screen.getByLabelText('Choose a PDF resume'), pdf());
  const fetchSpy = vi.spyOn(globalThis, 'fetch');
  const xhrSpy = vi.spyOn(XMLHttpRequest.prototype, 'send');
  const storageSpy = vi.spyOn(Storage.prototype, 'setItem');
  await user.click(screen.getByRole('button', { name: 'Review demo application' }));
  expect(screen.getByText('candidate@example.com')).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Edit details' }));
  expect((screen.getByLabelText('Full name') as HTMLInputElement).value).toBe('Demo Candidate');
  await user.click(screen.getByRole('button', { name: 'Review demo application' }));
  await user.click(screen.getByRole('button', { name: 'Finish demo' }));
  expect(screen.getByRole('heading', { name: 'Demo completed' })).toBeTruthy();
  expect(screen.queryByText('candidate@example.com')).toBeNull();
  expect(fetchSpy).not.toHaveBeenCalled(); expect(xhrSpy).not.toHaveBeenCalled(); expect(storageSpy).not.toHaveBeenCalled();
});
it('translates validation errors when language changes', async () => {
  const user = userEvent.setup(); openForm();
  await user.click(await screen.findByRole('button', { name: 'Review demo application' }));
  await user.selectOptions(screen.getByRole('combobox'), 'tr');
  expect(screen.getByLabelText('Ad soyad')).toBeTruthy();
  expect(screen.getAllByText('Bu alan zorunludur.')).toHaveLength(2);
});
it('rejects invalid email and short phone numbers', async () => {
  const user = userEvent.setup(); openForm();
  await fillContact(user);
  await user.clear(screen.getByLabelText('Email address'));
  await user.type(screen.getByLabelText('Email address'), 'invalid-email');
  await user.type(screen.getByLabelText('Phone number (optional)'), '123');
  await user.upload(screen.getByLabelText('Choose a PDF resume'), pdf());
  await user.click(screen.getByRole('button', { name: 'Review demo application' }));
  expect(screen.getByText('Enter a valid email address.')).toBeTruthy();
  expect(screen.getByText('Use 7–32 characters for your phone number.')).toBeTruthy();
});
