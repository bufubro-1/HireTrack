import axios from 'axios';
import { canViewRecruitment, useAuth } from './auth';

// Reused from Barkın's cached d238d28 client; W5 backend contract alignment.
const PROCESSING_STATUSES = ['pending', 'processing', 'completed', 'uncertain', 'failed'] as const;
const PIPELINE_STATES = ['Applied', 'Screened', 'Technical Interview', 'Offer', 'Rejected'] as const;
export type ProcessingStatus = (typeof PROCESSING_STATUSES)[number];
export type PipelineState = (typeof PIPELINE_STATES)[number];

export const ALLOWED_PIPELINE_TRANSITIONS: Record<PipelineState, PipelineState[]> = {
  Applied: ['Screened', 'Rejected'],
  Screened: ['Technical Interview', 'Rejected'],
  'Technical Interview': ['Offer', 'Rejected'],
  Offer: [],
  Rejected: [],
};

export function allowedTargetStates(state: PipelineState): PipelineState[] {
  return ALLOWED_PIPELINE_TRANSITIONS[state] || [];
}

export const SCORECARD_CRITERIA = [
  'technical_knowledge',
  'problem_solving',
  'solution_reasoning',
  'technical_communication',
] as const;

export type ScorecardCriterionKey = (typeof SCORECARD_CRITERIA)[number];

export type ScorecardCriterionDraft = {
  rating?: number | null;
  justification?: string | null;
};

export type ScorecardCriteriaMap = Partial<Record<ScorecardCriterionKey, ScorecardCriterionDraft>>;

export type VersionedScorecard = {
  id: string;
  application_id: string;
  interviewer_id: string;
  format: 'versioned';
  read_only: boolean;
  superseded?: boolean;
  can_reopen?: boolean;
  version: number;
  status: 'draft' | 'submitted';
  previous_version_id: string | null;
  criteria: ScorecardCriteriaMap;
  created_at: string;
  updated_at: string;
  submitted_at?: string;
};

export type LegacyScorecard = {
  id: string;
  application_id: string;
  interviewer_id: string;
  format: 'legacy';
  read_only: true;
  superseded?: boolean;
  can_reopen?: boolean;
  technical_score: number;
  communication_score: number;
  feedback: string;
  created_at: string;
};

export type ScorecardRecord = VersionedScorecard | LegacyScorecard;

export type ScorecardListResponse = {
  items: ScorecardRecord[];
  workflow_revision: number;
};

export type ScorecardMutationReceipt = {
  id: string;
  application_id: string;
  interviewer_id: string;
  version: number;
  status: 'draft' | 'submitted';
  previous_version_id: string | null;
  workflow_revision: number;
};

export type InterviewerAssignment = {
  application_id: string;
  interviewer_ids: string[];
  workflow_revision: number;
};

