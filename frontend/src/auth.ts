import axios from 'axios';
import { create } from 'zustand';
import { mockMode, resetDemoJobs } from './jobs';

export type Role = 'recruiter' | 'hiring_manager' | 'interviewer' | 'administrator';
export type InternalUser = { id: string; email: string; display_name?: string; roles: Role[]; active: boolean };
type Session = { user: InternalUser; token: string | null; expiresAt: number; demo: boolean };
export const useAuth = create<{ session: Session | null; logout: () => void }>(set => ({
  session: null,
  logout: () => { resetDemoJobs(); set({ session: null }); },
}));
const authApi = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1', timeout: 10000 });
const allowedRoles: Role[] = ['recruiter', 'hiring_manager', 'interviewer', 'administrator'];

function isValidUserProfile(user: InternalUser | null | undefined, expiresAt: number): user is InternalUser {
  return !!user && user.active && !!user.id && Array.isArray(user.roles) && user.roles.length > 0 && !user.roles.some(role => !allowedRoles.includes(role)) && Date.now() < expiresAt;
}

export function startDemoSession(persona: 'recruiter' | 'interviewer' = 'recruiter') {
  if (!mockMode) throw new Error('Demo sessions are disabled in live mode');
  resetDemoJobs();
  useAuth.setState({ session: {
    user: { id: `demo-${persona}`, email: `${persona}@example.com`, display_name: persona === 'interviewer' ? 'Demo Interviewer' : 'Demo Recruiter', roles: [persona], active: true },
    token: null, expiresAt: Date.now() + 60 * 60 * 1000, demo: true,
  } });
}

export async function login(email: string, password: string, signal: AbortSignal) {
  if (mockMode) throw new Error('Use the demo entry in preview mode');
  const { data } = await authApi.post<{ access_token: string; token_type: string; expires_in: number }>('/auth/login', { email, password }, { signal });
  if (!data.access_token || data.token_type !== 'bearer' || !Number.isFinite(data.expires_in) || data.expires_in <= 0) throw new Error('Invalid authentication response');
  const expiresAt = Date.now() + data.expires_in * 1000;
  const profile = await authApi.get<InternalUser>('/auth/me', { signal, headers: { Authorization: `Bearer ${data.access_token}` } });
  const user = profile.data;
  if (!isValidUserProfile(user, expiresAt)) throw new Error('Invalid or inactive account');
  if (!signal.aborted) useAuth.setState({ session: { user, token: data.access_token, expiresAt, demo: false } });
}

export function isAdministrator(user: InternalUser) {
  return user.active && user.roles.includes('administrator');
}

export async function refreshSessionUser(signal?: AbortSignal): Promise<InternalUser> {
  const session = useAuth.getState().session;
  if (!session || session.demo || !session.token || session.expiresAt <= Date.now() || !session.user.active) {
    if (session && !session.demo) useAuth.getState().logout();
    throw new Error('Invalid or inactive account');
  }
  let profileData: InternalUser;
  try {
    const profile = await authApi.get<InternalUser>('/auth/me', { signal, headers: { Authorization: `Bearer ${session.token}` } });
    profileData = profile.data;
  } catch (error) {
    if (signal?.aborted || useAuth.getState().session !== session) throw new DOMException('Aborted', 'AbortError');
    if (axios.isAxiosError(error) && error.response?.status === 401) useAuth.getState().logout();
    throw error;
  }
  if (signal?.aborted || useAuth.getState().session !== session) throw new DOMException('Aborted', 'AbortError');
  if (!isValidUserProfile(profileData, session.expiresAt)) {
    useAuth.getState().logout();
    throw new Error('Invalid or inactive account');
  }
  useAuth.setState({ session: { ...session, user: profileData } });
  return profileData;
}

export function canViewRecruitment(user: InternalUser) {
  return user.active && user.roles.some(role => ['recruiter', 'hiring_manager', 'administrator'].includes(role));
}

export function staffHome(user: InternalUser) {
  return canViewRecruitment(user) ? '/staff' : user.roles.includes('interviewer') ? '/interviews' : '/staff';
}
