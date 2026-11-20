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

it.each([[401, 'uploadExpired'], [429, 'uploadLimit']] as const)(
  'classifies initiation %s as %s without another application or storage write', async (status, kind) => {
    const current = grant();
    client.post.mockRejectedValueOnce({ isAxiosError: true, response: { status } });
    await expect(uploadAndCompleteResume(current, pdf(), signal())).rejects.toMatchObject({ kind });
    expect(current.applicationId).toBe('synthetic-application');
    expect(client.post).toHaveBeenCalledTimes(1);
    expect(client.put).not.toHaveBeenCalled();
  },
);

it('does not treat completion 429 as an initiation limit', async () => {
  client.post.mockResolvedValueOnce({ data: target })
    .mockRejectedValueOnce({ isAxiosError: true, response: { status: 429 } });
  await expect(uploadAndCompleteResume(grant(), pdf(), signal())).rejects.toMatchObject({ kind: 'uploadFailed' });
});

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

it.each(['put', 'completion'] as const)(
  'replaces a same-name, same-size PDF after a failed %s without creating another application',
  async failureStage => {
    const current = grant();
    const requestSignal = signal();
    const originalFile = new File(['%PDF-A'], 'resume.PDF', { type: 'application/pdf' });
    const replacementFile = new File(['%PDF-B'], 'resume.PDF', { type: 'application/pdf' });
    // Independently precomputed digests for these fixed synthetic byte strings.
    const originalDigest = '48f6ee2d23f683b66cbd5718c08846ab88f9842135497e4afbf549dd4febea6a';
    const replacementDigest = '585ed6ba40a56b2b0cbb19115c181fb48a38047ab2d219c137739ada4009275e';
    const originalTarget = {
      ...target,
      upload_headers: { ...target.upload_headers, 'x-amz-checksum-sha256': 'SPbuLSP2g7ZsvVcYwIhGq4j5hCE1SX5K+/VJ3U/r6mo=' },
    };
    const replacementTarget = {
      ...target,
      object_key: 'synthetic-replacement.pdf',
      upload_url: 'https://synthetic-upload.example.test/replacement',
      completion_token: 'synthetic-replacement-completion',
      upload_headers: { ...target.upload_headers, 'x-amz-checksum-sha256': 'WF7WukClaysMuxkRXBgftIo4BHqy0hnBN3Oa2kAJJ14=' },
    };
    const initiationPath = '/applications/synthetic-application/resume-upload-initiation';
    const completionPath = '/applications/synthetic-application/resume-upload-completion';

    client.post.mockResolvedValueOnce({ data: originalTarget });
    if (failureStage === 'put') {
      client.put.mockRejectedValueOnce(new Error('synthetic lost PUT response'));
    } else {
      client.post.mockRejectedValueOnce({ isAxiosError: true, response: { status: 503 } });
    }
    await expect(uploadAndCompleteResume(current, originalFile, requestSignal))
      .rejects.toMatchObject({ kind: 'uploadFailed' });
    expect(client.post.mock.calls[0][1].sha256).toBe(originalDigest);
    const firstAttemptPostCount = client.post.mock.calls.length;

    client.post.mockResolvedValueOnce({ data: replacementTarget })
      .mockResolvedValueOnce({ data: { application_id: 'synthetic-application', processing_status: 'pending' } });
    await expect(uploadAndCompleteResume(current, replacementFile, requestSignal))
      .resolves.toEqual({ applicationId: 'synthetic-application', processingStatus: 'pending' });

    expect(client.post.mock.calls.slice(firstAttemptPostCount)).toEqual([
      [initiationPath, {
        filename: 'resume.PDF', content_type: 'application/pdf', size_bytes: 6, sha256: replacementDigest,
      }, { signal: requestSignal, headers: { 'X-Application-Upload-Secret': 'synthetic-upload-secret' } }],
      [completionPath, {}, {
        signal: requestSignal, headers: { 'X-Upload-Completion-Token': 'synthetic-replacement-completion' },
      }],
    ]);
    expect(client.put).toHaveBeenCalledTimes(2);
    const [url, bytes, options] = client.put.mock.calls[1];
    expect(url).toBe('https://synthetic-upload.example.test/replacement');
    expect(new TextDecoder().decode(bytes)).toBe('%PDF-B');
    expect(options.headers).toEqual(replacementTarget.upload_headers);
    expect(client.post.mock.calls.map(([path]) => path)).toEqual([
      initiationPath, ...(failureStage === 'completion' ? [completionPath] : []),
      initiationPath, completionPath,
    ]);
    expect(current.applicationId).toBe('synthetic-application');
    expect(current.uploadSecret).toBe('synthetic-upload-secret');
  },
);
