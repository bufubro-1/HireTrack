import axios from 'axios';
import { canViewRecruitment, useAuth } from './auth';

// Reused from Barkın's cached d238d28 client; W5 backend contract alignment.
const PROCESSING_STATUSES = ['pending', 'processing', 'completed', 'uncertain', 'failed'] as const;
const PIPELINE_STATES = ['Applied', 'Screened', 'Technical Interview', 'Offer', 'Rejected'] as const;
export type ProcessingStatus = (typeof PROCESSING_STATUSES)[number];
export type PipelineState = (typeof PIPELINE_STATES)[number];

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
  targetSha256?: string;
};
export type StaffApplication = {
  id: string;
  job_id: string;
  candidate: { full_name: string; email: string; phone?: string };
  state: PipelineState;
  created_at: string;
  updated_at: string;
  processing_status?: ProcessingStatus;
  processing_anomaly_code?: string;
};
export type CandidateProfile = {
  skills: string[];
  experience: { title: string; start_year: number; end_year?: number | null; skills_used: string[] }[];
  education: { degree_level: string; field_of_study?: string | null }[];
  total_experience_years: number;
};
export type CriterionResult = {
  criterion: string;
  type: 'required' | 'preferred';
  result: 'met' | 'partially_met' | 'not_met' | 'unknown';
  evidence_refs: string[];
};
export type StaffAssessment = {
  application_id: string;
  job_id: string;
  advisory_only: true;
  run_id: string;
  created_at: string;
  processing_status: ProcessingStatus;
  anomaly_code?: string;
  model_version?: string;
  prompt_version?: string;
  schema_version?: string;
  profile?: CandidateProfile;
  criteria?: CriterionResult[];
  qualification_gaps: string[];
  uncertainty: string;
  fit_rating?: number;
  rating_basis?: string;
};
export class ApplicationError extends Error {
  constructor(public kind: 'invalid' | 'missing' | 'uploadFailed' | 'uploadExpired' | 'uploadLimit' | 'unavailable') { super(kind); }
}
export class StaffApplicationError extends Error {
  constructor(public kind: 'denied' | 'missing' | 'unavailable') { super(kind); }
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
    if (!data?.application?.id || !data?.upload_secret || data.application.state !== 'Applied') throw new ApplicationError('unavailable');
    return { applicationId: data.application.id, state: data.application.state, uploadSecret: data.upload_secret };
  } catch (error) {
    if (signal.aborted || (error instanceof DOMException && error.name === 'AbortError')) throw new DOMException('Aborted', 'AbortError');
    if (error instanceof ApplicationError) throw error;
    const status = axios.isAxiosError(error) ? error.response?.status : undefined;
    throw new ApplicationError(status === 404 ? 'missing' : status === 422 ? 'invalid' : 'unavailable');
  }
}

