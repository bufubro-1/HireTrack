import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, Navigate, NavLink, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import { BriefcaseBusiness, ClipboardList, Users, LogOut, Shield } from 'lucide-react';
import { isAdministrator, login, startDemoSession, staffHome, useAuth } from './auth';
import { useLanguage } from './i18n';
import { mockMode, useDemoJobs } from './jobs';
import { staffCopy } from './staff-copy';
import { JobEditor, JobManagement } from './JobManagement';
import { LiveRequisitions } from './LiveRequisitions';
import { LiveApplications, LiveCandidateDetail } from './LiveApplications';
import { LiveUsers } from './LiveUsers';
import { SessionGate } from './SessionGate';
import { CandidateDetail } from './CandidateDetail';
import { personaCopy } from './persona-copy';
import { demoApplications as applications, type Stage } from './demo-applications';
import { Button, DataTable, Notice, StatePanel, StatusBadge, TextField } from './components/ui';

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

  if (session && session.expiresAt > Date.now() && (!session.demo || mockMode)) return <Navigate to={staffHome(session.user)} replace />;
  return <section className="login-card"><div className="login-icon"><BriefcaseBusiness size={28} /></div><h1>{t.title}</h1><p>{t.intro}</p>
    {mockMode ? <><Notice>{t.demo}</Notice><div className="demo-personas"><Button onClick={() => startDemoSession()}>{t.enterDemo}</Button><Button secondary onClick={() => startDemoSession('interviewer')}>{personaCopy[useLanguage.getState().language].interviewerDemo}</Button></div><p className="muted">{t.liveUnavailable}</p></> : <form onSubmit={submit} noValidate>
      <TextField id="staff-email" label={t.email} type="email" autoComplete="username" maxLength={254} required value={email} onChange={event => setEmail(event.target.value)} disabled={busy}/>
      <TextField id="staff-password" label={t.password} type="password" autoComplete="current-password" minLength={12} maxLength={128} required value={password} onChange={event => setPassword(event.target.value)} disabled={busy}/>
      {error && <p role="alert" className="field-error">{t[error]}</p>}<Button type="submit" disabled={busy}>{busy ? t.signing : t.signin}</Button>
    </form>}<p className="account-note">{t.account}</p>
  </section>;
}

export function StaffWorkspace() {
  return <SessionGate persona="recruitment"><RecruitmentWorkspace/></SessionGate>;
}
function RecruitmentWorkspace() {
  const language = useLanguage(state => state.language);
  const t = staffCopy[language];
  const persona = personaCopy[language];
  const session = useAuth(state => state.session)!;
  const logout = useAuth(state => state.logout);
  return <div className="workspace">
    <aside className="staff-sidebar"><p className="eyebrow">HireTrack</p><h2>{t.panel}</h2><nav aria-label={t.panel}><NavLink end to="/staff"><ClipboardList size={18}/>{t.overview}</NavLink><NavLink to="/staff/jobs"><BriefcaseBusiness size={18}/>{t.jobs}</NavLink><NavLink to="/staff/applications"><Users size={18}/>{t.applications}</NavLink>{session.user.roles.includes('interviewer') && <NavLink to="/interviews"><ClipboardList size={18}/>{persona.interviews}</NavLink>}{!session.demo && isAdministrator(session.user) && <NavLink to="/staff/users"><Shield size={18}/>{t.users}</NavLink>}</nav><div className="staff-user"><p>{session.user.display_name || session.user.email}</p><Button secondary onClick={logout}><LogOut size={15}/>{t.logout}</Button></div></aside>
    <section className="staff-content">{session.demo ? <><Notice>{t.synthetic}</Notice><Routes><Route index element={<RecruitmentOverview/>}/><Route path="applications" element={<ApplicationsTable/>}/><Route path="applications/:id" element={<CandidateDetail/>}/><Route path="jobs" element={<JobManagement/>}/><Route path="jobs/new" element={<JobEditor/>}/><Route path="jobs/:id/edit" element={<JobEditor/>}/><Route path="users" element={<LiveUsers/>}/><Route path="*" element={<Navigate to="/staff" replace/>}/></Routes></> : <Routes><Route index element={<Navigate to="/staff/jobs" replace/>}/><Route path="applications" element={<LiveApplications/>}/><Route path="applications/:id" element={<LiveCandidateDetail/>}/><Route path="jobs" element={<LiveRequisitions/>}/><Route path="jobs/new" element={<LiveRequisitions/>}/><Route path="users" element={<LiveUsers/>}/><Route path="*" element={<><h1>{t.panel}</h1><Notice role="status">{t.pending}</Notice></>}/></Routes>}<p className="advisory-note">{t.advisory}</p></section>
  </div>;
}

