import axios from 'axios';
import { create } from 'zustand';
import { mockMode, resetDemoJobs } from './jobs';

export type Role = 'recruiter' | 'hiring_manager' | 'interviewer' | 'administrator';
export type InternalUser = { id: string; email: string; display_name?: string; roles: Role[]; active: boolean };
type Session = { user: InternalUser; token: string | null; expiresAt: number; demo: boolean };
type SessionStatus = 'idle' | 'restoring' | 'restore-error' | 'complete' | 'signing-out' | 'signout-error';
type TokenResponse = { access_token: string; token_type: string; expires_in: number };
type SignOutMarker = '1' | 'blocked';
const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1';
const authApi = axios.create({ baseURL: apiBase, timeout: 10000 });
const restoreSupported = !mockMode && window.location.protocol === 'https:' && new URL(apiBase, window.location.href).origin === window.location.origin;
const pendingSignOutKey = 'hiretrack.staffSignoutPending';

function rememberPendingSignOut(marker: SignOutMarker | null) {
  try {
    if (marker) sessionStorage.setItem(pendingSignOutKey, marker);
    else sessionStorage.removeItem(pendingSignOutKey);
  } catch {
    // The server still revokes the session when browser storage is unavailable.
  }
}

function initialSessionStatus(): SessionStatus {
  if (!restoreSupported) return 'complete';
  try {
    const marker = sessionStorage.getItem(pendingSignOutKey);
    if (marker === 'blocked') return 'complete';
    if (marker === '1') return 'signout-error';
  } catch {
    // Browsers can deny tab storage access.
  }
  return 'idle';
}

export const useAuth = create<{ session: Session | null; status: SessionStatus; logout: () => void }>(set => ({
  session: null,
  status: initialSessionStatus(),
  logout: () => { resetDemoJobs(); set({ session: null, status: 'complete' }); },
}));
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

async function verifyStaffSession(data: TokenResponse, signal?: AbortSignal): Promise<Session | null> {
  if (!data.access_token || data.token_type !== 'bearer' || !Number.isFinite(data.expires_in) || data.expires_in <= 0) throw new Error('Invalid authentication response');
  const expiresAt = Date.now() + data.expires_in * 1000;
  const profile = await authApi.get<InternalUser>('/auth/me', { signal, headers: { Authorization: `Bearer ${data.access_token}` } });
  if (!isValidUserProfile(profile.data, expiresAt)) return null;
  return { user: profile.data, token: data.access_token, expiresAt, demo: false };
}

export async function login(email: string, password: string, signal: AbortSignal) {
  if (mockMode) throw new Error('Use the demo entry in preview mode');
  const { data, headers } = await authApi.post<TokenResponse>('/auth/login', { email, password }, { signal });
  const session = await verifyStaffSession(data, signal);
  if (!session) throw new Error('Invalid or inactive account');
  if (!signal.aborted) {
    // A bearer-only login may leave the previous restoration cookie in place.
    if (restoreSupported && headers?.['x-staff-session-restorable'] === 'true') rememberPendingSignOut(null);
    useAuth.setState({ session, status: 'complete' });
  }
}

export async function restoreStaffSession() {
  const { session, status } = useAuth.getState();
  if (session || (status !== 'idle' && status !== 'restore-error')) return;
  useAuth.setState({ status: 'restoring' });
  try {
    const { data } = await authApi.post<TokenResponse>('/auth/restore');
    const restored = await verifyStaffSession(data);
    if (useAuth.getState().status === 'restoring') useAuth.setState({ session: restored, status: 'complete' });
  } catch (error) {
    if (useAuth.getState().status !== 'restoring') return;
    const responseStatus = axios.isAxiosError(error) ? error.response?.status : undefined;
    useAuth.setState({ status: responseStatus === 401 || responseStatus === 403 ? 'complete' : 'restore-error' });
  }
}

export async function signOut() {
  if (!restoreSupported) {
    useAuth.getState().logout();
    return;
  }
  if (useAuth.getState().status === 'signing-out') return;
  rememberPendingSignOut('1');
  useAuth.setState({ session: null, status: 'signing-out' });
  try {
    await authApi.post('/auth/logout');
    if (useAuth.getState().status === 'signing-out') {
      rememberPendingSignOut(null);
      useAuth.getState().logout();
    }
  } catch (error) {
    if (useAuth.getState().status !== 'signing-out') return;
    if (axios.isAxiosError(error) && error.response?.status === 403) {
      // The browser can sign out locally while the server cookie may still be valid.
      rememberPendingSignOut('blocked');
      useAuth.getState().logout();
      return;
    }
    useAuth.setState({ status: 'signout-error' });
  }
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
