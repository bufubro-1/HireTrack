import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, Navigate, Route, Routes, useParams } from 'react-router-dom';
import { useAuth } from './auth';
import {
  createScorecardDraft,
  getStaffApplication,
  listApplicationScorecards,
  listAssignedInterviews,
  newOperationId,
  SCORECARD_CRITERIA,
  StaffApplicationError,
  submitScorecardDraft,
  updateScorecardDraft,
  type ScorecardCriteriaMap,
  type ScorecardCriterionKey,
  type ScorecardMutationReceipt,
  type ScorecardRecord,
  type StaffApplication,
  type VersionedScorecard,
} from './applications';
import { demoApplications } from './demo-applications';
import { useLanguage } from './i18n';
import { listJobs, mockMode, useDemoJobs, type Job } from './jobs';
import { scorecardCriteriaLabels } from './LiveApplications';
import { personaCopy } from './persona-copy';
import { SessionGate } from './SessionGate';
import { staffCopy } from './staff-copy';
import { ActionLink, Button, Notice, PageHeading, Panel, StatePanel, StatusBadge, Steps, TextAreaField } from './components/ui';

export const liveInterviewCopy = {
  en: {
    liveNotice: 'Connected API mode. Assigned interviews and versioned four-criterion scorecards are synchronized with your organization’s backend.',
    refresh: 'Refresh assigned interviews',
    ratingLabel: 'Rating (1–5)',
    unrated: 'Not rated yet',
    justificationLabel: 'Written justification',
    saveDraft: 'Save draft',
    submitScorecard: 'Submit scorecard',
    draftSaved: 'Scorecard draft saved.',
    submittedNotice: 'Scorecard submitted. Submitted versions are immutable; only a recruiter can reopen a new version.',
    incompleteCriteria: 'All four criteria require an integer rating (1–5) and nonblank written justification before submission.',
    conflictError: 'Scorecard state or workflow revision changed concurrently. Reload the scorecard before continuing.',
    unavailableError: 'Scorecard action could not be confirmed. Retry to replay the identical operation safely.',
    reloadScorecard: 'Reload scorecard',
    refreshHistory: 'Refresh scorecard history',
    historyRefreshError: 'Could not refresh scorecard history. Your submission was saved.',
    historyHeading: 'Submitted & prior scorecard versions',
    versionBadge: 'Version',
    legacyBadge: 'Legacy read-only',
    submittedBadge: 'Submitted (read-only)',
    draftBadge: 'Editable draft',
    technicalScore: 'Technical score',
    communicationScore: 'Communication score',
  },
  tr: {
    liveNotice: 'API bağlantı modu. Atanmış görüşmeler ve dört kriterli versiyonlu değerlendirmeler kurumunun backend sistemiyle senkronize edilir.',
    refresh: 'Atanmış görüşmeleri yenile',
    ratingLabel: 'Puan (1–5)',
    unrated: 'Henüz puanlanmadı',
    justificationLabel: 'Yazılı gerekçe',
    saveDraft: 'Taslağı kaydet',
    submitScorecard: 'Değerlendirmeyi gönder',
    draftSaved: 'Değerlendirme taslağı kaydedildi.',
    submittedNotice: 'Değerlendirme gönderildi. Gönderilen sürümler değiştirilemez; yeni sürümü yalnızca işe alım uzmanı (recruiter) açabilir.',
    incompleteCriteria: 'Gönderim öncesinde dört kriterin tamamı için 1–5 arası tam sayı puan ve yazılı gerekçe zorunludur.',
    conflictError: 'Değerlendirme durumu veya iş akışı revizyonu eşzamanlı değişti. Devam etmeden önce değerlendirmeyi yenile.',
    unavailableError: 'Değerlendirme işlemi doğrulanamadı. Aynı işlemi güvenle tekrar göndermek için yeniden dene.',
    reloadScorecard: 'Değerlendirmeyi yenile',
    refreshHistory: 'Değerlendirme geçmişini yenile',
    historyRefreshError: 'Değerlendirme geçmişi yenilenemedi. Gönderimin kaydedildi.',
    historyHeading: 'Gönderilmiş ve önceki değerlendirme sürümleri',
    versionBadge: 'Sürüm',
    legacyBadge: 'Eski sürüm (salt okunur)',
    submittedBadge: 'Gönderildi (salt okunur)',
    draftBadge: 'Düzenlenebilir taslak',
    technicalScore: 'Teknik puan',
    communicationScore: 'İletişim puanı',
  },
};

