import { useEffect, type ReactNode } from 'react';
import { Navigate } from 'react-router-dom';
import { canViewRecruitment, useAuth } from './auth';
import { mockMode } from './jobs';
import { staffCopy } from './staff-copy';
import { personaCopy } from './persona-copy';
import { useLanguage } from './i18n';
import { Button, StatePanel } from './components/ui';

export function SessionGate({ persona, children }: { persona: 'recruitment' | 'interviewer'; children: ReactNode }) {
  const session = useAuth(state => state.session);
  const logout = useAuth(state => state.logout);
  const language = useLanguage(state => state.language);
  useEffect(() => {
    if (!session) return;
    const remaining = session.expiresAt - Date.now();
    if (remaining <= 0) { logout(); return; }
    const timer = setTimeout(logout, Math.min(remaining, 2147483647));
    return () => clearTimeout(timer);
  }, [session, logout]);
  if (!session || session.expiresAt <= Date.now() || (session.demo && !mockMode)) return <Navigate to="/staff/login" replace />;
  const allowed = persona === 'recruitment' ? canViewRecruitment(session.user) : session.user.active && session.user.roles.includes('interviewer');
  if (!allowed) return <StatePanel kind="denied" message={<h1>{persona === 'recruitment' ? staffCopy[language].forbidden : personaCopy[language].noPermission}</h1>}><Button onClick={logout}>{staffCopy[language].logout}</Button></StatePanel>;
  return children;
}