export async function uploadAndCompleteResume(grant: ApplicationGrant, file: File, signal: AbortSignal): Promise<{ applicationId: string; processingStatus: ProcessingStatus }> {
  if (!isValidResumeFile(file)) throw new ApplicationError('invalid');
  try {
    const bytes = await readBytes(file);
    const digest = await crypto.subtle.digest('SHA-256', bytes);
    const sha256 = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
    if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
    if (grant.targetSha256 && grant.targetSha256 !== sha256) {
      grant.target = undefined; grant.uploaded = false;
    }
    if (!grant.target) {
      const { data } = await api.post<UploadTarget>(`/applications/${encodeURIComponent(grant.applicationId)}/resume-upload-initiation`, { filename: file.name, content_type: 'application/pdf', size_bytes: file.size, sha256 }, { signal, headers: { 'X-Application-Upload-Secret': grant.uploadSecret } })
        .catch(error => {
          const status = axios.isAxiosError(error) ? error.response?.status : undefined;
          if (status === 401) throw new ApplicationError('uploadExpired');
          if (status === 429) throw new ApplicationError('uploadLimit');
          throw error;
        });
      if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
      if (!data?.upload_url || !data?.completion_token || !data?.upload_headers) throw new ApplicationError('uploadFailed');
      grant.target = data;
      grant.targetSha256 = sha256;
    }
    const target = grant.target;
    if (!grant.uploaded) {
      try {
        await api.put(target.upload_url, bytes, { signal, baseURL: '', headers: { ...target.upload_headers } });
      } catch (error) {
        const putStatus = axios.isAxiosError(error) ? error.response?.status : undefined;
        if (putStatus === 403) {
          // A presigned PUT can expire before its completion credential.
          grant.target = undefined; grant.uploaded = false;
        }
        // A previous PUT may have succeeded while its response was lost.
        // Only backend byte/version verification can accept the existing object.
        if (putStatus !== 412) throw error;
      }
      if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
      grant.uploaded = true;
    }
    const { data } = await api.post<{ application_id: string; processing_status: ProcessingStatus }>(`/applications/${encodeURIComponent(grant.applicationId)}/resume-upload-completion`, {}, { signal, headers: { 'X-Upload-Completion-Token': target.completion_token } });
    if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
    return { applicationId: data.application_id, processingStatus: data.processing_status };
  } catch (error) {
    if (signal.aborted || (error instanceof DOMException && error.name === 'AbortError')) throw new DOMException('Aborted', 'AbortError');
    if (error instanceof ApplicationError) throw error;
    const status = axios.isAxiosError(error) ? error.response?.status : undefined;
    if (status === 401 || status === 422) { grant.target = undefined; grant.uploaded = false; }
    throw new ApplicationError(status === 422 ? 'invalid' : status === 404 ? 'missing' : 'uploadFailed');
  }
}

function activeRecruitmentSession() {
  const session = useAuth.getState().session;
  if (!session || session.demo || !session.token || session.expiresAt <= Date.now() || !canViewRecruitment(session.user)) {
    throw new StaffApplicationError('denied');
  }
  return session;
}

async function staffGet<T>(path: string, signal: AbortSignal, params?: Record<string, string | number>): Promise<T> {
  const session = activeRecruitmentSession();
  try {
    const response = await api.get<T>(path, {
      signal,
      headers: { Authorization: `Bearer ${session.token}` },
      ...(params ? { params } : {}),
    });
    if (signal.aborted || useAuth.getState().session !== session || session.expiresAt <= Date.now()) {
      throw new DOMException('Aborted', 'AbortError');
    }
    return response.data;
  } catch (error) {
    if (signal.aborted || useAuth.getState().session !== session || (error instanceof DOMException && error.name === 'AbortError')) {
      throw new DOMException('Aborted', 'AbortError');
    }
    if (error instanceof StaffApplicationError) throw error;
    const status = axios.isAxiosError(error) ? error.response?.status : undefined;
    if (status === 401) useAuth.getState().logout();
    throw new StaffApplicationError(status === 401 || status === 403 ? 'denied' : status === 404 ? 'missing' : 'unavailable');
  }
}

export type StaffApplicationFilters = {
  job_id?: string;
  state?: PipelineState;
};

function hasStaffApplicationDisplayFields(item: StaffApplication): boolean {
  return typeof item?.id === 'string'
    && typeof item.job_id === 'string'
    && typeof item.candidate?.full_name === 'string'
    && typeof item.candidate.email === 'string'
    && (item.candidate.phone === undefined || typeof item.candidate.phone === 'string')
    && PIPELINE_STATES.includes(item.state)
    && typeof item.created_at === 'string'
    && Number.isFinite(Date.parse(item.created_at))
    && (item.processing_status === undefined || PROCESSING_STATUSES.includes(item.processing_status))
    && (item.processing_anomaly_code === undefined || typeof item.processing_anomaly_code === 'string');
}

