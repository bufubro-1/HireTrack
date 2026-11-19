import { useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from './auth';
import {
  assignResponsibleManagers,
  getResponsibleManagers,
  newOperationId,
  parseMemberIds,
  StaffApplicationError,
} from './applications';
import { useLanguage } from './i18n';
import { jobEditorCopy } from './job-editor-copy';
import { JobForm, type JobInput } from './JobManagement';
import type { Job } from './jobs';
import { createRequisition, listRequisitions, publishRequisition, RequisitionError } from './requisitions';
import { Button, Notice, Panel, StatePanel, StatusBadge, TextField } from './components/ui';

export const liveCopy = {
  en: {
    loading: 'Loading jobs…',
    empty: 'No job openings yet.',
    denied: 'You do not have permission to manage job openings.',
    invalid: 'The server rejected this draft or publication. Check the fields and refresh the job list.',
    missing: 'The job no longer exists. Refresh the job list.',
    unavailable: 'The action could not be completed. Check the list before retrying; a previous request may have reached the server.',
    retry: 'Refresh jobs',
    saved: 'Draft saved.',
    published: 'Job published.',
    live: 'Connected API mode. Saved drafts and published jobs are sent to your organization’s backend.',
    publish: 'Publish job',
    manageManagers: 'Responsible hiring managers',
    managerIdsLabel: 'Hiring manager user IDs (24-character hex, comma-separated)',
    managerIdsHint: 'Leave empty and save to revoke all responsible hiring managers for this job.',
    managerIdsInvalid: 'Enter valid 24-character hex user IDs without duplicates.',
    saveManagers: 'Save responsible managers',
    reloadManagers: 'Reload managers',
    managersSaved: 'Responsible hiring managers updated.',
    managersConflict: 'Manager assignment changed concurrently. Reload managers before saving again.',
    managersUnavailable: 'Manager assignment could not be saved. Retry to replay the same operation.',
    managersRefreshFailed: 'Assignment saved, but the current list could not be loaded. Reload before editing.',
  },
  tr: {
    loading: 'İlanlar yükleniyor…',
    empty: 'Henüz ilan yok.',
    denied: 'İlanları yönetme yetkin yok.',
    invalid: 'Sunucu taslağı veya yayınlama isteğini reddetti. Alanları kontrol et ve ilan listesini yenile.',
    missing: 'İlan artık mevcut değil. İlan listesini yenile.',
    unavailable: 'İşlem tamamlanamadı. Tekrar denemeden listeyi kontrol et; önceki istek sunucuya ulaşmış olabilir.',
    retry: 'İlanları yenile',
    saved: 'Taslak kaydedildi.',
    published: 'İlan yayınlandı.',
    live: 'API bağlantı modu. Kaydedilen taslaklar ve yayınlanan ilanlar kurumunun backend sistemine gönderilir.',
    publish: 'İlanı yayınla',
    manageManagers: 'Sorumlu işe alım yöneticileri',
    managerIdsLabel: 'İşe alım yöneticisi kullanıcı ID’leri (24 karakter hex, virgülle ayrılmış)',
    managerIdsHint: 'Bu ilandaki tüm sorumlu yöneticileri kaldırmak için boş bırakıp kaydet.',
    managerIdsInvalid: 'Tekrarsız ve geçerli 24 karakterlik hex kullanıcı ID’leri gir.',
    saveManagers: 'Sorumlu yöneticileri kaydet',
    reloadManagers: 'Yöneticileri yenile',
    managersSaved: 'Sorumlu işe alım yöneticileri güncellendi.',
    managersConflict: 'Yönetici ataması eşzamanlı olarak değişti. Tekrar kaydetmeden önce yöneticileri yenile.',
    managersUnavailable: 'Yönetici ataması kaydedilemedi. Aynı işlemi tekrar denemek için yeniden gönder.',
    managersRefreshFailed: 'Atama kaydedildi ancak güncel liste yüklenemedi. Düzenlemeden önce listeyi yeniden yükle.',
  },
};

export function LiveRequisitions() {
  const path = useLocation().pathname;
  const session = useAuth(state => state.session);
  const allowed = !!session && !session.demo && !!session.token && session.user.active && session.expiresAt > Date.now() && session.user.roles.some(role => role === 'recruiter' || role === 'administrator');
  const t = liveCopy[useLanguage(state => state.language)];
  return allowed ? <LiveJobs key={`${session.token}:${path}`} isRecruiter={session.user.roles.includes('recruiter')}/> : <StatePanel kind="denied" message={t.denied}/>;
}

function ResponsibleManagersPanel({ jobId, jobTitle }: { jobId: string; jobTitle: string }) {
  const language = useLanguage(state => state.language);
  const t = liveCopy[language];
  const [open, setOpen] = useState(false);
  const [revision, setRevision] = useState<number | null>(null);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const pendingOp = useRef<Parameters<typeof assignResponsibleManagers>[1] | 'refresh' | null>(null);
  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => () => controllerRef.current?.abort(), []);

  async function loadManagers() {
    if (busy || pendingOp.current) return;
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const data = await getResponsibleManagers(jobId, controller.signal);
      if (!controller.signal.aborted) {
        setRevision(data.workflow_revision);
        setInput(data.manager_ids.join(', '));
        pendingOp.current = null;
        setOpen(true);
      }
    } catch (reason) {
      if (!controller.signal.aborted && !(reason instanceof DOMException && reason.name === 'AbortError')) {
        setError(t.managersUnavailable);
        setOpen(true);
      }
    } finally {
      if (controllerRef.current === controller) setBusy(false);
    }
  }

  async function saveManagers() {
    if (busy || revision === null) return;
    const parsed = parseMemberIds(input);
    if (!parsed) {
      setError(t.managerIdsInvalid);
      return;
    }
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    setBusy(true);
    setError(null);
    setNotice(null);
    const pending = pendingOp.current;
    try {
      let updated;
      if (pending !== 'refresh') {
        const payload = pending ?? { operation_id: newOperationId(), expected_revision: revision, manager_ids: parsed };
        pendingOp.current = payload;
        updated = await assignResponsibleManagers(jobId, payload, controller.signal);
        if (controller.signal.aborted) return;
      }
      if (pending !== null) {
        pendingOp.current = 'refresh';
        updated = await getResponsibleManagers(jobId, controller.signal);
      }
      if (!controller.signal.aborted && updated) {
        setRevision(updated.workflow_revision);
        setInput(updated.manager_ids.join(', '));
        pendingOp.current = null;
        setNotice(t.managersSaved);
      }
    } catch (reason) {
      if (!controller.signal.aborted && !(reason instanceof DOMException && reason.name === 'AbortError')) {
        if (pendingOp.current === 'refresh') {
          setError(t.managersRefreshFailed);
        } else if (reason instanceof StaffApplicationError && reason.kind === 'conflict') {
          pendingOp.current = null;
          setRevision(null);
          setError(t.managersConflict);
        } else if (reason instanceof StaffApplicationError && reason.kind === 'invalid') {
          pendingOp.current = null;
          setError(t.managerIdsInvalid);
        } else if (reason instanceof StaffApplicationError && (reason.kind === 'denied' || reason.kind === 'missing')) {
          pendingOp.current = null;
          setRevision(null);
          setError(t.denied);
        } else {
          setError(t.managersUnavailable);
        }
      }
    } finally {
      if (controllerRef.current === controller) setBusy(false);
    }
  }

  if (!open) {
    return (
      <Button secondary disabled={busy} onClick={loadManagers} aria-label={`${t.manageManagers}: ${jobTitle}`}>
        {t.manageManagers}
      </Button>
    );
  }

  return (
    <div className="manager-assignment-box">
      <TextField
        id={`managers-${jobId}`}
        label={t.managerIdsLabel}
        hint={t.managerIdsHint}
        value={input}
        disabled={busy || revision === null || pendingOp.current !== null}
        onChange={event => setInput(event.target.value)}
      />
      {notice && <Notice role="status">{notice}</Notice>}
      {error && <p role="alert" className="field-error">{error}</p>}
      <div className="form-actions">
        <Button disabled={busy || revision === null} onClick={saveManagers}>
          {pendingOp.current === 'refresh' ? t.reloadManagers : t.saveManagers}
        </Button>
        {pendingOp.current !== 'refresh' && <Button secondary disabled={busy || pendingOp.current !== null} onClick={loadManagers}>
          {t.reloadManagers}
        </Button>}
      </div>
    </div>
  );
}

function LiveJobs({ isRecruiter }: { isRecruiter: boolean }) {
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
    {!creating && state === 'ready' && !denied && <>{!jobs.length && <StatePanel kind="empty" message={t.empty}/>}<div className="jobs">{jobs.map(job => <Panel key={job.id}><StatusBadge>{labels.statuses[job.status]}</StatusBadge><h2>{job.title}</h2><p className="muted">{job.location}</p><div className="form-actions">{job.status === 'draft' && <Button disabled={busy} onClick={() => mutate(signal => publishRequisition(job.id, signal), 'published')} aria-label={`${t.publish}: ${job.title}`}>{t.publish}</Button>}{isRecruiter && <ResponsibleManagersPanel jobId={job.id} jobTitle={job.title}/>}</div></Panel>)}</div></>}
    {creating && !denied && <JobForm key={formVersion} busy={busy} onSave={(input: JobInput) => mutate(signal => createRequisition(input, signal), 'saved')}/>}
  </>;
}
