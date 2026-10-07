import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Navigate, NavLink, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import { BriefcaseBusiness, ClipboardList, Users, LogOut } from 'lucide-react';
import { canViewRecruitment, login, startDemoSession, useAuth } from './auth';
import { useLanguage } from './i18n';
import { demoJobs, mockMode } from './jobs';
import { staffCopy } from './staff-copy';

export function StaffLogin() {
  const t = staffCopy[useLanguage(state => state.language)];
  const session = useAuth(state => state.session);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<'invalid' | 'denied' | 'unavailable' | null>(null);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim()) || password.length < 12 || password.length > 128) { setError('invalid'); return; }
    setBusy(true); setError(null);
    const controller = new AbortController(); request.current = controller;
    try { await login(email.trim(), password, controller.signal); }
    catch (err) {
      if (!controller.signal.aborted) setError(axios.isAxiosError(err) && [401, 403].includes(err.response?.status || 0) ? 'denied' : 'unavailable');
    } finally { if (!controller.signal.aborted) { setBusy(false); setPassword(''); } }
  }

  if (session && session.expiresAt > Date.now()) return <Navigate to="/staff" replace />;
  return <section className="login-card"><div className="login-icon"><BriefcaseBusiness size={28} /></div><h1>{t.title}</h1><p>{t.intro}</p>
    {mockMode ? <><p className="notice">{t.demo}</p><button className="primary-button" onClick={startDemoSession}>{t.enterDemo}</button><p className="muted">{t.liveUnavailable}</p></> : <form onSubmit={submit} noValidate>
      <div className="form-field"><label htmlFor="staff-email">{t.email}</label><input id="staff-email" type="email" autoComplete="username" maxLength={254} required value={email} onChange={event => setEmail(event.target.value)} disabled={busy} /></div>
      <div className="form-field"><label htmlFor="staff-password">{t.password}</label><input id="staff-password" type="password" autoComplete="current-password" minLength={12} maxLength={128} required value={password} onChange={event => setPassword(event.target.value)} disabled={busy} /></div>
      {error && <p role="alert" className="field-error">{t[error]}</p>}<button className="primary-button" type="submit" disabled={busy}>{busy ? t.signing : t.signin}</button>
    </form>}<p className="account-note">{t.account}</p>
  </section>;
}

export function StaffWorkspace() {
  const t = staffCopy[useLanguage(state => state.language)];
  const session = useAuth(state => state.session);
  const logout = useAuth(state => state.logout);
  useEffect(() => {
    if (!session) return;
    const remaining = session.expiresAt - Date.now();
    if (remaining <= 0) { logout(); return; }
    const timer = setTimeout(logout, Math.min(remaining, 2147483647));
    return () => clearTimeout(timer);
  }, [session, logout]);
  if (!session || session.expiresAt <= Date.now() || (session.demo && !mockMode)) return <Navigate to="/staff/login" replace />;
  if (!canViewRecruitment(session.user)) return <div className="state"><h1>{t.forbidden}</h1><button onClick={logout}>{t.logout}</button></div>;
  return <div className="workspace">
    <aside className="staff-sidebar"><p className="eyebrow">HireTrack</p><h2>{t.panel}</h2><nav aria-label={t.panel}><NavLink end to="/staff"><ClipboardList size={18}/>{t.overview}</NavLink><NavLink to="/staff/jobs"><BriefcaseBusiness size={18}/>{t.jobs}</NavLink><NavLink to="/staff/applications"><Users size={18}/>{t.applications}</NavLink></nav><div className="staff-user"><p>{session.user.display_name || session.user.email}</p><button className="secondary-button" onClick={logout}><LogOut size={15}/>{t.logout}</button></div></aside>
    <section className="staff-content">{session.demo ? <><p className="notice">{t.synthetic}</p><Routes><Route index element={<RecruitmentOverview/>}/><Route path="applications" element={<ApplicationsTable/>}/><Route path="jobs" element={<StaffJobs/>}/><Route path="*" element={<Navigate to="/staff" replace/>}/></Routes></> : <><h1>{t.panel}</h1><p className="notice">{t.pending}</p></>}<p className="advisory-note">{t.advisory}</p></section>
  </div>;
}

