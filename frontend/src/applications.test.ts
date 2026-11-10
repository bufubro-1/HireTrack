import { afterEach, beforeEach, expect, it, vi } from 'vitest';
const { webcrypto } = await vi.importActual<{ webcrypto: Crypto }>('node:crypto');

const client = vi.hoisted(() => ({ post: vi.fn(), put: vi.fn() }));
vi.mock('axios', async importOriginal => {
  const actual = await importOriginal<typeof import('axios')>();
  return { default: { ...actual.default, create: () => client } };
});
import { createCandidateApplication, uploadAndCompleteResume, type ApplicationGrant, type ProcessingStatus } from './applications';

const target = {
  object_key: 'synthetic.pdf', upload_url: 'https://synthetic-upload.example.test/signed',
  upload_headers: { 'Content-Type': 'application/pdf', 'If-None-Match': '*', 'x-amz-checksum-sha256': 'synthetic-checksum' },
  expires_at: '2026-11-08T12:00:00Z', completion_token: 'synthetic-completion',
  completion_expires_at: '2026-11-08T12:01:00Z',
};
const pdf = () => new File(['%PDF-synthetic'], 'resume.PDF', { type: 'application/pdf' });
const grant = (): ApplicationGrant => ({ applicationId: 'synthetic-application', state: 'Applied', uploadSecret: 'synthetic-upload-secret' });
const signal = () => new AbortController().signal;

beforeEach(() => {
  vi.stubGlobal('crypto', webcrypto);
  client.post.mockReset(); client.put.mockReset();
  client.put.mockResolvedValue({});
});
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

it.each<ProcessingStatus>(['pending', 'processing', 'completed', 'uncertain', 'failed'])(
  'accepts the existing run status %s and forwards all signed S3 headers', async status => {
    client.post.mockResolvedValueOnce({ data: target }).mockResolvedValueOnce({
      data: { application_id: 'synthetic-application', processing_status: status },
    });
    const storage = vi.spyOn(Storage.prototype, 'setItem');
    const result = await uploadAndCompleteResume(grant(), pdf(), signal());
    expect(result.processingStatus).toBe(status);
    expect(client.put).toHaveBeenCalledWith(target.upload_url, expect.anything(), expect.objectContaining({ headers: target.upload_headers }));
    expect(new TextDecoder().decode(client.put.mock.calls[0][1])).toBe('%PDF-synthetic');
    expect(client.post.mock.calls[0][1].sha256).toMatch(/^[a-f0-9]{64}$/);
    expect(client.post.mock.calls[0][2].headers).toEqual({ 'X-Application-Upload-Secret': 'synthetic-upload-secret' });
    expect(client.post.mock.calls[1][2].headers).toEqual({ 'X-Upload-Completion-Token': 'synthetic-completion' });
    expect(storage).not.toHaveBeenCalled();
  },
);

it('retries completion after a storage failure without another application or PUT', async () => {
  const current = grant();
  client.post.mockResolvedValueOnce({ data: target }).mockRejectedValueOnce({ isAxiosError: true, response: { status: 503 } });
  await expect(uploadAndCompleteResume(current, pdf(), signal())).rejects.toMatchObject({ kind: 'uploadFailed' });
  client.post.mockResolvedValueOnce({ data: { application_id: current.applicationId, processing_status: 'pending' } });
  await uploadAndCompleteResume(current, pdf(), signal());
  expect(client.put).toHaveBeenCalledTimes(1);
  expect(client.post.mock.calls.every(([path]) => path !== '/applications')).toBe(true);
});

it('reissues the upload intent after a checksum rejection, retaining the application', async () => {
  const current = grant();
  client.post.mockResolvedValueOnce({ data: target }).mockRejectedValueOnce({ isAxiosError: true, response: { status: 422 } });
  await expect(uploadAndCompleteResume(current, pdf(), signal())).rejects.toMatchObject({ kind: 'invalid' });
  expect(current.target).toBeUndefined();
  expect(current.uploaded).toBe(false);
  expect(current.applicationId).toBe('synthetic-application');
});

it('rejects a submission response without the required Applied state', async () => {
  client.post.mockResolvedValueOnce({ data: { application: { id: 'synthetic-application' }, upload_secret: 'synthetic-secret' } });
  await expect(createCandidateApplication('synthetic-job', { name: 'Synthetic', email: 'synthetic@example.com', phone: '' }, signal()))
    .rejects.toMatchObject({ kind: 'unavailable' });
});

it('recovers a lost PUT acknowledgement by verifying the existing object after 412', async () => {
  const current = grant();
  client.post.mockResolvedValueOnce({ data: target });
  client.put.mockRejectedValueOnce(new Error('synthetic network interruption'));
  await expect(uploadAndCompleteResume(current, pdf(), signal())).rejects.toMatchObject({ kind: 'uploadFailed' });
  client.put.mockRejectedValueOnce({ isAxiosError: true, response: { status: 412 } });
  client.post.mockResolvedValueOnce({ data: { application_id: current.applicationId, processing_status: 'pending' } });
  expect((await uploadAndCompleteResume(current, pdf(), signal())).processingStatus).toBe('pending');
  expect(client.post.mock.calls.map(([path]) => path)).toEqual([
    '/applications/synthetic-application/resume-upload-initiation',
    '/applications/synthetic-application/resume-upload-completion',
  ]);
  expect(client.put).toHaveBeenCalledTimes(2);
});

it('does not accept a pre-existing object when backend verification rejects it', async () => {
  const current = grant();
  client.post.mockResolvedValueOnce({ data: target }).mockRejectedValueOnce({ isAxiosError: true, response: { status: 422 } });
  client.put.mockRejectedValueOnce({ isAxiosError: true, response: { status: 412 } });
  await expect(uploadAndCompleteResume(current, pdf(), signal())).rejects.toMatchObject({ kind: 'invalid' });
  expect(current.target).toBeUndefined();
  expect(current.uploaded).toBe(false);
});

it('renews an expired PUT target after 403 while keeping the application', async () => {
  const current = grant();
  client.post.mockResolvedValueOnce({ data: target });
  client.put.mockRejectedValueOnce({ isAxiosError: true, response: { status: 403 } });
  await expect(uploadAndCompleteResume(current, pdf(), signal())).rejects.toMatchObject({ kind: 'uploadFailed' });
  expect(current.target).toBeUndefined();
  client.post.mockResolvedValueOnce({ data: { ...target, completion_token: 'synthetic-renewed' } })
    .mockResolvedValueOnce({ data: { application_id: current.applicationId, processing_status: 'pending' } });
  await uploadAndCompleteResume(current, pdf(), signal());
  expect(client.post.mock.calls.every(([path]) => path !== '/applications')).toBe(true);
  expect(current.applicationId).toBe('synthetic-application');
});
