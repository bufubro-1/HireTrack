import axios from 'axios';

export const MAX_RESUME_BYTES = 5_000_000;
export type CandidateInput = { name: string; email: string; phone: string };
export type UploadTarget = {
  object_key: string;
  upload_url: string;
  upload_headers: Record<string, string>;
  expires_at: string;
  completion_token: string;
  completion_expires_at: string;
};
export type ApplicationGrant = {
  applicationId: string;
  state: 'Applied';
  uploadSecret: string;
  target?: UploadTarget;
  uploaded?: boolean;
};
export class ApplicationError extends Error {
  constructor(public kind: 'invalid' | 'missing' | 'uploadFailed' | 'unavailable') { super(kind); }
}

const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1', timeout: 10000 });
const HostUint8Array = new TextEncoder().encode('').constructor as Uint8ArrayConstructor;

export function isValidResumeFile(file: File | null): file is File {
  return !!file && /^.+\.pdf$/i.test(file.name) && file.name.length >= 5 && file.name.length <= 255 && file.size > 0 && file.size <= MAX_RESUME_BYTES && (!file.type || file.type === 'application/pdf');
}

async function readBytes(file: File): Promise<ArrayBuffer> {
  const raw = typeof file.arrayBuffer === 'function'
    ? await file.arrayBuffer()
    : await new Promise<ArrayBuffer>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result as ArrayBuffer);
      reader.onerror = () => reject(reader.error || new Error('File read failed'));
      reader.readAsArrayBuffer(file);
    });
  return new HostUint8Array(new Uint8Array(raw)).buffer;
}

export async function computeResumeSha256(file: File): Promise<string> {
  const bytes = await readBytes(file);
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
}

export async function createCandidateApplication(jobId: string, contact: CandidateInput, signal: AbortSignal): Promise<ApplicationGrant> {
  try {
    const candidate = { full_name: contact.name.trim(), email: contact.email.trim(), ...(contact.phone.trim() ? { phone: contact.phone.trim() } : {}) };
    const { data } = await api.post<{ application: { id: string; state: 'Applied' }; upload_secret: string }>('/applications', { job_id: jobId, candidate }, { signal });
    if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
    if (!data?.application?.id || !data?.upload_secret) throw new ApplicationError('unavailable');
    return { applicationId: data.application.id, state: data.application.state || 'Applied', uploadSecret: data.upload_secret };
  } catch (error) {
    if (signal.aborted || (error instanceof DOMException && error.name === 'AbortError')) throw new DOMException('Aborted', 'AbortError');
    if (error instanceof ApplicationError) throw error;
    const status = axios.isAxiosError(error) ? error.response?.status : undefined;
    throw new ApplicationError(status === 404 ? 'missing' : status === 422 ? 'invalid' : 'unavailable');
  }
}

export async function uploadAndCompleteResume(grant: ApplicationGrant, file: File, signal: AbortSignal): Promise<{ applicationId: string; processingStatus: 'pending' | 'processing' }> {
  if (!isValidResumeFile(file)) throw new ApplicationError('invalid');
  try {
    const bytes = await readBytes(file);
    const digest = await crypto.subtle.digest('SHA-256', bytes);
    const sha256 = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
    if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
    if (!grant.target) {
      const { data } = await api.post<UploadTarget>(`/applications/${encodeURIComponent(grant.applicationId)}/resume-upload-initiation`, { filename: file.name, content_type: 'application/pdf', size_bytes: file.size, sha256 }, { signal, headers: { 'X-Application-Upload-Secret': grant.uploadSecret } });
      if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
      if (!data?.upload_url || !data?.completion_token || !data?.upload_headers) throw new ApplicationError('uploadFailed');
      grant.target = data;
    }
    if (!grant.uploaded) {
      await api.put(grant.target.upload_url, bytes, { signal, baseURL: '', headers: { ...grant.target.upload_headers } });
      if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
      grant.uploaded = true;
    }
    const { data } = await api.post<{ application_id: string; processing_status: 'pending' | 'processing' }>(`/applications/${encodeURIComponent(grant.applicationId)}/resume-upload-completion`, {}, { signal, headers: { 'X-Upload-Completion-Token': grant.target.completion_token } });
    if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
    return { applicationId: data.application_id, processingStatus: data.processing_status };
  } catch (error) {
    if (signal.aborted || (error instanceof DOMException && error.name === 'AbortError')) throw new DOMException('Aborted', 'AbortError');
    if (error instanceof ApplicationError) throw error;
    const status = axios.isAxiosError(error) ? error.response?.status : undefined;
    if (status === 401) { grant.target = undefined; grant.uploaded = false; }
    throw new ApplicationError(status === 422 ? 'invalid' : status === 404 ? 'missing' : 'uploadFailed');
  }
}