export function InterviewWorkspace() {
  return <SessionGate persona="interviewer"><InterviewContent/></SessionGate>;
}

function InterviewContent() {
  const language = useLanguage(state => state.language);
  const t = personaCopy[language];
  const staff = staffCopy[language];
  const session = useAuth(state => state.session)!;
  const logout = useAuth(state => state.logout);
  return (
    <div className="workspace">
      <aside className="staff-sidebar">
        <p className="eyebrow">HireTrack</p>
        <h2>{t.interviewPanel}</h2>
        <nav aria-label={t.interviewPanel}>
          <Link to="/interviews">{t.interviews}</Link>
        </nav>
        <div className="staff-user">
          <p>{session.user.display_name || session.user.email}</p>
          <Button secondary onClick={logout}>{staff.logout}</Button>
        </div>
      </aside>
      <section className="staff-content">
        {session.demo && mockMode ? (
          <>
            <Notice>{t.demoOnly}</Notice>
            <Routes>
              <Route index element={<AssignedInterviews/>}/>
              <Route path=":id/scorecard" element={<AssignedScorecard/>}/>
              <Route path="*" element={<Navigate to="/interviews" replace/>}/>
            </Routes>
          </>
        ) : (
          <Routes>
            <Route index element={<LiveAssignedInterviews key={session.token}/>}/>
            <Route path=":id/scorecard" element={<LiveAssignedScorecard/>}/>
            <Route path="*" element={<Navigate to="/interviews" replace/>}/>
          </Routes>
        )}
        <p className="advisory-note">{t.noDecisions}</p>
      </section>
    </div>
  );
}

function LiveAssignedInterviews() {
  const language = useLanguage(state => state.language);
  const t = personaCopy[language];
  const live = liveInterviewCopy[language];
  const [items, setItems] = useState<StaffApplication[]>([]);
  const [jobsById, setJobsById] = useState<Record<string, Job>>({});
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');
  const [errorKind, setErrorKind] = useState<StaffApplicationError['kind'] | null>(null);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      listAssignedInterviews(controller.signal),
      listJobs(controller.signal).catch(() => [] as Job[]),
    ])
      .then(([applications, jobs]) => {
        if (!controller.signal.aborted) {
          setItems(applications);
          setJobsById(Object.fromEntries(jobs.map(job => [job.id, job])));
          setStatus('ready');
        }
      })
      .catch(err => {
        if (!controller.signal.aborted) {
          setErrorKind(err instanceof StaffApplicationError ? err.kind : 'unavailable');
          setStatus('error');
        }
      });
    return () => controller.abort();
  }, [revision]);

  function refresh() {
    setStatus('loading');
    setErrorKind(null);
    setRevision(value => value + 1);
  }

  const assigned = items.filter(item => item.state === 'Technical Interview');

  return (
    <>
      <PageHeading title={t.interviews} description={t.interviewIntro}>
        <Button secondary disabled={status === 'loading'} onClick={refresh}>
          {live.refresh}
        </Button>
      </PageHeading>
      <Notice>{live.liveNotice}</Notice>
      {status === 'loading' && <StatePanel kind="loading" message={t.loading}/>}
      {status === 'error' && (
        <StatePanel kind={errorKind === 'denied' ? 'denied' : 'error'} message={errorKind === 'denied' ? t.noPermission : t.error}>
          {errorKind !== 'denied' && <Button onClick={refresh}>{t.retry}</Button>}
        </StatePanel>
      )}
      {status === 'ready' && (
        !assigned.length ? (
          <StatePanel kind="empty" message={t.noAssignments}/>
        ) : (
          <div className="jobs">
            {assigned.map(application => (
              <Panel key={application.id}>
                <StatusBadge>{application.state}</StatusBadge>
                <h2>{application.candidate.full_name}</h2>
                <p className="muted">{jobsById[application.job_id]?.title || application.job_id}</p>
                <ActionLink to={`/interviews/${application.id}/scorecard`}>{t.openScorecard}</ActionLink>
              </Panel>
            ))}
          </div>
        )
      )}
    </>
  );
}

type CriteriaFormState = Record<ScorecardCriterionKey, { rating: string; justification: string }>;

function emptyCriteriaForm(): CriteriaFormState {
  return {
    technical_knowledge: { rating: '', justification: '' },
    problem_solving: { rating: '', justification: '' },
    solution_reasoning: { rating: '', justification: '' },
    technical_communication: { rating: '', justification: '' },
  };
}