export async function getStaffApplicationPage(
  signal: AbortSignal,
  filters: StaffApplicationFilters = {},
  cursor: string | null = null,
): Promise<{ items: StaffApplication[]; nextCursor: string | null }> {
  const params = {
    ...(filters.job_id ? { job_id: filters.job_id } : {}),
    ...(filters.state ? { state: filters.state } : {}),
    ...(cursor === null ? {} : { cursor }),
  };
  const page = await staffGet<{ items: StaffApplication[]; next_cursor: unknown }>(
    '/applications',
    signal,
    Object.keys(params).length > 0 ? params : undefined,
  );
  if (!Array.isArray(page?.items) || !page.items.every(hasStaffApplicationDisplayFields)) {
    throw new StaffApplicationError('unavailable');
  }
  const nextCursor = page.next_cursor;
  if (nextCursor !== null && (typeof nextCursor !== 'string' || nextCursor.length === 0 || nextCursor.length > 24)) {
    throw new StaffApplicationError('unavailable');
  }
  return { items: page.items, nextCursor };
}

export async function getStaffApplication(id: string, signal: AbortSignal): Promise<StaffApplication> {
  const application = await staffGet<StaffApplication>(`/applications/${encodeURIComponent(id)}`, signal);
  if (!hasStaffApplicationDisplayFields(application)) throw new StaffApplicationError('unavailable');

  const matchesId = application.id === id
    || (/^[a-f0-9]{24}$/i.test(id) && application.id.toLowerCase() === id.toLowerCase());
  if (!matchesId) throw new StaffApplicationError('unavailable');
  return application;
}

function isTextList(value: unknown): boolean {
  return Array.isArray(value) && value.every(item => typeof item === 'string');
}

function hasCandidateProfileFields(profile: CandidateProfile): boolean {
  return !!profile
    && typeof profile.total_experience_years === 'number'
    && isTextList(profile.skills)
    && Array.isArray(profile.experience) && profile.experience.every(item =>
      typeof item?.title === 'string'
      && typeof item.start_year === 'number'
      && (item.end_year == null || typeof item.end_year === 'number')
      && isTextList(item.skills_used))
    && Array.isArray(profile.education) && profile.education.every(item =>
      typeof item?.degree_level === 'string'
      && (item.field_of_study == null || typeof item.field_of_study === 'string'));
}

function hasCriterionFields(criterion: CriterionResult): boolean {
  return typeof criterion?.criterion === 'string'
    && (criterion.type === 'required' || criterion.type === 'preferred')
    && ['met', 'partially_met', 'not_met', 'unknown'].includes(criterion.result)
    && isTextList(criterion.evidence_refs);
}

export async function getApplicationAssessment(id: string, signal: AbortSignal): Promise<StaffAssessment> {
  const assessment = await staffGet<StaffAssessment>(`/applications/${encodeURIComponent(id)}/assessment`, signal);
  if (!assessment || assessment.application_id !== id || assessment.advisory_only !== true
    || !PROCESSING_STATUSES.includes(assessment.processing_status)) {
    throw new StaffApplicationError('unavailable');
  }

  const { profile, criteria, qualification_gaps: gaps, uncertainty, fit_rating: fitRating } = assessment;
  const labels = [assessment.run_id, assessment.anomaly_code, assessment.model_version,
    assessment.prompt_version, assessment.schema_version, assessment.rating_basis, uncertainty];
  if (labels.some(value => value !== undefined && typeof value !== 'string')
    || (gaps !== undefined && !isTextList(gaps))
    || (profile !== undefined && !hasCandidateProfileFields(profile))
    || (criteria !== undefined && (!Array.isArray(criteria) || !criteria.every(hasCriterionFields)))
    || (fitRating !== undefined && (!Number.isFinite(fitRating) || fitRating < 0 || fitRating > 100))) {
    throw new StaffApplicationError('unavailable');
  }
  return { ...assessment, qualification_gaps: gaps ?? [], uncertainty: uncertainty ?? '' };
}