export type ManagerAssignment = {
  job_id: string;
  manager_ids: string[];
  workflow_revision: number;
};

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
  workflow_revision?: number;
  can_transition?: boolean;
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
  experience: { title: string; start_year?: number | null; end_year?: number | null; skills_used: string[] }[];
  education: { degree_level: string; field_of_study?: string | null }[];
  total_experience_years: number;
};
export type CriterionResult = {
  criterion: string;
  type: 'required' | 'preferred';
  result: 'met' | 'partially_met' | 'not_met' | 'unknown';
  evidence_refs: string[];
};
export type AssessmentBody = {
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
export type AssessmentRun = {
  run_id: string;
  run_kind: 'initial' | 'reanalysis';
  processing_status: ProcessingStatus;
  anomaly_code: string | null;
  requested_at: string;
  finished_at: string | null;
};
export type PublishedAssessment = {
  state: 'available';
  unavailable_reason: null;
  run_id: string;
  result_date: string;
  processing_status: 'completed' | 'uncertain';
  is_latest: boolean;
  provenance: {
    resume_version_is_current: boolean | null;
    job_criteria_is_current: boolean | null;
    model_version?: string;
    prompt_version?: string;
    schema_version?: string;
  };
  assessment: AssessmentBody;
};
export type AssessmentHistory = PublishedAssessment
  | { state: 'none'; unavailable_reason: null }
  | { state: 'unavailable'; unavailable_reason: 'reference_missing' | 'reference_mismatch' | 'schema_mismatch' };
export type StaffAssessment = AssessmentBody & {
  latest_run?: AssessmentRun | null;
  last_successful?: AssessmentHistory;
};
export class ApplicationError extends Error {
  constructor(public kind: 'invalid' | 'missing' | 'uploadFailed' | 'uploadExpired' | 'uploadLimit' | 'unavailable') { super(kind); }
}
export class StaffApplicationError extends Error {
  constructor(public kind: 'denied' | 'missing' | 'conflict' | 'invalid' | 'unavailable') { super(kind); }
}

const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1', timeout: 10000 });
const HostUint8Array = new TextEncoder().encode('').constructor as Uint8ArrayConstructor;

export function isValidResumeFile(file: File | null): file is File {
  return !!file && /^.+\.pdf$/i.test(file.name) && file.name.length >= 5 && file.name.length <= 255 && file.size > 0 && file.size <= MAX_RESUME_BYTES && (!file.type || file.type === 'application/pdf');
}

export function parseMemberIds(raw: string): string[] | null {
  const tokens = raw.split(/[\s,]+/).map(item => item.trim()).filter(Boolean);
  if (tokens.length > 100) return null;
  const seen = new Set<string>();
  for (const token of tokens) {
    if (!/^[a-fA-F0-9]{24}$/.test(token)) return null;
    const lower = token.toLowerCase();
    if (seen.has(lower)) return null;
    seen.add(lower);
  }
  return tokens;
}

export function newOperationId(): string {
  return crypto.randomUUID();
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

function activeStaffSession(allowInterviewer = false) {
  const session = useAuth.getState().session;
  const permitted = session && (canViewRecruitment(session.user) || (allowInterviewer && session.user.active && session.user.roles.includes('interviewer')));
  if (!session || session.demo || !session.token || session.expiresAt <= Date.now() || !permitted) {
    throw new StaffApplicationError('denied');
  }
  return session;
}

function mapStaffError(error: unknown, session: ReturnType<typeof activeStaffSession>, signal: AbortSignal): never {
  if (signal.aborted || useAuth.getState().session !== session || (error instanceof DOMException && error.name === 'AbortError')) {
    throw new DOMException('Aborted', 'AbortError');
  }
  if (error instanceof StaffApplicationError) throw error;
  const status = axios.isAxiosError(error) ? error.response?.status : undefined;
  if (status === 401) useAuth.getState().logout();
  throw new StaffApplicationError(
    status === 401 || status === 403
      ? 'denied'
      : status === 404
        ? 'missing'
        : status === 409
          ? 'conflict'
          : status === 422
            ? 'invalid'
            : 'unavailable',
  );
}

async function staffGet<T>(path: string, signal: AbortSignal, allowInterviewer = false, params?: Record<string, string | number>): Promise<T> {
  const session = activeStaffSession(allowInterviewer);
  try {
    const response = await api.get<T>(path, { signal, headers: { Authorization: `Bearer ${session.token}` }, ...(params ? { params } : {}) });
    if (signal.aborted || useAuth.getState().session !== session || session.expiresAt <= Date.now()) {
      throw new DOMException('Aborted', 'AbortError');
    }
    return response.data;
  } catch (error) {
    mapStaffError(error, session, signal);
  }
}

async function staffWrite<T>(
  method: 'post' | 'put' | 'patch',
  path: string,
  body: unknown,
  signal: AbortSignal,
  allowInterviewer = false,
): Promise<T> {
  const session = activeStaffSession(allowInterviewer);
  try {
    const response = await api[method]<T>(path, body, { signal, headers: { Authorization: `Bearer ${session.token}` } });
    if (signal.aborted || useAuth.getState().session !== session || session.expiresAt <= Date.now()) {
      throw new DOMException('Aborted', 'AbortError');
    }
    return response.data;
  } catch (error) {
    mapStaffError(error, session, signal);
  }
}

export type StaffApplicationFilters = {
  job_id?: string;
  state?: PipelineState;
  scope?: 'assigned';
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
    && (item.can_transition === undefined || typeof item.can_transition === 'boolean')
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
    ...(filters.scope ? { scope: filters.scope } : {}),
    ...(cursor === null ? {} : { cursor }),
  };
  const page = await staffGet<{ items: StaffApplication[]; next_cursor: unknown }>(
    '/applications',
    signal,
    true,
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

export async function listAssignedInterviews(signal: AbortSignal): Promise<StaffApplication[]> {
  const items: StaffApplication[] = [];
  const seenCursors = new Set<string>();
  let cursor: string | null = null;
  do {
    const page = await getStaffApplicationPage(signal, { scope: 'assigned', state: 'Technical Interview' }, cursor);
    items.push(...page.items);
    cursor = page.nextCursor;
    if (cursor !== null) {
      if (seenCursors.has(cursor)) throw new StaffApplicationError('unavailable');
      seenCursors.add(cursor);
    }
  } while (cursor !== null);
  return items;
}

export async function getStaffApplication(id: string, signal: AbortSignal, scope?: 'assigned'): Promise<StaffApplication> {
  const application = await staffGet<StaffApplication>(`/applications/${encodeURIComponent(id)}`, signal, true, scope ? { scope } : undefined);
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
      && (item.start_year == null || typeof item.start_year === 'number')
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

function readAssessmentBody(assessment: AssessmentBody, id: string): AssessmentBody {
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

function isUtcDate(value: unknown): value is string {
  return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$/.test(value)
    && Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0, 19) === value.slice(0, 19);
}

export async function getApplicationAssessment(id: string, signal: AbortSignal): Promise<StaffAssessment> {
  const raw = await staffGet<StaffAssessment>(`/applications/${encodeURIComponent(id)}/assessment`, signal);
  const body = readAssessmentBody(raw, id);
  // Existing API responses have neither extension. Never fall back on malformed history.
  if (!('latest_run' in raw) && !('last_successful' in raw)) return body;
  const run = raw.latest_run;
  const last = raw.last_successful;
  const invalid = (): never => { throw new StaffApplicationError('unavailable'); };
  if (run === null) {
    if (body.run_id !== 'not-started' || body.processing_status !== 'pending') invalid();
  } else if (!run || typeof run !== 'object' || typeof run.run_id !== 'string' || !run.run_id.length
    || run.run_id !== body.run_id
    || !['initial', 'reanalysis'].includes(run.run_kind)
    || run.processing_status !== body.processing_status || !isUtcDate(run.requested_at)
    || !(run.finished_at === null || isUtcDate(run.finished_at))
    || !(run.anomaly_code === null || typeof run.anomaly_code === 'string')) invalid();
  if (!last || typeof last !== 'object') return invalid();
  if (last.state === 'none') {
    if (last.unavailable_reason !== null) invalid();
  } else if (last.state === 'unavailable') {
    if (!['reference_missing', 'reference_mismatch', 'schema_mismatch'].includes(last.unavailable_reason)) invalid();
  } else if (last.state === 'available') {
    const published = readAssessmentBody(last.assessment, id);
    const provenance = last.provenance;
    if (!run || last.unavailable_reason !== null || !isUtcDate(last.result_date)
      || !['completed', 'uncertain'].includes(last.processing_status)
      || last.processing_status !== published.processing_status || last.run_id !== published.run_id
      || published.job_id !== body.job_id || typeof last.is_latest !== 'boolean'
      || last.is_latest !== (last.run_id === run.run_id)
      || (last.is_latest && last.processing_status !== run.processing_status)
      || !provenance || typeof provenance !== 'object'
      || ![provenance.resume_version_is_current, provenance.job_criteria_is_current]
        .every(value => value === null || typeof value === 'boolean')
      || ![provenance.model_version, provenance.prompt_version, provenance.schema_version]
        .every(value => value === undefined || typeof value === 'string')) invalid();
    return { ...body, latest_run: run, last_successful: { ...last, assessment: published } };
  } else return invalid();
  return { ...body, latest_run: run, last_successful: last };
}

export async function transitionApplication(
  id: string,
  input: {
    operation_id: string;
    expected_revision: number;
    expected_state: PipelineState;
    target_state: PipelineState;
    reason?: string;
  },
  signal: AbortSignal,
): Promise<StaffApplication> {
  const session = activeStaffSession(false);
  if (!session.user.roles.some(role => role === 'recruiter' || role === 'hiring_manager')) {
    throw new StaffApplicationError('denied');
  }
  const trimmedReason = input.reason?.trim();
  const payload = {
    operation_id: input.operation_id,
    expected_revision: input.expected_revision,
    expected_state: input.expected_state,
    target_state: input.target_state,
    ...(trimmedReason ? { reason: trimmedReason } : {}),
  };
  return staffWrite<StaffApplication>('post', `/applications/${encodeURIComponent(id)}/transitions`, payload, signal, false);
}

export async function getResponsibleManagers(requisitionId: string, signal: AbortSignal): Promise<ManagerAssignment> {
  const session = activeStaffSession(false);
  if (!session.user.roles.includes('recruiter')) throw new StaffApplicationError('denied');
  return staffGet<ManagerAssignment>(`/requisitions/${encodeURIComponent(requisitionId)}/responsible-managers`, signal, false);
}

export async function assignResponsibleManagers(
  requisitionId: string,
  input: { operation_id: string; expected_revision: number; manager_ids: string[] },
  signal: AbortSignal,
): Promise<ManagerAssignment> {
  const session = activeStaffSession(false);
  if (!session.user.roles.includes('recruiter')) throw new StaffApplicationError('denied');
  return staffWrite<ManagerAssignment>('put', `/requisitions/${encodeURIComponent(requisitionId)}/responsible-managers`, input, signal, false);
}

export async function getApplicationInterviewers(applicationId: string, signal: AbortSignal): Promise<InterviewerAssignment> {
  const session = activeStaffSession(false);
  if (!session.user.roles.includes('recruiter')) throw new StaffApplicationError('denied');
  return staffGet<InterviewerAssignment>(`/applications/${encodeURIComponent(applicationId)}/interviewers`, signal, false);
}

export async function assignApplicationInterviewers(
  applicationId: string,
  input: { operation_id: string; expected_revision: number; interviewer_ids: string[] },
  signal: AbortSignal,
): Promise<InterviewerAssignment> {
  const session = activeStaffSession(false);
  if (!session.user.roles.includes('recruiter')) throw new StaffApplicationError('denied');
  return staffWrite<InterviewerAssignment>('put', `/applications/${encodeURIComponent(applicationId)}/interviewers`, input, signal, false);
}

export async function listApplicationScorecards(applicationId: string, signal: AbortSignal, scope?: 'assigned'): Promise<ScorecardListResponse> {
  const data = await staffGet<ScorecardListResponse>(`/applications/${encodeURIComponent(applicationId)}/scorecards`, signal, true, scope ? { scope } : undefined);
  if (!Array.isArray(data?.items) || typeof data.workflow_revision !== 'number') {
    throw new StaffApplicationError('unavailable');
  }
  return data;
}

export async function createScorecardDraft(
  applicationId: string,
  input: { operation_id: string; expected_revision: number; criteria?: ScorecardCriteriaMap },
  signal: AbortSignal,
): Promise<ScorecardMutationReceipt> {
  const session = activeStaffSession(true);
  if (!session.user.roles.includes('interviewer')) throw new StaffApplicationError('denied');
  return staffWrite<ScorecardMutationReceipt>('post', `/applications/${encodeURIComponent(applicationId)}/scorecards`, input, signal, true);
}

export async function updateScorecardDraft(
  applicationId: string,
  cardId: string,
  input: { operation_id: string; expected_revision: number; criteria: ScorecardCriteriaMap },
  signal: AbortSignal,
): Promise<ScorecardMutationReceipt> {
  const session = activeStaffSession(true);
  if (!session.user.roles.includes('interviewer')) throw new StaffApplicationError('denied');
  return staffWrite<ScorecardMutationReceipt>(
    'patch',
    `/applications/${encodeURIComponent(applicationId)}/scorecards/${encodeURIComponent(cardId)}`,
    input,
    signal,
    true,
  );
}

export async function submitScorecardDraft(
  applicationId: string,
  cardId: string,
  input: { operation_id: string; expected_revision: number },
  signal: AbortSignal,
): Promise<ScorecardMutationReceipt> {
  const session = activeStaffSession(true);
  if (!session.user.roles.includes('interviewer')) throw new StaffApplicationError('denied');
  return staffWrite<ScorecardMutationReceipt>(
    'post',
    `/applications/${encodeURIComponent(applicationId)}/scorecards/${encodeURIComponent(cardId)}/submit`,
    input,
    signal,
    true,
  );
}

export async function reopenScorecard(
  applicationId: string,
  cardId: string,
  input: { operation_id: string; expected_revision: number },
  signal: AbortSignal,
): Promise<ScorecardMutationReceipt> {
  const session = activeStaffSession(false);
  if (!session.user.roles.includes('recruiter')) throw new StaffApplicationError('denied');
  return staffWrite<ScorecardMutationReceipt>(
    'post',
    `/applications/${encodeURIComponent(applicationId)}/scorecards/${encodeURIComponent(cardId)}/reopen`,
    input,
    signal,
    false,
  );
}
