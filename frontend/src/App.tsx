import { useEffect, useState } from 'react';
import { Link, Route, Routes, useLocation, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowUpRight, BriefcaseBusiness, MapPin, Search } from 'lucide-react';
import { listJobs, mockMode, useDemoJobs, type Job } from './jobs';
import { messages, useLanguage } from './i18n';
import Application from './Application';
import { applicationCopy } from './application-copy';
import { StaffLogin, StaffWorkspace } from './Staff';
import { staffCopy } from './staff-copy';
import { staffHome, useAuth } from './auth';
import { InterviewWorkspace } from './Interviews';
import CandidateStatus from './CandidateStatus';
import { candidateStatusCopy } from './candidate-status-copy';
import { Button, Notice, StatePanel } from './components/ui';

export default function App() {
  const { language, setLanguage } = useLanguage();
  const t = messages[language];
  const session = useAuth(state => state.session);
  const { key: routeKey } = useLocation();
  const [statusReference, setStatusReference] = useState('');
  useEffect(() => { setStatusReference(''); }, [routeKey]);
  const [loadedJobs, setJobs] = useState<Job[]>([]);
  const demoRequisitions = useDemoJobs(state => state.jobs);
  const jobs = mockMode ? demoRequisitions.filter(job => job.status === 'published') : loadedJobs;
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');
  const [attempt, setAttempt] = useState(0);
  const [search, setSearch] = useState('');
  const [location, setLocation] = useState('');
  useEffect(() => { document.documentElement.lang = language; }, [language]);
  useEffect(() => {
    const controller = new AbortController();
    setStatus('loading');
    listJobs(controller.signal).then(items => { if (!controller.signal.aborted) { setJobs(items); setStatus('ready'); } }).catch(() => { if (!controller.signal.aborted) setStatus('error'); });
    return () => controller.abort();
  }, [attempt]);
  const visible = jobs.filter(job => (!location || job.location === location) && [job.title, ...(job.qualifications.required || []), ...(job.qualifications.preferred || [])].join(' ').toLocaleLowerCase(language).includes(search.trim().toLocaleLowerCase(language)));
  return <>
    <a className="skip" href="#content">{t.skip}</a>
    <header><Link className="brand" to="/"><BriefcaseBusiness size={24} />HireTrack<span>{t.careers}</span></Link><div className="header-actions">{!mockMode && <Link className="staff-entry" to="/status">{candidateStatusCopy[language].entry}</Link>}<Link className="staff-entry" to={session && session.expiresAt > Date.now() ? staffHome(session.user) : '/staff/login'}>{session && session.expiresAt > Date.now() ? staffCopy[language].panel : staffCopy[language].entry}</Link><label className="language">{t.language}<select value={language} onChange={event => setLanguage(event.target.value as 'en' | 'tr')}><option value="en">English</option><option value="tr">Türkçe</option></select></label></div></header>
    <main id="content">
      {mockMode && <Notice>{t.demo}</Notice>}
      <Routes>
        <Route path="/staff/login" element={<StaffLogin/>}/>
        <Route path="/status" element={<CandidateStatus initialReference={statusReference}/>}/>
        <Route path="/staff/*" element={<StaffWorkspace/>}/>
        <Route path="/interviews/*" element={<InterviewWorkspace/>}/>
        <Route path="/*" element={status === 'loading' ? <StatePanel kind="loading" message={t.loading}/> : status === 'error' ? <StatePanel kind="error" message={t.error}><Button onClick={() => setAttempt(value => value + 1)}>{t.retry}</Button></StatePanel> : <Routes>
        <Route path="/" element={<><section className="hero"><p className="eyebrow">{t.eyebrow}</p><h1>{t.heading}</h1><p>{t.intro}</p></section><section aria-label={t.careers}><div className="filters"><label className="search"><Search size={19}/><span className="sr-only">{t.search}</span><input placeholder={t.search} value={search} onChange={event => setSearch(event.target.value)}/></label><label>{t.location}<select value={location} onChange={event => setLocation(event.target.value)}><option value="">{t.all}</option>{[...new Set(jobs.map(job => job.location))].map(value => <option key={value}>{value}</option>)}</select></label></div><p className="count" role="status">{visible.length} {t.openings}</p><div className="jobs">{visible.map(job => <article className="job" key={job.id}><div><span className="tag">{job.employment_type === 'Full-time' ? t.fullTime : job.employment_type}</span><h2><Link to={`/jobs/${job.id}`}>{job.title}</Link></h2><p className="meta"><MapPin size={16}/>{job.location === 'Remote' ? t.remote : job.location}</p><div className="skills">{job.qualifications.required?.map(skill => <span key={skill}>{skill}</span>)}</div></div><Link className="role-link" to={`/jobs/${job.id}`} aria-label={`${t.details}: ${job.title}`}>{t.details}<ArrowUpRight size={18}/></Link></article>)}</div>{!visible.length && <div className="state"><p>{t.empty}</p><button onClick={() => { setSearch(''); setLocation(''); }}>{t.clear}</button></div>}</section></>}/>
        <Route path="/jobs/:id" element={<JobDetail jobs={jobs}/>}/>
        <Route path="/jobs/:id/apply" element={<Application jobs={jobs} onStatusReference={setStatusReference}/>}/>
        <Route path="*" element={<div className="state"><h1>{t.missing}</h1><Link to="/">{t.back}</Link></div>}/>
      </Routes>}/>
      </Routes>
    </main><footer><span>HireTrack</span><p>{t.footer}</p></footer>
  </>;
}
function JobDetail({ jobs }: { jobs: Job[] }) {
  const { id } = useParams();
  const language = useLanguage(state => state.language);
  const t = messages[language];
  const appT = applicationCopy[language];
  const job = jobs.find(item => item.id === id);
  return <><Link className="back" to="/"><ArrowLeft size={17}/>{t.back}</Link>{job ? <><section className="detail-heading"><span className="tag">{job.employment_type === 'Full-time' ? t.fullTime : job.employment_type}</span><h1>{job.title}</h1><p className="meta"><MapPin size={18}/>{job.location === 'Remote' ? t.remote : job.location}</p></section><div className="detail-grid"><article className="detail-body"><h2>{t.about}</h2><p>{job.description}</p><h2>{t.required}</h2><ul>{job.qualifications.required?.map(item => <li key={item} >{item}</li>)}</ul>{!!job.qualifications.preferred?.length && <><h2>{t.preferred}</h2><ul>{job.qualifications.preferred.map(item => <li key={item}>{item}</li>)}</ul></>}</article><aside><BriefcaseBusiness size={28}/><h2>{appT.title}</h2><p>{mockMode ? appT.demo : appT.liveIntro}</p><Link className="primary-button" to={`/jobs/${job.id}/apply`}>{mockMode ? appT.start : appT.liveStart}</Link></aside></div></> : <h1>{t.missing}</h1>}</>;
}
