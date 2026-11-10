import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getDemoApplication, type DemoApplication } from './demo-applications';
import { useDemoJobs } from './jobs';
import { useLanguage } from './i18n';
import { personaCopy } from './persona-copy';
import { staffCopy } from './staff-copy';
import { Button, Notice, PageHeading, Panel, StatePanel, StatusBadge } from './components/ui';

export function CandidateDetail() {
  const { id = '' } = useParams();
  const language = useLanguage(state=>state.language);
  const t = personaCopy[language];
  const jobs = useDemoJobs(state=>state.jobs);
  const [result, setResult] = useState<{ id: string; application?: DemoApplication; status: 'ready' | 'error' } | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(()=>{
    const controller = new AbortController();
    getDemoApplication(id, controller.signal).then(application=>{ if (!controller.signal.aborted) setResult({id,application,status:'ready'}); }).catch(()=>{ if (!controller.signal.aborted) setResult({id,status:'error'}); });
    return ()=>controller.abort();
  },[id,attempt]);
  const back = <Link className="back" to="/staff/applications">← {t.backApplications}</Link>;
  if (!result || result.id !== id) return <>{back}<StatePanel kind="loading" message={t.loading}/></>;
  if (result.status === 'error') return <>{back}<StatePanel kind="error" message={t.error}><Button onClick={()=>{setResult(null);setAttempt(value=>value+1);}}>{t.retry}</Button></StatePanel></>;
  const application = result.application;
  if (!application) return <>{back}<StatePanel kind="empty" message={t.missing}/></>;
  return <>{back}<PageHeading title={application.name} description={`${jobs.find(job=>job.id===application.jobId)?.title || application.jobId} · ${application.id}`}><StatusBadge>{staffCopy[language].states[application.stage]}</StatusBadge></PageHeading><div className="detail-grid"><div className="panel-stack"><Panel><h2>{t.profile}</h2><p>{t.profileText}</p></Panel><Panel><div className="section-heading"><h2>{t.assessment}</h2><StatusBadge tone="success">{t.advisory}</StatusBadge></div><StatusBadge tone={application.processing === 'uncertain' || application.processing === 'failed' ? 'warning' : 'neutral'}>{t.processingStates[application.processing]}</StatusBadge>{application.processing === 'completed' ? <><p className="muted">{t.completedText}</p><h3>{t.gaps}</h3><p>{t.gapText}</p><Notice tone="warning">{t.gapText}</Notice></> : <StatePanel kind={application.processing === 'failed' ? 'error' : application.processing === 'uncertain' ? 'uncertain' : 'loading'} message={t[application.processing]}/>}</Panel></div><Panel><h2>{t.details}</h2><dl className="review-details"><div><dt>{t.received}</dt><dd>{new Intl.DateTimeFormat(language,{dateStyle:'medium',timeZone:'UTC'}).format(new Date(`${application.received}T00:00:00Z`))}</dd></div><div><dt>{t.state}</dt><dd>{t.processingStates[application.processing]}</dd></div></dl><Notice>{t.noDecisions}</Notice></Panel></div></>;
}