function formFromCriteria(criteria?: ScorecardCriteriaMap): CriteriaFormState {
  const next = emptyCriteriaForm();
  if (!criteria) return next;
  for (const key of SCORECARD_CRITERIA) {
    const entry = criteria[key];
    next[key] = {
      rating: typeof entry?.rating === 'number' ? String(entry.rating) : '',
      justification: entry?.justification || '',
    };
  }
  return next;
}

function buildCriteriaPayload(form: CriteriaFormState): ScorecardCriteriaMap {
  const payload: ScorecardCriteriaMap = {};
  for (const key of SCORECARD_CRITERIA) {
    const ratingNum = form[key].rating ? Number(form[key].rating) : null;
    const text = form[key].justification.trim();
    if (ratingNum !== null || text) {
      payload[key] = {
        rating: ratingNum,
        justification: text || null,
      };
    }
  }
  return payload;
}

function isCriteriaComplete(form: CriteriaFormState): boolean {
  return SCORECARD_CRITERIA.every(key => {
    const ratingNum = Number(form[key].rating);
    return Number.isInteger(ratingNum) && ratingNum >= 1 && ratingNum <= 5 && form[key].justification.trim().length > 0;
  });
}

function LiveAssignedScorecard() {
  const { id = '' } = useParams();
  return <LiveAssignedScorecardEditor key={id} id={id}/>;
}

