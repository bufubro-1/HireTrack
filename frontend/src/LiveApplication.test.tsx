import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
const client = vi.hoisted(() => {
  import.meta.env.VITE_USE_MOCKS = 'false';
  return { get: vi.fn(), post: vi.fn(), put: vi.fn() };
});
vi.mock('axios', async importOriginal => { const actual = await importOriginal<typeof import('axios')>(); return { default: { ...actual.default, create: () => client } }; });
import App from './App';
import { useLanguage } from './i18n';
import { getJob } from './jobs';

const publishedJob = {
  id: '507f1f77bcf86cd799439011', title: 'Live Frontend Engineer', location: 'Remote', employment_type: 'Full-time',
  description: 'Build reliable candidate and recruiter workflows.', qualifications: { required: ['React', 'TypeScript'], preferred: ['Testing'] },
  status: 'published' as const, created_at: '2026-11-06T09:00:00Z', updated_at: '2026-11-06T09:00:00Z',
};
const uploadTarget = {
  object_key: 'resumes/507f1f77bcf86cd799439012/sample.pdf',
  upload_url: 'https://storage.example.test/signed-put',
  upload_headers: { 'Content-Type': 'application/pdf', 'x-amz-meta-application': '507f1f77bcf86cd799439012' },
  expires_at: '2026-11-06T10:15:00Z',
  completion_token: 'secret-completion-token-xyz',
  completion_expires_at: '2026-11-06T10:15:00Z',
};
const httpError = (status: number) => ({ isAxiosError: true, response: { status } });
const samplePdf = () => new File(['%PDF-1.4 synthetic live resume'], 'candidate.pdf', { type: 'application/pdf' });

beforeEach(() => {
  client.get.mockReset(); client.post.mockReset(); client.put.mockReset();
  client.get.mockResolvedValue({ data: { items: [publishedJob], next_cursor: null } });
});
afterEach(() => { cleanup(); useLanguage.setState({ language: 'en' }); vi.restoreAllMocks(); });

async function openAndFillReview() {
  const user = userEvent.setup();
  render(<MemoryRouter initialEntries={[`/jobs/${publishedJob.id}`]}><App /></MemoryRouter>);
  await user.click(await screen.findByRole('link', { name: 'Start application' }));
  await user.type(await screen.findByLabelText('Full name'), 'Synthetic Candidate');
  await user.type(screen.getByLabelText('Email address'), 'candidate@example.test');
  await user.type(screen.getByLabelText('Phone number (optional)'), '+905551112233');
  await user.upload(screen.getByLabelText('Choose a PDF resume'), samplePdf());
  await user.click(screen.getByRole('button', { name: 'Review application' }));
  return user;
}

it.each([401, 429])('stops initiation %s with the existing reference and no blind retry (#85/#91)', async status => {
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  client.post.mockResolvedValueOnce({ data: { application: { id: '507f1f77bcf86cd799439012', state: 'Applied' }, upload_secret: 'synthetic-dead-grant' } })
    .mockRejectedValueOnce(httpError(status));
  const user = await openAndFillReview();
  await user.click(screen.getByRole('button', { name: 'Submit application' }));
  expect(await screen.findByText(status === 401
    ? 'Your resume upload session has expired. It cannot be retried from this page.'
    : 'The resume upload attempt limit has been reached. It cannot be retried from this page.')).toBeTruthy();
  expect(screen.getByText('507f1f77bcf86cd799439012')).toBeTruthy();
  expect(screen.getByText(/Your application record exists, but the resume upload could not be confirmed/)).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Retry resume upload' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Submit application' })).toBeNull();
  expect(screen.queryByRole('button', { name: 'Edit details' })).toBeNull();
  expect(screen.queryByLabelText('Choose a PDF resume')).toBeNull();
  expect(screen.queryByRole('heading', { name: 'Application received' })).toBeNull();
  expect(document.body.textContent).not.toContain('synthetic-dead-grant');
  await user.selectOptions(screen.getByLabelText('Language'), 'tr');
  expect(screen.getByText(status === 401
    ? 'Özgeçmiş yükleme oturumunun süresi doldu. Bu sayfadan yeniden denenemez.'
    : 'Özgeçmiş yükleme denemesi sınırına ulaşıldı. Bu sayfadan yeniden denenemez.')).toBeTruthy();
  await user.selectOptions(screen.getByLabelText('Dil'), 'en');
  await user.click(within(screen.getByRole('main')).getByRole('link', { name: 'Check application status' }));
  expect((await screen.findByLabelText('Application reference') as HTMLInputElement).value).toBe('507f1f77bcf86cd799439012');
  expect(client.post).toHaveBeenCalledTimes(2);
  expect(client.post.mock.calls.filter(([path]) => path === '/applications')).toHaveLength(1);
  expect(client.put).not.toHaveBeenCalled();
  expect(storage).not.toHaveBeenCalled();
});

