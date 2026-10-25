import { useRef, useState, type FormEvent } from 'react';
import { Link, Navigate, Route, Routes, useParams } from 'react-router-dom';
import { useAuth } from './auth';
import { mockMode, useDemoJobs } from './jobs';
import { demoApplications } from './demo-applications';
import { useLanguage } from './i18n';
import { staffCopy } from './staff-copy';
import { personaCopy } from './persona-copy';
import { SessionGate } from './SessionGate';
import { ActionLink, Button, Notice, PageHeading, Panel, StatePanel, StatusBadge, Steps, TextAreaField } from './components/ui';

export function InterviewWorkspace() {
  return <SessionGate persona="interviewer"><InterviewContent/></SessionGate>;
}
function InterviewContent() {
  const language = useLanguage(state => state.language);
  const t = personaCopy[language];
  const staff = staffCopy[language];
  const session = useAuth(state => state.session)!;
  const logout = useAuth(state => state.logout);
  return <div className="workspace"><aside className="staff-sidebar"><p className="eyebrow">HireTrack</p><h2>{t.interviewPanel}</h2><nav aria-label={t.interviewPanel}><Link to="/interviews">{t.interviews}</Link></nav><div className="staff-user"><p>{session.user.display_name || session.user.email}</p><Button secondary onClick={logout}>{staff.logout}</Button></div></aside><section className="staff-content">{session.demo && mockMode ? <><Notice>{t.demoOnly}</Notice><Routes><Route index element={<AssignedInterviews/>}/><Route path=":id/scorecard" element={<AssignedScorecard/>}/><Route path="*" element={<Navigate to="/interviews" replace/>}/></Routes></> : <><PageHeading title={t.interviewPanel}/><Notice role="status">{staff.pending}</Notice></>}<p className="advisory-note">{t.noDecisions}</p></section></div>;
}
function AssignedInterviews() {
  const userId = useAuth(state => state.session?.user.id);
  const t = personaCopy[useLanguage(state => state.language)];
  const jobs = useDemoJobs(state => state.jobs);
  const assigned = demoApplications.filter(application => application.interviewerIds.includes(userId || '') && application.stage === 'Technical Interview');
  return <><PageHeading title={t.interviews} description={t.interviewIntro}/>{!assigned.length ? <StatePanel kind="empty" message={t.noAssignments}/> : <div className="jobs">{assigned.map(application => <Panel key={application.id}><StatusBadge>{application.stage}</StatusBadge><h2>{application.name}</h2><p className="muted">{jobs.find(job=>job.id === application.jobId)?.title}</p><p className="muted">{t.assignment} · {t.notSubmitted}</p><ActionLink to={`/interviews/${application.id}/scorecard`}>{t.openScorecard}</ActionLink></Panel>)}</div>}</>;
}
function AssignedScorecard() {
  const { id } = useParams();
  const session = useAuth(state => state.session);
  const t = personaCopy[useLanguage(state => state.language)];
  const application = demoApplications.find(item => item.id === id);
  if (!application || !application.interviewerIds.includes(session?.user.id || '')) return <StatePanel kind="denied" message={t.noPermission}><ActionLink secondary to="/interviews">{t.backInterviews}</ActionLink></StatePanel>;
  if (application.stage !== 'Technical Interview') return <StatePanel kind="denied" message={t.stageChanged}><ActionLink secondary to="/interviews">{t.backInterviews}</ActionLink></StatePanel>;
  return <ScorecardForm key={application.id} applicationId={application.id} name={application.name} jobId={application.jobId}/>;
}
function ScorecardForm({ applicationId, name, jobId }: { applicationId: string; name: string; jobId: string }) {
  const t = personaCopy[useLanguage(state => state.language)];
  const jobs = useDemoJobs(state => state.jobs);
  const session = useAuth(state => state.session);
  const [feedback, setFeedback] = useState('');
  const [limitations, setLimitations] = useState('');
  const [error, setError] = useState<'required' | 'noPermission' | 'stageChanged' | null>(null);
  const [step, setStep] = useState<'form' | 'review' | 'done'>('form');
  const input = useRef<HTMLTextAreaElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  function permitted() {
    const current = demoApplications.find(application => application.id === applicationId);
    const active = useAuth.getState().session;
    if (!active || !active.demo || active.expiresAt <= Date.now() || !active.user.active || !active.user.roles.includes('interviewer') || !current?.interviewerIds.includes(active.user.id)) { setError('noPermission'); return false; }
    if (current.stage !== 'Technical Interview') { setError('stageChanged'); return false; }
    return true;
  }
  function review(event: FormEvent) {
    event.preventDefault();
    if (!permitted()) return;
    if (!feedback.trim()) { setError('required'); input.current?.focus(); return; }
    setError(null); setStep('review');
    requestAnimationFrame(()=>heading.current?.focus());
  }
  function finish() {
    if (!permitted()) return;
    setFeedback(''); setLimitations(''); setError(null); setStep('done');
    requestAnimationFrame(()=>heading.current?.focus());
  }
  return <><Link className="back" to="/interviews">← {t.backInterviews}</Link><section className="detail-heading"><h1 ref={heading} tabIndex={-1}>{step === 'form' ? t.scorecard : step === 'review' ? t.reviewTitle : t.finished}</h1><p className="muted">{name} · {jobs.find(job=>job.id===jobId)?.title} · {applicationId}</p><StatusBadge>Technical Interview</StatusBadge></section><Steps label={t.progress} labels={[t.criteria,t.reviewTitle,t.result]} current={step === 'form' ? 0 : step === 'review' ? 1 : 2}/>{error && error !== 'required' && <Notice tone="error" role="alert">{t[error]}</Notice>}
    {step === 'form' && <form className="application-form" onSubmit={review} noValidate><Notice tone="warning">{t.rubric}</Notice><div className="criteria-list">{[1,2,3].map(number=><div key={number}><span>{t.criterion} {number}</span><StatusBadge>{t.pendingRating}</StatusBadge></div>)}</div><TextAreaField ref={input} id="interview-feedback" label={t.feedback} hint={t.feedbackHint} required rows={5} value={feedback} error={error === 'required' ? t.required : undefined} onChange={event=>setFeedback(event.target.value)}/><TextAreaField id="interview-limitations" label={t.limitations} rows={3} value={limitations} onChange={event=>setLimitations(event.target.value)}/><Button type="submit" disabled={error === 'noPermission' || error === 'stageChanged'}>{t.review}</Button></form>}
    {step === 'review' && <Panel><h2>{t.feedback}</h2><p className="user-text">{feedback}</p><h2>{t.limitations}</h2><p className="user-text">{limitations || t.noDetails}</p><p className="muted">{t.interviewer}: {session?.user.display_name}</p><Notice tone="warning">{t.rubric}</Notice><div className="form-actions"><Button secondary onClick={()=>setStep('form')}>{t.edit}</Button><Button onClick={finish} disabled={error === 'noPermission' || error === 'stageChanged'}>{t.finish}</Button></div></Panel>}
    {step === 'done' && <Panel><Notice role="status">{t.finishedNote}</Notice><ActionLink secondary to="/interviews">{t.backInterviews}</ActionLink></Panel>}
  </>;
}