function LiveAssignedScorecardEditor({ id }: { id: string }) {
  const session = useAuth(state => state.session);
  const language = useLanguage(state => state.language);
  const t = personaCopy[language];
  const live = liveInterviewCopy[language];
  const criteriaLabels = scorecardCriteriaLabels[language];

  const [loadState, setLoadState] = useState<'loading' | 'ready' | 'error'>('loading');
  const [errorKind, setErrorKind] = useState<StaffApplicationError['kind'] | null>(null);
  const [application, setApplication] = useState<StaffApplication | null>(null);
  const [scorecards, setScorecards] = useState<ScorecardRecord[]>([]);
  const [workflowRevision, setWorkflowRevision] = useState(0);
  const [form, setForm] = useState<CriteriaFormState>(emptyCriteriaForm);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [retryAction, setRetryAction] = useState<'save' | 'submit' | null>(null);
  const [submittedPendingRefresh, setSubmittedPendingRefresh] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [reloadCount, setReloadCount] = useState(0);

  const draftOp = useRef<{ key: string; operationId: string } | null>(null);
  const submitOp = useRef<{ key: string; operationId: string } | null>(null);
  const pendingRefresh = useRef<'draft' | 'submit' | null>(null);
  const actionController = useRef<AbortController | null>(null);

  useEffect(() => () => actionController.current?.abort(), []);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([getStaffApplication(id, controller.signal, 'assigned'), listApplicationScorecards(id, controller.signal, 'assigned')])
      .then(([appData, cardData]) => {
        if (!controller.signal.aborted) {
          setApplication(appData);
          setScorecards(cardData.items);
          setWorkflowRevision(cardData.workflow_revision);
          const draft = cardData.items.find(
            (card): card is VersionedScorecard => card.format === 'versioned' && card.status === 'draft' && !card.read_only,
          );
          setForm(formFromCriteria(draft?.criteria));
          setDirty(false);
          setLoadState('ready');
        }
      })
      .catch(err => {
        if (!controller.signal.aborted) {
          setErrorKind(err instanceof StaffApplicationError ? err.kind : 'unavailable');
          setLoadState('error');
        }
      });
    return () => controller.abort();
  }, [id, reloadCount]);

  function reloadScorecard() {
    if (busy || retryAction) return;
    actionController.current?.abort();
    draftOp.current = null;
    submitOp.current = null;
    pendingRefresh.current = null;
    setActionError(null);
    setNotice(null);
    setLoadState('loading');
    setReloadCount(value => value + 1);
  }

  const back = <Link className="back" to="/interviews">← {t.backInterviews}</Link>;

  if (loadState === 'loading') {
    return <>{back}<StatePanel kind="loading" message={t.loading}/></>;
  }

  if (loadState === 'error' || !application) {
    const denied = errorKind === 'denied' || errorKind === 'missing';
    return (
      <>
        {back}
        <StatePanel kind={denied ? 'denied' : 'error'} message={denied ? t.noPermission : t.error}>
          {!denied && <Button onClick={reloadScorecard}>{t.retry}</Button>}
        </StatePanel>
      </>
    );
  }

  if (application.state !== 'Technical Interview') {
    return (
      <>
        {back}
        <StatePanel kind="denied" message={t.stageChanged}>
          <ActionLink secondary to="/interviews">{t.backInterviews}</ActionLink>
        </StatePanel>
      </>
    );
  }

  const currentApp = application;
  const userId = session?.user.id || '';
  const myCards = scorecards.filter(card => card.interviewer_id === userId);
  const activeDraft = myCards.find(
    (card): card is VersionedScorecard => card.format === 'versioned' && card.status === 'draft' && !card.read_only,
  );
  const canEditOrCreate = !submittedPendingRefresh && (!!activeDraft || myCards.length === 0);
  const historyCards = scorecards.filter(card => card.read_only);

  function clearDeniedEditor() {
    draftOp.current = null;
    submitOp.current = null;
    pendingRefresh.current = null;
    setApplication(null);
    setScorecards([]);
    setForm(emptyCriteriaForm());
    setDirty(false);
    setRetryAction(null);
    setSubmittedPendingRefresh(false);
    setErrorKind('denied');
    setLoadState('error');
  }

  function upsertDraftInState(receipt: ScorecardMutationReceipt, criteriaPayload: ScorecardCriteriaMap) {
    setScorecards(prev => {
      const exists = prev.some(card => card.id === receipt.id);
      const nextDraft: VersionedScorecard = {
        id: receipt.id,
        application_id: currentApp.id,
        interviewer_id: userId || receipt.interviewer_id,
        format: 'versioned',
        read_only: false,
        version: receipt.version,
        status: 'draft',
        previous_version_id: receipt.previous_version_id,
        criteria: criteriaPayload,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      };
      return exists ? prev.map(card => (card.id === receipt.id ? nextDraft : card)) : [...prev, nextDraft];
    });
  }

  async function refreshCards(signal: AbortSignal) {
    const [currentApplication, refreshed] = await Promise.all([
      getStaffApplication(currentApp.id, signal, 'assigned'),
      listApplicationScorecards(currentApp.id, signal, 'assigned'),
    ]);
    if (!signal.aborted) {
      setApplication(currentApplication);
      pendingRefresh.current = null;
      setSubmittedPendingRefresh(false);
      setScorecards(refreshed.items);
      setWorkflowRevision(refreshed.workflow_revision);
      const latestDraft = refreshed.items.find(
        (card): card is VersionedScorecard => card.format === 'versioned' && card.status === 'draft' && !card.read_only,
      );
      setForm(formFromCriteria(latestDraft?.criteria));
      setDirty(false);
    }
    return refreshed;
  }

  async function handleSaveDraft() {
    if (busy || retryAction === 'submit') return;
    actionController.current?.abort();
    const controller = new AbortController();
    actionController.current = controller;
    setBusy(true);
    setRetryAction(null);
    setActionError(null);
    setNotice(null);

    try {
      if (pendingRefresh.current === 'submit') {
        await refreshCards(controller.signal);
        if (!controller.signal.aborted) setNotice(live.submittedNotice);
        return;
      }

      if (pendingRefresh.current === 'draft') {
        await refreshCards(controller.signal);
        if (!controller.signal.aborted) setNotice(live.draftSaved);
        return;
      }

      const criteriaPayload = buildCriteriaPayload(form);
      const opKey = `${workflowRevision}:${activeDraft?.id || 'new'}:${JSON.stringify(criteriaPayload)}`;
      const operationId = draftOp.current?.key === opKey ? draftOp.current.operationId : newOperationId();
      draftOp.current = { key: opKey, operationId };

      const receipt = activeDraft
        ? await updateScorecardDraft(
          currentApp.id,
          activeDraft.id,
          { operation_id: operationId, expected_revision: workflowRevision, criteria: criteriaPayload },
          controller.signal,
        )
        : await createScorecardDraft(
          currentApp.id,
          { operation_id: operationId, expected_revision: workflowRevision, criteria: criteriaPayload },
          controller.signal,
        );
      if (!controller.signal.aborted) {
        draftOp.current = null;
        setWorkflowRevision(receipt.workflow_revision);
        setDirty(false);
        upsertDraftInState(receipt, criteriaPayload);
        pendingRefresh.current = 'draft';
        await refreshCards(controller.signal);
        if (!controller.signal.aborted) setNotice(live.draftSaved);
      }
    } catch (err) {
      if (!controller.signal.aborted && !(err instanceof DOMException && err.name === 'AbortError')) {
        if (err instanceof StaffApplicationError && err.kind === 'conflict') {
          draftOp.current = null;
          pendingRefresh.current = null;
          setActionError(live.conflictError);
          setLoadState('loading');
          setReloadCount(value => value + 1);
        } else if (err instanceof StaffApplicationError && (err.kind === 'denied' || err.kind === 'missing')) {
          clearDeniedEditor();
        } else if (err instanceof StaffApplicationError && err.kind === 'invalid') {
          draftOp.current = null;
          setActionError(live.incompleteCriteria);
          setLoadState('loading');
          setReloadCount(value => value + 1);
        } else {
          if (draftOp.current) setRetryAction('save');
          setActionError(live.unavailableError);
        }
      }
    } finally {
      if (actionController.current === controller) setBusy(false);
    }
  }

  async function handleSubmitScorecard() {
    if (busy || retryAction === 'save') return;
    if (pendingRefresh.current !== 'submit' && !isCriteriaComplete(form)) {
      setActionError(live.incompleteCriteria);
      return;
    }
    actionController.current?.abort();
    const controller = new AbortController();
    actionController.current = controller;
    setBusy(true);
    setRetryAction(null);
    setActionError(null);
    setNotice(null);

    try {
      if (pendingRefresh.current === 'submit') {
        await refreshCards(controller.signal);
        if (!controller.signal.aborted) setNotice(live.submittedNotice);
        return;
      }

      if (pendingRefresh.current === 'draft') {
        await refreshCards(controller.signal);
        if (!controller.signal.aborted) setNotice(live.draftSaved);
        return;
      }

      let currentCardId = activeDraft?.id;
      let currentRevision = workflowRevision;

      if (!currentCardId || dirty) {
        const criteriaPayload = buildCriteriaPayload(form);
        const draftKey = `${currentRevision}:${currentCardId || 'new'}:${JSON.stringify(criteriaPayload)}`;
        const draftOperationId = draftOp.current?.key === draftKey ? draftOp.current.operationId : newOperationId();
        draftOp.current = { key: draftKey, operationId: draftOperationId };

        const draftReceipt = currentCardId
          ? await updateScorecardDraft(
            currentApp.id,
            currentCardId,
            { operation_id: draftOperationId, expected_revision: currentRevision, criteria: criteriaPayload },
            controller.signal,
          )
          : await createScorecardDraft(
            currentApp.id,
            { operation_id: draftOperationId, expected_revision: currentRevision, criteria: criteriaPayload },
            controller.signal,
          );
        if (controller.signal.aborted) return;
        draftOp.current = null;
        currentCardId = draftReceipt.id;
        currentRevision = draftReceipt.workflow_revision;
        setWorkflowRevision(currentRevision);
        setDirty(false);
        upsertDraftInState(draftReceipt, criteriaPayload);
        pendingRefresh.current = 'draft';
      }

      pendingRefresh.current = null;
      const submitKey = `${currentRevision}:submit:${currentCardId}`;
      const submitOperationId = submitOp.current?.key === submitKey ? submitOp.current.operationId : newOperationId();
      submitOp.current = { key: submitKey, operationId: submitOperationId };

      const submitReceipt = await submitScorecardDraft(
        currentApp.id,
        currentCardId,
        { operation_id: submitOperationId, expected_revision: currentRevision },
        controller.signal,
      );
      if (!controller.signal.aborted) {
        submitOp.current = null;
        setWorkflowRevision(submitReceipt.workflow_revision);
        setDirty(false);
        setSubmittedPendingRefresh(true);
        pendingRefresh.current = 'submit';
        await refreshCards(controller.signal);
        if (!controller.signal.aborted) setNotice(live.submittedNotice);
      }
    } catch (err) {
      if (!controller.signal.aborted && !(err instanceof DOMException && err.name === 'AbortError')) {
        if (err instanceof StaffApplicationError && (err.kind === 'denied' || err.kind === 'missing')) {
          clearDeniedEditor();
        } else if (pendingRefresh.current === 'submit') {
          setActionError(live.historyRefreshError);
        } else if (err instanceof StaffApplicationError && err.kind === 'conflict') {
          draftOp.current = null;
          submitOp.current = null;
          pendingRefresh.current = null;
          setActionError(live.conflictError);
          setLoadState('loading');
          setReloadCount(value => value + 1);
        } else if (err instanceof StaffApplicationError && err.kind === 'invalid') {
          draftOp.current = null;
          submitOp.current = null;
          setActionError(live.incompleteCriteria);
          setLoadState('loading');
          setReloadCount(value => value + 1);
        } else {
          if (draftOp.current || submitOp.current) setRetryAction('submit');
          setActionError(live.unavailableError);
        }
      }
    } finally {
      if (actionController.current === controller) setBusy(false);
    }
  }

  return (
    <>
      {back}
      <PageHeading title={t.scorecard} description={`${application.candidate.full_name} · ${application.id}`}>
        <StatusBadge>{application.state}</StatusBadge>
      </PageHeading>
      {notice && <Notice role="status">{notice}</Notice>}
      {actionError && (
        <div>
          <Notice tone="error" role="alert">{actionError}</Notice>
          {submittedPendingRefresh ? (
            <Button secondary disabled={busy} onClick={handleSubmitScorecard}>{live.refreshHistory}</Button>
          ) : (
            <Button secondary disabled={busy || retryAction !== null || pendingRefresh.current !== null} onClick={reloadScorecard}>{live.reloadScorecard}</Button>
          )}
        </div>
      )}

      {canEditOrCreate ? (
        <Panel>
          <div className="section-heading">
            <h2>{t.criteria}</h2>
            <StatusBadge>{activeDraft ? `${live.versionBadge} ${activeDraft.version} · ${live.draftBadge}` : live.draftBadge}</StatusBadge>
          </div>
          <div className="application-form">
            {SCORECARD_CRITERIA.map(key => (
              <div key={key} className="criterion-editor">
                <h3>{criteriaLabels[key]}</h3>
                <div className="form-field">
                  <label htmlFor={`rating-${key}`}>{ `${criteriaLabels[key]} — ${live.ratingLabel}` }</label>
                  <select
                    id={`rating-${key}`}
                    value={form[key].rating}
                    disabled={busy || retryAction !== null || pendingRefresh.current !== null}
                    onChange={event => {
                      const value = event.target.value;
                      setForm(prev => ({ ...prev, [key]: { ...prev[key], rating: value } }));
                      setDirty(true);
                      draftOp.current = null;
                      submitOp.current = null;
                    }}
                  >
                    <option value="">{live.unrated}</option>
                    {[1, 2, 3, 4, 5].map(score => (
                      <option key={score} value={String(score)}>{score}</option>
                    ))}
                  </select>
                </div>
                <TextAreaField
                  id={`justification-${key}`}
                  label={`${criteriaLabels[key]} — ${live.justificationLabel}`}
                  rows={3}
                  maxLength={2000}
                  disabled={busy || retryAction !== null || pendingRefresh.current !== null}
                  value={form[key].justification}
                  onChange={event => {
                    const value = event.target.value;
                    setForm(prev => ({ ...prev, [key]: { ...prev[key], justification: value } }));
                    setDirty(true);
                    draftOp.current = null;
                    submitOp.current = null;
                  }}
                />
              </div>
            ))}
            <div className="form-actions">
              <Button secondary disabled={busy || retryAction === 'submit'} onClick={handleSaveDraft}>
                {live.saveDraft}
              </Button>
              <Button disabled={busy || retryAction === 'save'} onClick={handleSubmitScorecard}>
                {live.submitScorecard}
              </Button>
            </div>
          </div>
        </Panel>
      ) : (
        <Notice role="status">{live.submittedNotice}</Notice>
      )}

      {historyCards.length > 0 && (
        <Panel>
          <h2>{live.historyHeading}</h2>
          <div className="panel-stack">
            {historyCards.map(card => (
              <div key={card.id} className="scorecard-item">
                <div className="badge-row">
                  {card.format === 'legacy' ? (
                    <StatusBadge tone="warning">{live.legacyBadge}</StatusBadge>
                  ) : (
                    <>
                      <StatusBadge>{live.versionBadge} {card.version}</StatusBadge>
                      <StatusBadge tone="success">{live.submittedBadge}</StatusBadge>
                    </>
                  )}
                </div>
                {card.format === 'legacy' ? (
                  <div>
                    <p>
                      <strong>{live.technicalScore}:</strong> {card.technical_score}/5 ·{' '}
                      <strong>{live.communicationScore}:</strong> {card.communication_score}/5
                    </p>
                    <p>{card.feedback}</p>
                  </div>
                ) : (
                  <ul>
                    {SCORECARD_CRITERIA.map(key => {
                      const entry = card.criteria[key];
                      return (
                        <li key={key}>
                          <strong>{criteriaLabels[key]}:</strong> {entry?.rating}/5 — {entry?.justification}
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </Panel>
      )}
    </>
  );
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
