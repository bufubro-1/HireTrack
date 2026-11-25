import axios from 'axios';
import { useAuth, type InternalUser, type Role } from './auth';

const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1', timeout: 10000 });

export const ALL_ROLES: Role[] = ['recruiter', 'hiring_manager', 'interviewer', 'administrator'];
export type CreateUserInput = { email: string; display_name: string; password: string; roles: Role[] };
export type UserErrorKind = 'denied' | 'invalid' | 'conflict' | 'missing' | 'unavailable';

export class UserManagementError extends Error {
  constructor(public kind: UserErrorKind) { super(kind); }
}

export function validatePasswordBytes(password: string): boolean {
  return password.length >= 12 && password.length <= 128 && new TextEncoder().encode(password).length <= 72;
}

export function normalizeRoles(roles: Role[]): Role[] {
  return ALL_ROLES.filter(role => roles.includes(role));
}

function sanitizeUser(raw: InternalUser): InternalUser {
  if (!raw || typeof raw.id !== 'string' || typeof raw.email !== 'string' || typeof raw.active !== 'boolean' || !Array.isArray(raw.roles)) {
    throw new UserManagementError('unavailable');
  }
  const roles = normalizeRoles(raw.roles);
  if (!roles.length || roles.length !== raw.roles.length) throw new UserManagementError('unavailable');
  return {
    id: raw.id,
    email: raw.email,
    ...(typeof raw.display_name === 'string' && raw.display_name ? { display_name: raw.display_name } : {}),
    roles,
    active: raw.active,
  };
}

function activeSession() {
  const session = useAuth.getState().session;
  if (!session || session.demo || !session.token || session.expiresAt <= Date.now() || !session.user.active) {
    if (session && !session.demo && session.expiresAt <= Date.now()) useAuth.getState().logout();
    throw new UserManagementError('denied');
  }
  return session;
}

async function request<T>(method: 'get' | 'post' | 'put', path: string, signal: AbortSignal, body?: unknown): Promise<T> {
  const session = activeSession();
  try {
    const config = { signal, headers: { Authorization: `Bearer ${session.token}` } };
    const response = method === 'get' ? await api.get<T>(path, config) : method === 'post' ? await api.post<T>(path, body, config) : await api.put<T>(path, body, config);
    if (signal.aborted || useAuth.getState().session !== session || session.expiresAt <= Date.now()) throw new DOMException('Aborted', 'AbortError');
    return response.data;
  } catch (error) {
    if (error instanceof UserManagementError) throw error;
    if (signal.aborted || useAuth.getState().session !== session) throw new DOMException('Aborted', 'AbortError');
    const status = axios.isAxiosError(error) ? error.response?.status : undefined;
    if (status === 401) useAuth.getState().logout();
    throw new UserManagementError(
      status === 401 || status === 403 ? 'denied'
        : status === 404 ? 'missing'
        : status === 409 ? 'conflict'
        : status === 422 ? 'invalid'
        : 'unavailable',
    );
  }
}

export async function listUsers(signal: AbortSignal): Promise<InternalUser[]> {
  const data = await request<{ items: InternalUser[] }>('get', '/users', signal);
  if (!data || !Array.isArray(data.items)) throw new UserManagementError('unavailable');
  return data.items.map(sanitizeUser);
}

export async function listRoles(signal: AbortSignal): Promise<Role[]> {
  const data = await request<Array<{ name: Role; description?: string }>>('get', '/roles', signal);
  if (!Array.isArray(data)) throw new UserManagementError('unavailable');
  const valid = data.map(item => item.name).filter((name): name is Role => ALL_ROLES.includes(name));
  return valid.length ? normalizeRoles(valid) : ALL_ROLES;
}

export async function createUser(input: CreateUserInput, signal: AbortSignal): Promise<InternalUser> {
  const data = await request<InternalUser>('post', '/users', signal, {
    email: input.email.trim(),
    display_name: input.display_name.trim(),
    password: input.password,
    roles: normalizeRoles(input.roles),
  });
  return sanitizeUser(data);
}

export async function replaceUserRoles(userId: string, roles: Role[], signal: AbortSignal): Promise<InternalUser> {
  const data = await request<InternalUser>('put', `/users/${encodeURIComponent(userId)}/roles`, signal, {
    roles: normalizeRoles(roles),
  });
  return sanitizeUser(data);
}

export async function deactivateUser(userId: string, signal: AbortSignal): Promise<InternalUser> {
  const data = await request<InternalUser>('post', `/users/${encodeURIComponent(userId)}/deactivate`, signal);
  const user = sanitizeUser(data);
  if (user.id !== userId || user.active) throw new UserManagementError('unavailable');
  return user;
}
