import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, Navigate, NavLink, Route, Routes } from 'react-router-dom';
import axios from 'axios';
import { BriefcaseBusiness, ClipboardList, Users, LogOut } from 'lucide-react';
import { login, startDemoSession, staffHome, useAuth } from './auth';
import { useLanguage } from './i18n';
import { mockMode, useDemoJobs } from './jobs';
import { staffCopy } from './staff-copy';
import { JobEditor, JobManagement } from './JobManagement';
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
  const t = staffCopy[useLanguage(state => state.language)];
  const session = useAuth(state => state.session)!;
  const logout = useAuth(state => state.logout);
  return <div className="workspace">
    <aside className="staff-sidebar"><p className="eyebrow">HireTrack</p><h2>{t.panel}</h2><nav aria-label={t.panel}><NavLink end to="/staff"><ClipboardList size={18}/>{t.overview}</NavLink><NavLink to="/staff/jobs"><BriefcaseBusiness size={18}/>{t.jobs}</NavLink><NavLink to="/staff/applications"><Users size={18}/>{t.applications}</NavLink></nav><div className="staff-user"><p>{session.user.display_name || session.user.email}</p><Button secondary onClick={logout}><LogOut size={15}/>{t.logout}</Button></div></aside>
    <section className="staff-content">{session.demo ? <><Notice>{t.synthetic}</Notice><Routes><Route index element={<RecruitmentOverview/>}/><Route path="applications" element={<ApplicationsTable/>}/><Route path="applications/:id" element={<CandidateDetail/>}/><Route path="jobs" element={<JobManagement/>}/><Route path="jobs/new" element={<JobEditor/>}/><Route path="jobs/:id/edit" element={<JobEditor/>}/><Route path="*" element={<Navigate to="/staff" replace/>}/></Routes></> : <Routes><Route path="jobs" element={<LiveRequisitions/>}/><Route path="*" element={<><h1>{t.panel}</h1><Notice role="status">{t.pending}</Notice></>}/></Routes>}<p className="advisory-note">{t.advisory}</p></section>
  </div>;
}

function LiveRequisitions() {
  const language = useLanguage(state => state.language);
  const token = useAuth(state => state.session?.token);
  const [jobs, setJobs] = useState<{id: string; title: string; status: string}[]>([]);
  const [state, setState] = useState<'loading' | 'ready' | 'forbidden' | 'error'>('loading');
  const [revision, setRevision] = useState(0);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    setState('loading');
    async function load() {
      const items: {id: string; title: string; status: string}[] = [];
      const seen = new Set<string>();
      let cursor: string | null | undefined;
      do {
        const response = await axios.get<{items: {id: string; title: string; status: string}[]; next_cursor?: string | null}>(`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1'}/requisitions`, {signal: controller.signal, headers: {Authorization: `Bearer ${token}`}, params: cursor ? {cursor} : undefined});
        items.push(...response.data.items);
        cursor = response.data.next_cursor;
        if (cursor && seen.has(cursor)) throw new Error('Repeated pagination cursor');
        if (cursor) seen.add(cursor);
      } while (cursor);
      return items;
    }
    load()
      .then(items => { if (!controller.signal.aborted) { setJobs(items); setState('ready'); } })
      .catch(error => { if (!controller.signal.aborted) setState(axios.isAxiosError(error) && error.response?.status === 403 ? 'forbidden' : 'error'); });
    return () => controller.abort();
  }, [token, revision]);
  async function createDraft(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    const value = (key: string) => String(data.get(key) || '').trim();
    const qualifications = (key: string) => value(key).split(/\r?\n/).map(item => item.trim()).filter(Boolean);
    setSaving(true); setSaveError(false);
    try {
      await axios.post(`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1'}/requisitions`, {title: value('title'), description: value('description'), location: value('location'), employment_type: value('employment_type'), qualifications: {required: qualifications('required'), preferred: qualifications('preferred')}}, {headers: {Authorization: `Bearer ${token}`}});
      form.reset(); setRevision(current => current + 1);
    } catch { setSaveError(true); } finally { setSaving(false); }
  }
  async function publishDraft(id: string) {
    if (saving) return;
    setSaving(true); setSaveError(false);
    try {
      await axios.post(`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1'}/requisitions/${encodeURIComponent(id)}/publish`, {}, {headers: {Authorization: `Bearer ${token}`}});
      setRevision(current => current + 1);
    } catch { setSaveError(true); } finally { setSaving(false); }
  }
  const tr = language === 'tr';
  return <><h1>{staffCopy[language].jobs}</h1>{state === 'loading' && <StatePanel kind="loading" message={tr ? 'İlanlar yükleniyor…' : 'Loading jobs…'}/>} {state === 'forbidden' && <StatePanel kind="error" message={staffCopy[language].forbidden}/>} {state === 'error' && <StatePanel kind="error" message={staffCopy[language].unavailable}/>} {state === 'ready' && <>{jobs.length ? <ul>{jobs.map(job => <li key={job.id}>{job.title} — {job.status} {job.status === 'draft' && <Button secondary disabled={saving} onClick={() => publishDraft(job.id)}>{tr ? `${job.title} yayınla` : `Publish ${job.title}`}</Button>}</li>)}</ul> : <StatePanel kind="empty" message={tr ? 'Henüz ilan yok.' : 'No job openings yet.'}/>}<h2>{tr ? 'Taslak ilan oluştur' : 'Create draft job'}</h2><form className="application-form" onSubmit={createDraft}>
    <label>{tr ? 'İlan başlığı' : 'Job title'}<input name="title" required minLength={3} maxLength={160}/></label>
    <label>{tr ? 'İlan açıklaması' : 'Job description'}<textarea name="description" required minLength={20} maxLength={20000}/></label>
    <label>{tr ? 'Konum' : 'Location'}<input name="location" required minLength={2} maxLength={160}/></label>
    <label>{tr ? 'İstihdam türü' : 'Employment type'}<input name="employment_type" required minLength={2} maxLength={80}/></label>
    <label>{tr ? 'Gerekli nitelikler (satır başına bir)' : 'Required qualifications (one per line)'}<textarea name="required"/></label>
    <label>{tr ? 'Tercih edilen nitelikler (satır başına bir)' : 'Preferred qualifications (one per line)'}<textarea name="preferred"/></label>
    {saveError && <p role="alert">{tr ? 'İşlem tamamlanamadı; alanları ve erişimini kontrol et.' : 'Could not complete the action; check the fields and your access.'}</p>}<Button type="submit" disabled={saving}>{tr ? 'Taslağı kaydet' : 'Save draft'}</Button>
  </form></>}</>;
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