function RecruitmentOverview() {
  const t = staffCopy[useLanguage(state => state.language)];
  const jobs = useDemoJobs(state => state.jobs);
  const metrics = [{ label: t.open, count: jobs.filter(job => job.status === 'published').length }, { label: t.total, count: applications.length }, { label: t.review, count: applications.filter(item => item.stage === 'Applied').length }, { label: t.interview, count: applications.filter(item => item.stage === 'Technical Interview').length }];
  return <><h1>{t.heading}</h1><p className="muted">{t.subtitle}</p><div className="metrics">{metrics.map(metric => <article key={metric.label}><p>{metric.label}</p><strong>{metric.count}</strong></article>)}</div><ApplicationsTable recent/></>;
}
function ApplicationsTable({ recent = false }: { recent?: boolean }) {
  const demoJobs = useDemoJobs(state => state.jobs);
  const language = useLanguage(state => state.language);
  const t = staffCopy[language];
  const persona = personaCopy[language];
  const [jobId, setJobId] = useState('');
  const [stage, setStage] = useState('');
  const filtered = applications.filter(item => (!jobId || item.jobId === jobId) && (!stage || item.stage === stage));
  return <><h2>{recent ? t.recent : t.applications}</h2><div className="staff-filters"><label>{t.role}<select value={jobId} onChange={event => setJobId(event.target.value)}><option value="">{t.allRoles}</option>{demoJobs.map(job => <option key={job.id} value={job.id}>{job.title}</option>)}</select></label><label>{t.stage}<select value={stage} onChange={event => setStage(event.target.value)}><option value="">{t.allStages}</option>{Object.keys(t.states).map(value => <option key={value} value={value}>{t.states[value as Stage]}</option>)}</select></label></div>
    <DataTable caption={t.applications}><thead><tr><th scope="col">{t.candidate}</th><th scope="col">{t.role}</th><th scope="col">{t.stage}</th><th scope="col">{t.received}</th><th scope="col">{persona.state}</th><th scope="col">{persona.reviewCandidate}</th></tr></thead><tbody>{filtered.map(item => <tr key={item.id}><td>{item.name}</td><td>{demoJobs.find(job => job.id === item.jobId)?.title}</td><td><StatusBadge>{t.states[item.stage]}</StatusBadge></td><td>{new Intl.DateTimeFormat(language, { dateStyle: 'medium', timeZone: 'UTC' }).format(new Date(`${item.received}T00:00:00Z`))}</td><td><StatusBadge tone={item.processing === 'failed' || item.processing === 'uncertain' ? 'warning' : 'neutral'}>{persona.processingStates[item.processing]}</StatusBadge></td><td><Link className="role-link" to={`/staff/applications/${item.id}`} aria-label={`${persona.reviewCandidate}: ${item.name}`}>{persona.reviewCandidate}</Link></td></tr>)}</tbody></DataTable>{!filtered.length && <StatePanel kind="empty" message={t.empty}><Button secondary onClick={()=>{setJobId('');setStage('');}}>{language === 'en' ? 'Clear filters' : 'Filtreleri temizle'}</Button></StatePanel>}
  </>;
}