it('submits an application, uploads the PDF with signed headers, completes verification, and stores no secrets', async () => {
  const storage = vi.spyOn(Storage.prototype, 'setItem');
  client.post
    .mockResolvedValueOnce({ data: { application: { id: '507f1f77bcf86cd799439012', state: 'Applied' }, upload_secret: 'secret-upload-grant-123' } })
    .mockResolvedValueOnce({ data: uploadTarget })
    .mockResolvedValueOnce({ data: { application_id: '507f1f77bcf86cd799439012', processing_status: 'pending' } });
  client.put.mockResolvedValueOnce({ status: 200 });

  const user = await openAndFillReview();
  await user.click(screen.getByRole('button', { name: 'Submit application' }));

  expect(await screen.findByRole('heading', { name: 'Application received' })).toBeTruthy();
  expect(screen.getByText('Applied')).toBeTruthy();
  expect(screen.getByText('507f1f77bcf86cd799439012')).toBeTruthy();
  expect(document.body.textContent).not.toContain('secret-upload-grant-123');
  expect(document.body.textContent).not.toContain('secret-completion-token-xyz');
  expect(storage).not.toHaveBeenCalled();

  expect(client.post).toHaveBeenNthCalledWith(1, '/applications', {
    job_id: publishedJob.id,
    candidate: { full_name: 'Synthetic Candidate', email: 'candidate@example.test', phone: '+905551112233' },
  }, expect.objectContaining({ signal: expect.any(AbortSignal) }));

  expect(client.post).toHaveBeenNthCalledWith(2, '/applications/507f1f77bcf86cd799439012/resume-upload-initiation', {
    filename: 'candidate.pdf',
    content_type: 'application/pdf',
    size_bytes: 30,
    sha256: expect.stringMatching(/^[a-f0-9]{64}$/),
  }, expect.objectContaining({ headers: { 'X-Application-Upload-Secret': 'secret-upload-grant-123' } }));

  expect(client.put).toHaveBeenCalledWith(
    uploadTarget.upload_url,
    expect.anything(),
    expect.objectContaining({ baseURL: '', headers: uploadTarget.upload_headers }),
  );
  expect((client.put.mock.calls[0][1] as ArrayBuffer).byteLength).toBe(30);

  expect(client.post).toHaveBeenNthCalledWith(3, '/applications/507f1f77bcf86cd799439012/resume-upload-completion', {}, expect.objectContaining({
    headers: { 'X-Upload-Completion-Token': 'secret-completion-token-xyz' },
  }));

  expect(screen.getByText('Save this reference to check your application status later.')).toBeTruthy();
  const statusLink = within(screen.getByRole('main')).getByRole('link', { name: 'Check application status' });
  expect(statusLink.getAttribute('href')).toBe('/status');
  await user.click(statusLink);
  const referenceInput = await screen.findByLabelText('Application reference');
  expect((referenceInput as HTMLInputElement).value).toBe('507f1f77bcf86cd799439012');
  client.post.mockResolvedValueOnce({ status: 202 });
  await user.type(screen.getByLabelText('Email address'), 'candidate@example.test');
  await user.click(screen.getByRole('button', { name: 'Send code' }));
  expect(client.post).toHaveBeenNthCalledWith(4, '/candidate-access-requests', {
    application_id: '507f1f77bcf86cd799439012', email: 'candidate@example.test',
  }, expect.objectContaining({ signal: expect.any(AbortSignal) }));
  expect(await screen.findByLabelText('One-time code')).toBeTruthy();
  await user.click(within(screen.getByRole('main')).getByRole('link', { name: 'Back to all roles' }));
  await user.click(within(screen.getByRole('banner')).getByRole('link', { name: 'Check application status' }));
  expect((await screen.findByLabelText('Application reference') as HTMLInputElement).value).toBe('');
  expect(storage).not.toHaveBeenCalled();
});