type Stage = 'Applied' | 'Screened' | 'Technical Interview' | 'Offer' | 'Rejected';
const applications: { id: string; name: string; jobId: string; stage: Stage; received: string }[] = [
  { id: 'demo-app-1', name: 'Sample Candidate A', jobId: 'demo-frontend', stage: 'Applied', received: '2026-10-08' },
  { id: 'demo-app-2', name: 'Sample Candidate B', jobId: 'demo-backend', stage: 'Screened', received: '2026-10-07' },
  { id: 'demo-app-3', name: 'Sample Candidate C', jobId: 'demo-frontend', stage: 'Technical Interview', received: '2026-10-07' },
  { id: 'demo-app-4', name: 'Sample Candidate D', jobId: 'demo-qa', stage: 'Applied', received: '2026-10-06' },
];
function RecruitmentOverview() {
  const t = staffCopy[useLanguage(state => state.language)];
  const metrics = [{ label: t.open, count: demoJobs.length }, { label: t.total, count: applications.length }, { label: t.review, count: applications.filter(item => item.stage === 'Applied').length }, { label: t.interview, count: applications.filter(item => item.stage === 'Technical Interview').length }];
  return <><h1>{t.heading}</h1><p className="muted">{t.subtitle}</p><div className="metrics">{metrics.map(metric => <article key={metric.label}><p>{metric.label}</p><strong>{metric.count}</strong></article>)}</div><ApplicationsTable recent/></>;
}
function ApplicationsTable({ recent = false }: { recent?: boolean }) {
  const language = useLanguage(state => state.language);
  const t = staffCopy[language];
  const [jobId, setJobId] = useState('');
  const [stage, setStage] = useState('');
  const filtered = applications.filter(item => (!jobId || item.jobId === jobId) && (!stage || item.stage === stage));
  return <><h2>{recent ? t.recent : t.applications}</h2><div className="staff-filters"><label>{t.role}<select value={jobId} onChange={event => setJobId(event.target.value)}><option value="">{t.allRoles}</option>{demoJobs.map(job => <option key={job.id} value={job.id}>{job.title}</option>)}</select></label><label>{t.stage}<select value={stage} onChange={event => setStage(event.target.value)}><option value="">{t.allStages}</option>{Object.keys(t.states).map(value => <option key={value} value={value}>{t.states[value as Stage]}</option>)}</select></label></div>
    <div className="table-scroll"><table><caption className="sr-only">{t.applications}</caption><thead><tr><th scope="col">{t.candidate}</th><th scope="col">{t.role}</th><th scope="col">{t.stage}</th><th scope="col">{t.received}</th></tr></thead><tbody>{filtered.map(item => <tr key={item.id}><td>{item.name}</td><td>{demoJobs.find(job => job.id === item.jobId)?.title}</td><td><span className="stage-badge">{t.states[item.stage]}</span></td><td>{new Intl.DateTimeFormat(language, { dateStyle: 'medium', timeZone: 'UTC' }).format(new Date(`${item.received}T00:00:00Z`))}</td></tr>)}</tbody></table></div>{!filtered.length && <p role="status" className="state">{t.empty}</p>}
  </>;
}
function StaffJobs() {
  const t = staffCopy[useLanguage(state => state.language)];
  return <><h1>{t.jobs}</h1><p className="muted">{t.jobNote}</p><div className="jobs">{demoJobs.map(job => <article className="job" key={job.id}><div><span className="tag">{t.published}</span><h2>{job.title}</h2><p className="meta">{job.location}</p></div></article>)}</div></>;
}
