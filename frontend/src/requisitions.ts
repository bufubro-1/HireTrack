import axios from 'axios';
import { canViewRecruitment, useAuth } from './auth';
import type { Job } from './jobs';
import type { JobInput } from './JobManagement';

const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1', timeout: 10000 });
export class RequisitionError extends Error {
  constructor(public kind: 'denied' | 'invalid' | 'missing' | 'unavailable') { super(kind); }
}
function activeSession(method: 'get' | 'post') {
  const session = useAuth.getState().session;
  if (!session || session.demo || !session.token || session.expiresAt <= Date.now() || !session.user.active) throw new RequisitionError('denied');
  const allowed = method === 'get'
    ? canViewRecruitment(session.user)
    : session.user.roles.some(role => role === 'recruiter' || role === 'administrator');
  if (!allowed) throw new RequisitionError('denied');
  return session;
}
async function request<T>(method: 'get' | 'post', path: string, signal: AbortSignal, body?: JobInput, cursor?: string) {
  const session = activeSession(method);
  try {
    const config = { signal, headers: { Authorization: `Bearer ${session.token}` }, ...(cursor ? { params: { cursor } } : {}) };
    const response = method === 'get' ? await api.get<T>(path, config) : await api.post<T>(path, body || {}, config);
    if (signal.aborted || useAuth.getState().session !== session || session.expiresAt <= Date.now()) throw new DOMException('Aborted', 'AbortError');
    return response.data;
  } catch (error) {
    if (signal.aborted || useAuth.getState().session !== session) throw new DOMException('Aborted', 'AbortError');
    const status = axios.isAxiosError(error) ? error.response?.status : undefined;
    if (status === 401) useAuth.getState().logout();
    throw new RequisitionError(status === 401 || status === 403 ? 'denied' : status === 422 ? 'invalid' : status === 404 ? 'missing' : 'unavailable');
  }
}
export async function listRequisitions(signal: AbortSignal): Promise<Job[]> {
  const items: Job[] = []; const seen = new Set<string>(); let cursor: string | undefined;
  do {
    const page: { items: Job[]; next_cursor?: string | null } = await request('get', '/requisitions', signal, undefined, cursor);
    items.push(...page.items);
    cursor = page.next_cursor || undefined;
    if (cursor && seen.has(cursor)) throw new RequisitionError('unavailable');
    if (cursor) seen.add(cursor);
  } while (cursor);
  return items;
}
export const createRequisition = (input: JobInput, signal: AbortSignal) => request<Job>('post', '/requisitions', signal, input);
export const publishRequisition = (id: string, signal: AbortSignal) => request<Job>('post', `/requisitions/${encodeURIComponent(id)}/publish`, signal);