it('retries only the resume upload without creating a duplicate application when upload or completion fails', async () => {
  client.post
    .mockResolvedValueOnce({ data: { application: { id: '507f1f77bcf86cd799439012', state: 'Applied' }, upload_secret: 'secret-upload-grant-123' } })
    .mockResolvedValueOnce({ data: uploadTarget })
    .mockRejectedValueOnce(httpError(503))
    .mockResolvedValueOnce({ data: { application_id: '507f1f77bcf86cd799439012', processing_status: 'processing' } });
  client.put.mockResolvedValueOnce({ status: 200 });

  const user = await openAndFillReview();
  await user.click(screen.getByRole('button', { name: 'Submit application' }));

  expect(await screen.findByText(/Your application was recorded, but the PDF upload did not complete/)).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Edit details' })).toBeTruthy();
  expect(screen.queryByText('507f1f77bcf86cd799439012')).toBeNull();

  await user.click(screen.getByRole('button', { name: 'Retry resume upload' }));
  expect(await screen.findByRole('heading', { name: 'Application received' })).toBeTruthy();

  const createCalls = client.post.mock.calls.filter(call => call[0] === '/applications');
  expect(createCalls).toHaveLength(1);
  expect(client.put).toHaveBeenCalledTimes(1);
});

it('re-initiates upload target on 401 completion expiry without creating a second application', async () => {
  client.post
    .mockResolvedValueOnce({ data: { application: { id: '507f1f77bcf86cd799439012', state: 'Applied' }, upload_secret: 'secret-upload-grant-123' } })
    .mockResolvedValueOnce({ data: uploadTarget })
    .mockRejectedValueOnce(httpError(401))
    .mockResolvedValueOnce({ data: { ...uploadTarget, completion_token: 'renewed-completion-token' } })
    .mockResolvedValueOnce({ data: { application_id: '507f1f77bcf86cd799439012', processing_status: 'pending' } });
  client.put.mockResolvedValue({ status: 200 });

  const user = await openAndFillReview();
  await user.click(screen.getByRole('button', { name: 'Submit application' }));
  await screen.findByRole('alert');

  await user.click(screen.getByRole('button', { name: 'Retry resume upload' }));
  expect(await screen.findByRole('heading', { name: 'Application received' })).toBeTruthy();
  expect(client.post.mock.calls.filter(call => call[0] === '/applications')).toHaveLength(1);
  expect(client.put).toHaveBeenCalledTimes(2);
});

it('rejects oversized PDFs and displays Turkish server validation errors', async () => {
  useLanguage.setState({ language: 'tr' });
  client.post.mockRejectedValueOnce(httpError(422));
  const user = userEvent.setup({ applyAccept: false });
  render(<MemoryRouter initialEntries={[`/jobs/${publishedJob.id}/apply`]}><App /></MemoryRouter>);

  const input = await screen.findByLabelText('PDF özgeçmiş seç');
  const oversized = new File([new Uint8Array(5_000_001)], 'oversized.pdf', { type: 'application/pdf' });
  await user.upload(input, oversized);
  expect(screen.getByText(/en fazla 5 MB boyutunda/)).toBeTruthy();

  await user.type(screen.getByLabelText('Ad soyad'), 'Sentetik Aday');
  await user.type(screen.getByLabelText('E-posta adresi'), 'aday@example.test');
  await user.upload(input, samplePdf());
  await user.click(screen.getByRole('button', { name: 'Başvuruyu gözden geçir' }));
  await user.click(screen.getByRole('button', { name: 'Başvuruyu gönder' }));

  expect(await screen.findByText(/Sunucu başvuru veya PDF bilgilerini reddetti/)).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Bilgileri düzenle' })).toBeTruthy();
});

it('aborts an in-flight application request when navigating back to the role', async () => {
  client.post.mockImplementation(() => new Promise(() => {}));
  const user = await openAndFillReview();
  await user.click(screen.getByRole('button', { name: 'Submit application' }));
  const signal = client.post.mock.calls[0][2].signal as AbortSignal;
  await user.click(screen.getByRole('link', { name: 'Back to role' }));
  expect(signal.aborted).toBe(true);
});

it('fetches a single published job via getJob and rejects non-published records', async () => {
  client.get.mockResolvedValueOnce({ data: publishedJob }).mockResolvedValueOnce({ data: { ...publishedJob, status: 'closed' } });
  const job = await getJob(publishedJob.id, new AbortController().signal);
  expect(job.title).toBe('Live Frontend Engineer');
  await expect(getJob(publishedJob.id, new AbortController().signal)).rejects.toThrow('Job not found');
});

