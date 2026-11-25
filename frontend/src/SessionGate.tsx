import { useEffect, type ReactNode } from 'react';
import { Navigate } from 'react-router-dom';
import { canViewRecruitment, restoreStaffSession, signOut, useAuth } from './auth';
import { mockMode } from './jobs';
import { staffCopy } from './staff-copy';
import { personaCopy } from './persona-copy';
import { useLanguage } from './i18n';
import { Button, StatePanel } from './components/ui';

export function SessionGate({ persona, children }: { persona: 'recruitment' | 'interviewer'; children: ReactNode }) {
  const session = useAuth(state => state.session);
  const status = useAuth(state => state.status);
  const logout = useAuth(state => state.logout);
  const language = useLanguage(state => state.language);
  const t = staffCopy[language];
  useEffect(() => {
    if (status === 'idle' && !session) void restoreStaffSession();
  }, [session, status]);
  useEffect(() => {
    if (!session) return;
    const remaining = session.expiresAt - Date.now();
    if (remaining <= 0) { logout(); return; }
    const timer = setTimeout(logout, Math.min(remaining, 2147483647));
    return () => clearTimeout(timer);
  }, [session, logout]);
  if (!session && (status === 'idle' || status === 'restoring' || status === 'signing-out')) {
    return <StatePanel kind="loading" message={status === 'signing-out' ? t.signingOut : t.restoring} />;
  }
  if (status === 'restore-error' || status === 'signout-error') {
    const failedLogout = status === 'signout-error';
    return <StatePanel kind="error" message={failedLogout ? t.signoutFailed : t.restoreFailed}>
      <Button onClick={failedLogout ? signOut : restoreStaffSession}>{t.retry}</Button>
    </StatePanel>;
  }
  if (!session || session.expiresAt <= Date.now() || (session.demo && !mockMode)) return <Navigate to="/staff/login" replace />;
  const allowed = persona === 'recruitment' ? canViewRecruitment(session.user) : session.user.active && session.user.roles.includes('interviewer');
  if (!allowed) return <StatePanel kind="denied" message={<h1>{persona === 'recruitment' ? t.forbidden : personaCopy[language].noPermission}</h1>}><Button onClick={signOut}>{t.logout}</Button></StatePanel>;
  return children;
}
