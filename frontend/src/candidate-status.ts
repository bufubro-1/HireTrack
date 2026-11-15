import axios from 'axios';

// DEL-05 / #95 candidate own-status client. Codes and tokens exist only in
// the caller's memory: nothing here reads or writes browser storage, URLs or logs.
export type CandidatePipelineState = 'Applied' | 'Screened' | 'Technical Interview' | 'Offer' | 'Rejected';
export type CandidateView = {
  id: string;
  job_id: string;
  state: CandidatePipelineState;
  created_at: string;
  updated_at?: string;
};
export type CandidateSession = { token: string; expiresInSeconds: number };
export type CandidateStatusErrorKind = 'invalid' | 'denied' | 'missing' | 'unavailable';
export class CandidateStatusError extends Error {
  constructor(public kind: CandidateStatusErrorKind) { super(kind); }
}

const STATES: readonly string[] = ['Applied', 'Screened', 'Technical Interview', 'Offer', 'Rejected'];
const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1', timeout: 10000 });

function abortError() { return new DOMException('Aborted', 'AbortError'); }

function failure(error: unknown, signal: AbortSignal): never {
  if (signal.aborted || (error instanceof DOMException && error.name === 'AbortError')) throw abortError();
  if (error instanceof CandidateStatusError) throw error;
  const status = axios.isAxiosError(error) ? error.response?.status : undefined;
  throw new CandidateStatusError(status === 401 ? 'denied' : status === 404 ? 'missing' : status === 422 ? 'invalid' : 'unavailable');
}

// Every syntactically valid request receives the same empty 202. Do not parse
// the body or infer that the application matched or that an email was delivered.
export async function requestCandidateAccess(applicationId: string, email: string, signal: AbortSignal): Promise<void> {
  try {
    await api.post('/candidate-access-requests', { application_id: applicationId.trim(), email: email.trim() }, { signal });
    if (signal.aborted) throw abortError();
  } catch (error) {
    failure(error, signal);
  }
}

// A lost exchange response may leave the one-time code consumed. Callers must
// ask for a fresh code instead of assuming that a replay returns the same token.
export async function exchangeCandidateCode(applicationId: string, code: string, signal: AbortSignal): Promise<CandidateSession> {
  try {
    const { data } = await api.post<{ access_token?: string; token_type?: string; expires_in?: number }>(
      '/candidate-access-sessions',
      { application_id: applicationId.trim(), code: code.trim() },
      { signal },
    );
    if (signal.aborted) throw abortError();
    if (!data?.access_token || data.token_type !== 'bearer' || !Number.isInteger(data.expires_in) || (data.expires_in as number) < 1) {
      throw new CandidateStatusError('unavailable');
    }
    return { token: data.access_token, expiresInSeconds: data.expires_in as number };
  } catch (error) {
    failure(error, signal);
  }
}

export async function getCandidateView(applicationId: string, token: string, signal: AbortSignal): Promise<CandidateView> {
  try {
    const { data } = await api.get<CandidateView>(
      `/applications/${encodeURIComponent(applicationId.trim())}/candidate-view`,
      { signal, headers: { Authorization: `Bearer ${token}` } },
    );
    if (signal.aborted) throw abortError();
    if (!data?.id || !STATES.includes(data.state) || !data.created_at) throw new CandidateStatusError('unavailable');
    // Copy the explicit allowlist only; never retain unexpected fields.
    return { id: data.id, job_id: data.job_id, state: data.state, created_at: data.created_at, ...(data.updated_at ? { updated_at: data.updated_at } : {}) };
  } catch (error) {
    failure(error, signal);
  }
}