it('allows replacing a PDF rejected with 422 while preserving the existing grant and fixed contact details (PR #63)', async () => {
  const rejectedPdf = new File(['not-really-a-pdf-payload'], 'corrupt.pdf', { type: 'application/pdf' });
  const replacementPdf = new File(['%PDF-1.4 valid replacement bytes'], 'replacement.pdf', { type: 'application/pdf' });

  client.post
    .mockResolvedValueOnce({ data: { application: { id: '507f1f77bcf86cd799439012', state: 'Applied' }, upload_secret: 'secret-upload-grant-123' } })
    .mockResolvedValueOnce({ data: uploadTarget })
    .mockRejectedValueOnce(httpError(422))
    .mockResolvedValueOnce({ data: { ...uploadTarget, object_key: 'resumes/507f1f77bcf86cd799439012/replacement.pdf', completion_token: 'replacement-completion-token' } })
    .mockResolvedValueOnce({ data: { application_id: '507f1f77bcf86cd799439012', processing_status: 'pending' } });
  client.put.mockResolvedValue({ status: 200 });

  const user = userEvent.setup();
  render(<MemoryRouter initialEntries={[`/jobs/${publishedJob.id}`]}><App /></MemoryRouter>);
  await user.click(await screen.findByRole('link', { name: 'Start application' }));
  await user.type(await screen.findByLabelText('Full name'), 'Synthetic Candidate');
  await user.type(screen.getByLabelText('Email address'), 'candidate@example.test');
  await user.type(screen.getByLabelText('Phone number (optional)'), '+905551112233');
  await user.upload(screen.getByLabelText('Choose a PDF resume'), rejectedPdf);
  await user.click(screen.getByRole('button', { name: 'Review application' }));
  await user.click(screen.getByRole('button', { name: 'Submit application' }));

  expect(await screen.findByText(/The server rejected the application or PDF details/)).toBeTruthy();

  await user.click(screen.getByRole('button', { name: 'Edit details' }));
  expect((screen.getByLabelText('Full name') as HTMLInputElement).disabled).toBe(true);
  expect((screen.getByLabelText('Email address') as HTMLInputElement).disabled).toBe(true);
  expect((screen.getByLabelText('Phone number (optional)') as HTMLInputElement).disabled).toBe(true);
  expect((screen.getByLabelText('Full name') as HTMLInputElement).value).toBe('Synthetic Candidate');

  await user.upload(screen.getByLabelText('Choose a PDF resume'), replacementPdf);
  await user.click(screen.getByRole('button', { name: 'Review application' }));
  await user.click(screen.getByRole('button', { name: 'Retry resume upload' }));

  expect(await screen.findByRole('heading', { name: 'Application received' })).toBeTruthy();
  expect(client.post.mock.calls.filter(call => call[0] === '/applications')).toHaveLength(1);
  expect(client.post.mock.calls.filter(call => call[0] === '/applications/507f1f77bcf86cd799439012/resume-upload-initiation')).toHaveLength(2);
  expect(client.put).toHaveBeenCalledTimes(2);
});

it('blocks PDF replacement while upload/completion is in flight and confirms the submitted bytes (PR #63 / #111)', async () => {
  const originalPdf = new File(['%PDF-1.4 original bytes'], 'original.pdf', { type: 'application/pdf' });
  const replacementPdf = new File(['%PDF-1.4 replacement bytes'], 'replacement.pdf', { type: 'application/pdf' });
  let resolvePut!: () => void;
  const deferredPut = new Promise<void>(resolve => { resolvePut = resolve; });

  client.post
    .mockResolvedValueOnce({ data: { application: { id: '507f1f77bcf86cd799439012', state: 'Applied' }, upload_secret: 'secret-upload-grant-123' } })
    .mockResolvedValueOnce({ data: uploadTarget })
    .mockResolvedValueOnce({ data: { application_id: '507f1f77bcf86cd799439012', processing_status: 'pending' } });
  client.put.mockImplementationOnce(() => deferredPut);

  const user = userEvent.setup();
  render(<MemoryRouter initialEntries={[`/jobs/${publishedJob.id}`]}><App /></MemoryRouter>);
  await user.click(await screen.findByRole('link', { name: 'Start application' }));
  await user.type(await screen.findByLabelText('Full name'), 'Synthetic Candidate');
  await user.type(screen.getByLabelText('Email address'), 'candidate@example.test');
  await user.upload(screen.getByLabelText('Choose a PDF resume'), originalPdf);
  await user.click(screen.getByRole('button', { name: 'Review application' }));
  await user.click(screen.getByRole('button', { name: 'Submit application' }));

  const picker = (await screen.findByLabelText('Choose a PDF resume')) as HTMLInputElement;
  expect(picker.disabled).toBe(true);

  await user.upload(picker, replacementPdf);
  fireEvent.change(picker, { target: { files: [replacementPdf] } });
  expect(screen.getByText('original.pdf')).toBeTruthy();
  expect(screen.queryByText('replacement.pdf')).toBeNull();

  resolvePut();
  expect(await screen.findByRole('heading', { name: 'Application received' })).toBeTruthy();
  expect(client.put).toHaveBeenCalledTimes(1);
  expect(new TextDecoder().decode(client.put.mock.calls[0][1])).toBe('%PDF-1.4 original bytes');
});
