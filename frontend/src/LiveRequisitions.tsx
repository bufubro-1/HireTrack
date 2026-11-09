import { useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from './auth';
import { useLanguage } from './i18n';
import { jobEditorCopy } from './job-editor-copy';
import { JobForm, type JobInput } from './JobManagement';
import type { Job } from './jobs';
import { createRequisition, listRequisitions, publishRequisition, RequisitionError } from './requisitions';
import { Button, Notice, Panel, StatePanel, StatusBadge } from './components/ui';

export const liveCopy = {
  en: { loading: 'Loading jobs…', empty: 'No job openings yet.', denied: 'You do not have permission to manage job openings.', invalid: 'The server rejected this draft or publication. Check the fields and refresh the job list.', missing: 'The job no longer exists. Refresh the job list.', unavailable: 'The action could not be completed. Check the list before retrying; a previous request may have reached the server.', retry: 'Refresh jobs', saved: 'Draft saved.', published: 'Job published.', live: 'Connected API mode. Saved drafts and published jobs are sent to your organization’s backend.', publish: 'Publish job' },
  tr: { loading: 'İlanlar yükleniyor…', empty: 'Henüz ilan yok.', denied: 'İlanları yönetme yetkin yok.', invalid: 'Sunucu taslağı veya yayınlama isteğini reddetti. Alanları kontrol et ve ilan listesini yenile.', missing: 'İlan artık mevcut değil. İlan listesini yenile.', unavailable: 'İşlem tamamlanamadı. Tekrar denemeden listeyi kontrol et; önceki istek sunucuya ulaşmış olabilir.', retry: 'İlanları yenile', saved: 'Taslak kaydedildi.', published: 'İlan yayınlandı.', live: 'API bağlantı modu. Kaydedilen taslaklar ve yayınlanan ilanlar kurumunun backend sistemine gönderilir.', publish: 'İlanı yayınla' },
};

export function LiveRequisitions() {
  const path = useLocation().pathname;
  const session = useAuth(state => state.session);
  const allowed = !!session && !session.demo && !!session.token && session.user.active && session.expiresAt > Date.now() && session.user.roles.some(role => role === 'recruiter' || role === 'administrator');
  const t = liveCopy[useLanguage(state => state.language)];
  return allowed ? <LiveJobs key={`${session.token}:${path}`}/> : <StatePanel kind="denied" message={t.denied}/>;
}
function LiveJobs() {
  const language = useLanguage(state => state.language); const t = liveCopy[language]; const labels = jobEditorCopy[language];
  const creating = useLocation().pathname === '/staff/jobs/new';
  const [jobs, setJobs] = useState<Job[]>([]);
  const [state, setState] = useState<'loading' | 'ready' | 'error'>('loading');
  const [error, setError] = useState<RequisitionError['kind'] | null>(null);
  const [notice, setNotice] = useState<'saved' | 'published' | null>(null);
  const [revision, setRevision] = useState(0); const [busy, setBusy] = useState(false); const [formVersion, setFormVersion] = useState(0);
  const mutation = useRef<AbortController | null>(null);
  useEffect(() => () => { mutation.current?.abort(); mutation.current = null; }, []);
  useEffect(() => {
    const controller = new AbortController();
    listRequisitions(controller.signal).then(items => { if (!controller.signal.aborted) { setJobs(items); setState('ready'); } }).catch(reason => { if (!controller.signal.aborted) { setError(reason instanceof RequisitionError ? reason.kind : 'unavailable'); setState('error'); } });
    return () => controller.abort();
  }, [revision]);
  function refresh() { setState('loading'); setJobs([]); setError(null); setRevision(value => value + 1); }
  async function mutate(action: (signal: AbortSignal) => Promise<Job>, success: 'saved' | 'published') {
    if (mutation.current) return;
    const controller = new AbortController(); mutation.current = controller;
    setBusy(true); setError(null); setNotice(null);
    try {
      await action(controller.signal);
      if (!controller.signal.aborted) { setNotice(success); if (success === 'saved') setFormVersion(value => value + 1); refresh(); }
    } catch (reason) { if (!controller.signal.aborted && !(reason instanceof DOMException && reason.name === 'AbortError')) setError(reason instanceof RequisitionError ? reason.kind : 'unavailable'); }
    finally { if (mutation.current === controller) { mutation.current = null; setBusy(false); } }
  }
  const denied = error === 'denied';
  return <><div className="section-heading"><h1>{labels.heading}</h1>{!creating && !denied && <Link className="primary-button" to="/staff/jobs/new">{labels.create}</Link>}</div><Notice>{t.live}</Notice>{notice && <Notice role="status">{t[notice]}</Notice>}{error && <StatePanel kind={denied ? 'denied' : 'error'} message={t[error]}/>}
    {state === 'loading' && <StatePanel kind="loading" message={t.loading}/>}
    {!denied && <Button secondary disabled={busy || state === 'loading'} onClick={refresh}>{t.retry}</Button>}
    {!creating && state === 'ready' && !denied && <>{!jobs.length && <StatePanel kind="empty" message={t.empty}/>}<div className="jobs">{jobs.map(job => <Panel key={job.id}><StatusBadge>{labels.statuses[job.status]}</StatusBadge><h2>{job.title}</h2><p className="muted">{job.location}</p>{job.status === 'draft' && <Button disabled={busy} onClick={() => mutate(signal => publishRequisition(job.id, signal), 'published')} aria-label={`${t.publish}: ${job.title}`}>{t.publish}</Button>}</Panel>)}</div></>}
    {creating && !denied && <JobForm key={formVersion} busy={busy} onSave={(input: JobInput) => mutate(signal => createRequisition(input, signal), 'saved')}/>}
  </>;
}
