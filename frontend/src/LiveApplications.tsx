import { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { canViewRecruitment, useAuth } from './auth';
import {
  allowedTargetStates,
  assignApplicationInterviewers,
  getApplicationAssessment,
  getApplicationInterviewers,
  getStaffApplication,
  getStaffApplicationPage,
  listApplicationScorecards,
  newOperationId,
  parseMemberIds,
  reopenScorecard,
  SCORECARD_CRITERIA,
  StaffApplicationError,
  transitionApplication,
  type AssessmentBody,
  type CriterionResult,
  type PipelineState,
  type ProcessingStatus,
  type ScorecardCriterionKey,
  type ScorecardRecord,
  type StaffApplication,
  type StaffAssessment,
} from './applications';
import { useLanguage } from './i18n';
import type { Job } from './jobs';
import { personaCopy } from './persona-copy';
import { listRequisitions, RequisitionError } from './requisitions';
import { staffCopy } from './staff-copy';
import { Button, DataTable, Notice, PageHeading, Panel, StatePanel, StatusBadge, TextAreaField, TextField } from './components/ui';

export const scorecardCriteriaLabels: Record<'en' | 'tr', Record<ScorecardCriterionKey, string>> = {
  en: {
    technical_knowledge: 'Technical knowledge',
    problem_solving: 'Problem solving',
    solution_reasoning: 'Solution reasoning',
    technical_communication: 'Technical communication',
  },
  tr: {
    technical_knowledge: 'Teknik bilgi',
    problem_solving: 'Problem çözme',
    solution_reasoning: 'Çözüm muhakemesi',
    technical_communication: 'Teknik iletişim',
  },
};

export const liveApplicationCopy = {
  en: {
    loading: 'Loading applications…',
    denied: 'You do not have permission to view candidate applications.',
    missing: 'Application not found.',
    conflict: 'Application state or revision changed concurrently. Reload candidate details before trying again.',
    invalid: 'The server rejected this workflow request. Check the fields and try again.',
    unavailable: 'Applications could not be loaded right now.',
    loadingMore: 'Loading more applications…',
    continuationUnavailable: 'Some applications could not be loaded.',
    assessmentLoading: 'Loading assessment…',
    assessmentUnavailable: 'The assessment could not be loaded.',
    assessmentMissing: 'No assessment is available.',
    assessmentDenied: 'You do not have permission to view this assessment.',
    assessmentRetry: 'Retry assessment',
    latestAnalysis: 'Latest analysis',
    publishedAssessment: 'Last published assessment',
    publishedNone: 'No published assessment is available.',
    publishedUnavailable: 'The published assessment could not be verified.',
    resumeVersion: 'Resume input',
    criteriaVersion: 'Job criteria input',
    inputCurrent: 'Current input version',
    inputOlder: 'Older input version',
    inputUnknown: 'Input version not recorded or current version unavailable.',
    refresh: 'Refresh applications',
    clearFilters: 'Clear filters',
    liveNotice: 'Connected API mode. Candidate profiles and AI-assisted assessments are loaded from your organization’s backend.',
    email: 'Email',
    phone: 'Phone',
    notProvided: 'Not provided',
    totalExperience: 'Total experience',
    years: 'years',
    skills: 'Skills',
    experience: 'Work experience',
    present: 'Present',
    startYearUnknown: 'Start year not stated',
    datesUnknown: 'Dates not stated',
    education: 'Education',
    profileUnavailable: 'Structured candidate profile is not available for this application yet. Review the resume manually.',
    fitRating: 'Advisory fit rating',
    criteriaHeading: 'Job criteria alignment',
    criterionTypes: { required: 'Required', preferred: 'Preferred' },
    criterionResults: { met: 'Met', partially_met: 'Partially met', not_met: 'Not met', unknown: 'Unknown' },
    evidence: 'Evidence',
    noGaps: 'No qualification gaps highlighted.',
    traceability: 'Assessment traceability',
    runId: 'Run ID',
    modelVersion: 'Model',
    promptVersion: 'Prompt',
    schemaVersion: 'Schema',
    anomalyCode: 'Diagnostic code',
    workflowHeading: 'Human pipeline decision',
    workflowRevision: 'Workflow revision',
    targetStage: 'Next pipeline stage',
    transitionReason: 'Decision rationale (optional)',
    transitionReasonHint: 'Stored in the private human decision record; never sent to candidates or AI.',
    recordTransition: 'Record stage transition',
    terminalStage: 'This application is in a terminal stage; no further transitions are allowed.',
    transitionSaved: 'Pipeline stage updated.',
    transitionDenied: 'You are not authorized to transition this application (hiring managers must be assigned to this job).',
    transitionConflict: 'Application state or revision changed concurrently. Reload candidate details before starting a new transition.',
    transitionUnavailable: 'Transition could not be confirmed. Retry to replay the identical operation safely.',
    reloadCandidate: 'Reload candidate details',
    retryReopen: 'Retry unconfirmed reopening',
    retryTransition: 'Retry unconfirmed transition',
    interviewerHeading: 'Interviewer assignments',
    manageInterviewers: 'Manage interviewers',
    interviewerIdsLabel: 'Assigned interviewer user IDs (24-character hex, comma-separated)',
    interviewerIdsHint: 'Leave empty and save to revoke all interviewer assignments for this application.',
    interviewerIdsInvalid: 'Enter valid 24-character hex interviewer user IDs without duplicates.',
    saveInterviewers: 'Save interviewers',
    interviewersSaved: 'Interviewer assignments updated.',
    interviewersConflict: 'Interviewer assignment or revision changed concurrently. Reload before saving again.',
    interviewersUnavailable: 'Interviewer assignment could not be saved. Retry to replay the same operation.',
    interviewersRefreshFailed: 'Assignment saved, but the current list could not be loaded. Retry before editing.',
    scorecardsHeading: 'Interview scorecards',
    loadScorecards: 'Load interview scorecards',
    noScorecards: 'No submitted interview scorecards yet.',
    versionLabel: 'Version',
    submittedTime: 'Submitted',
    legacyBadge: 'Legacy read-only',
    readOnlyBadge: 'Submitted (immutable)',
    draftBadge: 'Draft',
    reopenScorecard: 'Reopen scorecard',
    scorecardReopened: 'Scorecard reopened as a new editable draft version for the assigned interviewer.',
    scorecardConflict: 'Scorecard state or revision changed concurrently. Reload scorecards before trying again.',
    scorecardUnavailable: 'Scorecard action could not be completed. Retry to replay the same operation.',
    technicalScore: 'Technical score',
    communicationScore: 'Communication score',
    writtenFeedback: 'Written feedback',
  },
  tr: {
    loading: 'Başvurular yükleniyor…',
    denied: 'Aday başvurularını görüntüleme yetkin yok.',
    missing: 'Başvuru bulunamadı.',
    conflict: 'Başvuru durumu veya revizyonu eşzamanlı olarak değişti. Tekrar denemeden önce aday detaylarını yenile.',
    invalid: 'Sunucu bu iş akışı isteğini reddetti. Alanları kontrol edip tekrar dene.',
    unavailable: 'Başvurular şu anda yüklenemedi.',
    loadingMore: 'Daha fazla başvuru yükleniyor…',
    continuationUnavailable: 'Bazı başvurular yüklenemedi.',
    assessmentLoading: 'Değerlendirme yükleniyor…',
    assessmentUnavailable: 'Değerlendirme yüklenemedi.',
    assessmentMissing: 'Değerlendirme bulunamadı.',
    assessmentDenied: 'Bu değerlendirmeyi görüntüleme yetkin yok.',
    assessmentRetry: 'Değerlendirmeyi yeniden dene',
    latestAnalysis: 'En son analiz',
    publishedAssessment: 'Son yayımlanan değerlendirme',
    publishedNone: 'Yayımlanmış değerlendirme bulunmuyor.',
    publishedUnavailable: 'Yayımlanan değerlendirme doğrulanamadı.',
    resumeVersion: 'Özgeçmiş girdisi',
    criteriaVersion: 'İş kriterleri girdisi',
    inputCurrent: 'Güncel girdi sürümü',
    inputOlder: 'Eski girdi sürümü',
    inputUnknown: 'Girdi sürümü kaydedilmemiş veya güncel sürüm kullanılamıyor.',
    refresh: 'Başvuruları yenile',
    clearFilters: 'Filtreleri temizle',
    liveNotice: 'API bağlantı modu. Aday profilleri ve yapay zeka destekli değerlendirmeler kurumunun backend sisteminden yüklenir.',
    email: 'E-posta',
    phone: 'Telefon',
    notProvided: 'Belirtilmedi',
    totalExperience: 'Toplam deneyim',
    years: 'yıl',
    skills: 'Yetenekler',
    experience: 'İş deneyimi',
    present: 'Devam ediyor',
    startYearUnknown: 'Başlangıç yılı belirtilmemiş',
    datesUnknown: 'Tarih belirtilmemiş',
    education: 'Eğitim',
    profileUnavailable: 'Bu başvuru için yapılandırılmış aday profili henüz mevcut değil. Özgeçmişi manuel olarak incele.',
    fitRating: 'Danışma amaçlı uyum puanı',
    criteriaHeading: 'İlan kriterleri uyumu',
    criterionTypes: { required: 'Zorunlu', preferred: 'Tercih edilen' },
    criterionResults: { met: 'Karşılandı', partially_met: 'Kısmen karşılandı', not_met: 'Karşılanmadı', unknown: 'Bilinmiyor' },
    evidence: 'Kanıt',
    noGaps: 'Vurgulanan nitelik eksiği yok.',
    traceability: 'Değerlendirme izlenebilirliği',
    runId: 'Çalıştırma ID',
    modelVersion: 'Model',
    promptVersion: 'Prompt',
    schemaVersion: 'Şema',
    anomalyCode: 'Tanı kodu',
    workflowHeading: 'İnsan işe alım aşaması kararı',
    workflowRevision: 'İş akışı revizyonu',
    targetStage: 'Sonraki aşama',
    transitionReason: 'Karar gerekçesi (isteğe bağlı)',
    transitionReasonHint: 'Yalnızca özel insan karar kaydında saklanır; adaylara veya yapay zekaya gönderilmez.',
    recordTransition: 'Aşama geçişini kaydet',
    terminalStage: 'Bu başvuru son aşamadadır; başka aşama geçişine izin verilmez.',
    transitionSaved: 'İşe alım aşaması güncellendi.',
    transitionDenied: 'Bu başvurunun aşamasını değiştirme yetkin yok (işe alım yöneticileri ilgili ilana atanmış olmalıdır).',
    transitionConflict: 'Başvuru durumu veya revizyonu eşzamanlı değişti. Yeni işlem başlatmadan önce aday detaylarını yenile.',
    transitionUnavailable: 'Geçiş doğrulanamadı. Aynı işlemi güvenle tekrar göndermek için yeniden dene.',
    reloadCandidate: 'Aday detaylarını yenile',
    retryReopen: 'Doğrulanmamış yeniden açmayı dene',
    retryTransition: 'Doğrulanmamış aşama geçişini dene',
    interviewerHeading: 'Görüşmeci atamaları',
    manageInterviewers: 'Görüşmecileri yönet',
    interviewerIdsLabel: 'Atanmış görüşmeci kullanıcı ID’leri (24 karakter hex, virgülle ayrılmış)',
    interviewerIdsHint: 'Bu başvurudaki tüm görüşmeci atamalarını kaldırmak için boş bırakıp kaydet.',
    interviewerIdsInvalid: 'Tekrarsız ve geçerli 24 karakterlik hex görüşmeci kullanıcı ID’leri gir.',
    saveInterviewers: 'Görüşmecileri kaydet',
    interviewersSaved: 'Görüşmeci atamaları güncellendi.',
    interviewersConflict: 'Görüşmeci ataması veya revizyon eşzamanlı değişti. Tekrar kaydetmeden önce yenile.',
    interviewersUnavailable: 'Görüşmeci ataması kaydedilemedi. Aynı işlemi tekrar denemek için yeniden gönder.',
    interviewersRefreshFailed: 'Atama kaydedildi ancak güncel liste yüklenemedi. Düzenlemeden önce tekrar dene.',
    scorecardsHeading: 'Görüşme değerlendirmeleri (Scorecard)',
    loadScorecards: 'Görüşme değerlendirmelerini yükle',
    noScorecards: 'Henüz gönderilmiş görüşme değerlendirmesi yok.',
    versionLabel: 'Sürüm',
    submittedTime: 'Gönderim zamanı',
    legacyBadge: 'Eski sürüm (salt okunur)',
    readOnlyBadge: 'Gönderildi (değiştirilemez)',
    draftBadge: 'Taslak',
    reopenScorecard: 'Değerlendirmeyi yeniden aç',
    scorecardReopened: 'Değerlendirme atanmış görüşmeci için yeni düzenlenebilir taslak sürümü olarak açıldı.',
    scorecardConflict: 'Değerlendirme durumu veya revizyonu eşzamanlı değişti. Tekrar denemeden önce yenile.',
    scorecardUnavailable: 'Değerlendirme işlemi tamamlanamadı. Aynı işlemi tekrar denemek için yeniden gönder.',
    technicalScore: 'Teknik puan',
    communicationScore: 'İletişim puanı',
    writtenFeedback: 'Yazılı geri bildirim',
  },
};

async function loadJobLookup(signal: AbortSignal): Promise<Record<string, Job> | null> {
  try {
    const items = await listRequisitions(signal);
    return Object.fromEntries(items.map(job => [job.id, job]));
  } catch (reason) {
    return reason instanceof RequisitionError && reason.kind === 'denied' ? {} : null;
  }
}

function formatReceivedDate(iso: string, language: 'en' | 'tr', includeTime = false) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat(language, {
    dateStyle: 'medium', timeStyle: includeTime ? 'short' : undefined, timeZone: 'UTC',
  }).format(date);
}

function processingTone(status: ProcessingStatus): 'neutral' | 'success' | 'warning' {
  if (status === 'completed') return 'success';
  if (status === 'failed' || status === 'uncertain') return 'warning';
  return 'neutral';
}

function criterionTone(result: CriterionResult['result']): 'neutral' | 'success' | 'warning' {
  if (result === 'met') return 'success';
  if (result === 'not_met' || result === 'partially_met') return 'warning';
  return 'neutral';
}

export function LiveApplications() {
  const session = useAuth(state => state.session);
  const language = useLanguage(state => state.language);
  const copy = liveApplicationCopy[language];
  const allowed = !!session && !session.demo && !!session.token && session.expiresAt > Date.now() && canViewRecruitment(session.user);
  return allowed ? <LiveApplicationsContent key={`${session.token}:${session.user.roles.join(',')}`}/> : <StatePanel kind="denied" message={copy.denied}/>;
}

function LiveApplicationsContent() {
  const language = useLanguage(state => state.language);
  const copy = liveApplicationCopy[language];
  const staff = staffCopy[language];
  const persona = personaCopy[language];
  const [items, setItems] = useState<StaffApplication[]>([]);
  const [jobsById, setJobsById] = useState<Record<string, Job>>({});
  const [knownJobIds, setKnownJobIds] = useState<string[]>([]);
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');
  const [errorKind, setErrorKind] = useState<StaffApplicationError['kind'] | null>(null);
  const [jobId, setJobId] = useState('');
  const [stage, setStage] = useState('');
  const [revision, setRevision] = useState(0);
  const [jobLookupRevision, setJobLookupRevision] = useState(0);
  const pagination = useRef<{ cursor: string | null; seen: Set<string> }>({ cursor: null, seen: new Set() });

  useEffect(() => {
    const controller = new AbortController();
    void loadJobLookup(controller.signal).then(jobMap => {
      if (!controller.signal.aborted && jobMap) setJobsById(jobMap);
    });
    return () => controller.abort();
  }, [jobLookupRevision]);

  useEffect(() => {
    const controller = new AbortController();
    const progress = pagination.current;
    const isCurrent = () => !controller.signal.aborted && pagination.current === progress;
    const filters = {
      ...(jobId ? { job_id: jobId } : {}),
      ...(stage ? { state: stage as PipelineState } : {}),
    };

    async function loadPages() {
      do {
        const { items: pageItems, nextCursor } = await getStaffApplicationPage(controller.signal, filters, progress.cursor);
        if (!isCurrent()) return;
        if (nextCursor !== null) {
          if (progress.seen.has(nextCursor)) throw new StaffApplicationError('unavailable');
          progress.seen.add(nextCursor);
        }
        progress.cursor = nextCursor;
        setItems(previous => [...previous, ...pageItems]);
        setKnownJobIds(previous => Array.from(new Set([...previous, ...pageItems.map(item => item.job_id)])));
      } while (progress.cursor !== null);
      setStatus('ready');
    }

    void loadPages().catch(reason => {
      if (!isCurrent()) return;
      const kind = reason instanceof StaffApplicationError ? reason.kind : 'unavailable';
      if (kind === 'denied') setItems([]);
      setErrorKind(kind);
      setStatus('error');
    });
    return () => controller.abort();
  }, [revision, jobId, stage]);

  function retry() {
    setStatus('loading');
    setErrorKind(null);
    setRevision(value => value + 1);
  }

  function restartList() {
    pagination.current = { cursor: null, seen: new Set() };
    setItems([]);
    retry();
  }

  function refresh() {
    setJobLookupRevision(value => value + 1);
    restartList();
  }

  function updateJobId(nextJobId: string) {
    setJobId(nextJobId);
    restartList();
  }

  function updateStage(nextStage: string) {
    setStage(nextStage);
    restartList();
  }

  function clearFilters() {
    setJobId('');
    setStage('');
    restartList();
  }

  const denied = errorKind === 'denied';
  const distinctJobIds = Array.from(
    new Set([...Object.keys(jobsById), ...knownJobIds]),
  );

  return (
    <>
      <div className="section-heading">
        <h1>{staff.applications}</h1>
        {!denied && (
          <Button secondary disabled={status === 'loading'} onClick={refresh}>
            {copy.refresh}
          </Button>
        )}
      </div>
      <Notice>{copy.liveNotice}</Notice>
      {!denied && (
        <div className="staff-filters">
          <label>
            {staff.role}
            <select value={jobId} onChange={event => updateJobId(event.target.value)}>
              <option value="">{staff.allRoles}</option>
              {distinctJobIds.map(id => (
                <option key={id} value={id}>
                  {jobsById[id]?.title || id}
                </option>
              ))}
            </select>
          </label>
          <label>
            {staff.stage}
            <select value={stage} onChange={event => updateStage(event.target.value)}>
              <option value="">{staff.allStages}</option>
              {(Object.keys(staff.states) as PipelineState[]).map(value => (
                <option key={value} value={value}>
                  {staff.states[value]}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
      {status === 'loading' && <StatePanel kind="loading" message={items.length ? copy.loadingMore : copy.loading}/>}
      {status === 'error' && errorKind && (
        <StatePanel kind={denied ? 'denied' : 'error'} message={items.length && errorKind === 'unavailable' ? copy.continuationUnavailable : copy[errorKind]}>
          {!denied && <Button onClick={retry}>{persona.retry}</Button>}
        </StatePanel>
      )}
      {!denied && (items.length > 0 || status === 'ready') && (
        <>
          {items.length > 0 ? (
            <DataTable caption={staff.applications}>
              <thead>
                <tr>
                  <th scope="col">{staff.candidate}</th>
                  <th scope="col">{staff.role}</th>
                  <th scope="col">{staff.stage}</th>
                  <th scope="col">{staff.received}</th>
                  <th scope="col">{persona.state}</th>
                  <th scope="col">{persona.reviewCandidate}</th>
                </tr>
              </thead>
              <tbody>
                {items.map(item => {
                  const processing: ProcessingStatus = item.processing_status || 'pending';
                  return (
                    <tr key={item.id}>
                      <td>
                        <div>{item.candidate.full_name}</div>
                        <small className="muted">{item.candidate.email}</small>
                      </td>
                      <td>{jobsById[item.job_id]?.title || item.job_id}</td>
                      <td>
                        <StatusBadge>{staff.states[item.state]}</StatusBadge>
                      </td>
                      <td>{formatReceivedDate(item.created_at, language)}</td>
                      <td>
                        <StatusBadge tone={processingTone(processing)}>
                          {persona.processingStates[processing]}
                        </StatusBadge>
                        {item.processing_anomaly_code && (
                          <small className="muted"> ({item.processing_anomaly_code})</small>
                        )}
                      </td>
                      <td>
                        <Link
                          className="role-link"
                          to={`/staff/applications/${item.id}`}
                          aria-label={`${persona.reviewCandidate}: ${item.candidate.full_name}`}
                        >
                          {persona.reviewCandidate}
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </DataTable>
          ) : (
            <StatePanel kind="empty" message={staff.empty}>
              {(jobId || stage) && (
                <Button secondary onClick={clearFilters}>
                  {copy.clearFilters}
                </Button>
              )}
            </StatePanel>
          )}
        </>
      )}
    </>
  );
}

export function LiveCandidateDetail() {
  const { id = '' } = useParams();
  const session = useAuth(state => state.session);
  const language = useLanguage(state => state.language);
  const copy = liveApplicationCopy[language];
  const allowed = !!session && !session.demo && !!session.token && session.expiresAt > Date.now() && canViewRecruitment(session.user);
  return allowed ? (
    <LiveCandidateDetailContent key={`${session.token}:${session.user.roles.join(',')}:${id}`} id={id}/>
  ) : (
    <StatePanel kind="denied" message={copy.denied}/>
  );
}

type ReopenedCardEntry = { interviewerId: string; version: number };
const sessionReopenedCards = new WeakMap<object, Map<string, Record<string, ReopenedCardEntry>>>();
const fallbackReopenedCards = new Map<string, Record<string, ReopenedCardEntry>>();

function getReopenedCardsForApplication(
  session: object | null,
  applicationId: string,
): Record<string, ReopenedCardEntry> {
  if (!session) {
    return fallbackReopenedCards.get(applicationId) ?? {};
  }
  const byApp = sessionReopenedCards.get(session);
  return byApp?.get(applicationId) ?? {};
}

function setReopenedCardsForApplication(
  session: object | null,
  applicationId: string,
  entries: Record<string, ReopenedCardEntry>,
): void {
  if (!session) {
    fallbackReopenedCards.set(applicationId, entries);
    return;
  }
  let byApp = sessionReopenedCards.get(session);
  if (!byApp) {
    byApp = new Map<string, Record<string, ReopenedCardEntry>>();
    sessionReopenedCards.set(session, byApp);
  }
  byApp.set(applicationId, entries);
}

type DetailResult =
  | { id: string; status: 'ready'; application: StaffApplication }
  | { id: string; status: 'error'; errorKind: StaffApplicationError['kind'] };

function LiveCandidateDetailContent({ id }: { id: string }) {
  const session = useAuth(state => state.session);
  const language = useLanguage(state => state.language);
  const copy = liveApplicationCopy[language];
  const persona = personaCopy[language];
  const staff = staffCopy[language];
  const criteriaLabels = scorecardCriteriaLabels[language];
  const [result, setResult] = useState<DetailResult | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [jobsById, setJobsById] = useState<Record<string, Job>>({});

  // Transition state (#93)
  const [targetStage, setTargetStage] = useState<PipelineState | ''>('');
  const [reason, setReason] = useState('');
  const [transitionBusy, setTransitionBusy] = useState(false);
  const [transitionNeedsRefresh, setTransitionNeedsRefresh] = useState(false);
  const [transitionNotice, setTransitionNotice] = useState<string | null>(null);
  const [transitionError, setTransitionError] = useState<string | null>(null);
  const transitionOp = useRef<{
    payload: {
      operation_id: string;
      expected_revision: number;
      expected_state: PipelineState;
      target_state: PipelineState;
      reason?: string;
    };
    attempted: boolean;
  } | null>(null);
  const pendingTransitionReconcile = useRef<StaffApplication | null>(null);

  // Interviewer assignment state (#93)
  const [interviewersOpen, setInterviewersOpen] = useState(false);
  const [interviewerInput, setInterviewerInput] = useState('');
  const [interviewerBusy, setInterviewerBusy] = useState(false);
  const [interviewerNotice, setInterviewerNotice] = useState<string | null>(null);
  const [interviewerError, setInterviewerError] = useState<string | null>(null);
  const interviewerRevision = useRef<number | null>(null);
  const interviewerOp = useRef<Parameters<typeof assignApplicationInterviewers>[1] | 'refresh' | null>(null);

  // Scorecards review & reopen state (#94)
  const [scorecardsOpen, setScorecardsOpen] = useState(false);
  const [scorecards, setScorecards] = useState<ScorecardRecord[]>([]);
  const [scorecardBusy, setScorecardBusy] = useState(false);
  const [scorecardNotice, setScorecardNotice] = useState<string | null>(null);
  const [scorecardError, setScorecardError] = useState<string | null>(null);
  const [reopenedCards, setReopenedCards] = useState<Record<string, ReopenedCardEntry>>(() =>
    getReopenedCardsForApplication(session, id),
  );
  const reopenedCardsRef = useRef<Record<string, ReopenedCardEntry>>(
    getReopenedCardsForApplication(session, id),
  );
  const reopenOp = useRef<{
    cardId: string;
    payload: {
      operation_id: string;
      expected_revision: number;
    };
  } | null>(null);
  const pendingReopenCardId = useRef<string | null>(null);

  const mountedRef = useRef(true);
  const transitionController = useRef<AbortController | null>(null);
  const interviewerController = useRef<AbortController | null>(null);
  const scorecardController = useRef<AbortController | null>(null);

  useEffect(() => {
    const persisted = getReopenedCardsForApplication(session, id);
    reopenedCardsRef.current = persisted;
    setReopenedCards(persisted);
  }, [id, session]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      transitionController.current?.abort();
      interviewerController.current?.abort();
      scorecardController.current?.abort();
    };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadJobLookup(controller.signal).then(jobMap => {
      if (!controller.signal.aborted && jobMap) setJobsById(jobMap);
    });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    getStaffApplication(id, controller.signal)
      .then(application => {
        if (!controller.signal.aborted) {
          setTargetStage(allowedTargetStates(application.state)[0] || '');
          setResult({ id, status: 'ready', application });
        }
      })
      .catch(err => {
        if (!controller.signal.aborted) {
          setResult({
            id,
            status: 'error',
            errorKind: err instanceof StaffApplicationError ? err.kind : 'unavailable',
          });
        }
      });
    return () => controller.abort();
  }, [id, attempt]);

  function reloadAll() {
    transitionController.current?.abort();
    transitionController.current = null;
    interviewerController.current?.abort();
    interviewerController.current = null;
    scorecardController.current?.abort();
    scorecardController.current = null;
    // Reads must not discard uncertain writes or confirmed receipts awaiting refresh.
    setTransitionNeedsRefresh(false);
    setTransitionBusy(false);
    setInterviewerBusy(false);
    setScorecardBusy(false);
    setTransitionError(null);
    setTransitionNotice(null);
    setInterviewerError(null);
    setScorecardError(null);
    setResult(null);
    setAttempt(value => value + 1);
  }

  const back = (
    <Link className="back" to="/staff/applications">
      ← {persona.backApplications}
    </Link>
  );

  if (!result || result.id !== id) {
    return (
      <>
        {back}
        <StatePanel kind="loading" message={persona.loading}/>
      </>
    );
  }

  if (result.status === 'error') {
    const kind = result.errorKind === 'denied' ? 'denied' : result.errorKind === 'missing' ? 'empty' : 'error';
    return (
      <>
        {back}
        <StatePanel kind={kind} message={copy[result.errorKind]}>
          {result.errorKind === 'unavailable' && (
            <Button onClick={reloadAll}>
              {persona.retry}
            </Button>
          )}
        </StatePanel>
      </>
    );
  }

  const { application } = result;
  const jobTitle = jobsById[application.job_id]?.title || application.job_id;

  const workflowRevision = application.workflow_revision ?? 0;
  const canTransition = application.can_transition === true;
  const isRecruiter = session?.user.roles.includes('recruiter');
  const nextStates = allowedTargetStates(application.state);
  const transitionPending = Boolean(transitionOp.current || pendingTransitionReconcile.current);

  function updateApplicationRevision(nextRevision: number, nextState?: PipelineState) {
    setResult(prev => {
      if (!prev || prev.status !== 'ready') return prev;
      return {
        ...prev,
        application: {
          ...prev.application,
          workflow_revision: Math.max(prev.application.workflow_revision ?? 0, nextRevision),
          ...(nextState ? { state: nextState } : {}),
        },
      };
    });
  }

  function applyTransitionResult(reconciled: StaffApplication) {
    pendingTransitionReconcile.current = null;
    setReason('');
    const updatedTargets = allowedTargetStates(reconciled.state);
    setTargetStage(updatedTargets[0] || '');
    setTransitionNotice(copy.transitionSaved);
    setResult(prev => (prev && prev.status === 'ready' ? {
      ...prev,
      application: { ...reconciled, can_transition: reconciled.can_transition ?? prev.application.can_transition },
    } : prev));
  }

  async function submitTransition() {
    const frozenOp = transitionOp.current?.attempted ? transitionOp.current : null;
    if ((!targetStage && !pendingTransitionReconcile.current && !frozenOp) || transitionBusy || transitionNeedsRefresh) return;
    transitionController.current?.abort();
    const controller = new AbortController();
    transitionController.current = controller;
    setTransitionBusy(true);
    setTransitionError(null);
    setTransitionNotice(null);

    try {
      const pendingSnapshot = pendingTransitionReconcile.current;
      if (pendingSnapshot) {
        const latest = await getStaffApplication(application.id, controller.signal);
        if (!mountedRef.current || transitionController.current !== controller) return;
        const reconciled =
          latest.state !== application.state ||
          (latest.workflow_revision ?? 0) >= (pendingSnapshot.workflow_revision ?? 0)
            ? latest
            : pendingSnapshot;
        applyTransitionResult(reconciled);
        return;
      }

      if (!frozenOp && !targetStage) return;
      const isReplay = !!frozenOp;
      let payload: {
        operation_id: string;
        expected_revision: number;
        expected_state: PipelineState;
        target_state: PipelineState;
        reason?: string;
      };
      if (frozenOp) {
        payload = frozenOp.payload;
      } else {
        const trimmedReason = reason.trim();
        payload = {
          operation_id: newOperationId(),
          expected_revision: workflowRevision,
          expected_state: application.state,
          target_state: targetStage as PipelineState,
          ...(trimmedReason ? { reason: trimmedReason } : {}),
        };
        transitionOp.current = { payload, attempted: true };
      }

      const updated = await transitionApplication(
        application.id,
        payload,
        controller.signal,
      );
      if (!mountedRef.current || transitionController.current !== controller) return;

      transitionOp.current = null;
      if (isReplay) {
        pendingTransitionReconcile.current = updated;
        const latest = await getStaffApplication(application.id, controller.signal);
        if (!mountedRef.current || transitionController.current !== controller) return;
        const reconciled =
          latest.state !== payload.expected_state ||
          (latest.workflow_revision ?? 0) >= (updated.workflow_revision ?? 0)
            ? latest
            : updated;
        applyTransitionResult(reconciled);
      } else {
        applyTransitionResult(updated);
      }
    } catch (err) {
      if (!mountedRef.current || transitionController.current !== controller) return;
      if (err instanceof StaffApplicationError && err.kind === 'conflict') {
        transitionOp.current = null;
        pendingTransitionReconcile.current = null;
        setTransitionNeedsRefresh(true);
        setTransitionError(copy.transitionConflict);
      } else if (err instanceof StaffApplicationError && (err.kind === 'denied' || err.kind === 'missing')) {
        transitionOp.current = null;
        pendingTransitionReconcile.current = null;
        setTransitionNeedsRefresh(true);
        setTransitionError(copy.transitionDenied);
      } else if (err instanceof StaffApplicationError && err.kind === 'invalid') {
        transitionOp.current = null;
        pendingTransitionReconcile.current = null;
        setTransitionNeedsRefresh(true);
        setTransitionError(copy.invalid);
      } else {
        setTransitionError(copy.transitionUnavailable);
      }
    } finally {
      if (mountedRef.current && transitionController.current === controller) {
        setTransitionBusy(false);
      }
    }
  }

  async function loadInterviewers() {
    if (interviewerBusy || interviewerOp.current) return;
    interviewerController.current?.abort();
    const controller = new AbortController();
    interviewerController.current = controller;
    setInterviewerBusy(true);
    setInterviewerError(null);
    setInterviewerNotice(null);
    try {
      const data = await getApplicationInterviewers(application.id, controller.signal);
      if (!mountedRef.current || interviewerController.current !== controller) return;
      interviewerRevision.current = data.workflow_revision;
      updateApplicationRevision(data.workflow_revision);
      setInterviewerInput(data.interviewer_ids.join(', '));
      interviewerOp.current = null;
      setInterviewersOpen(true);
    } catch {
      if (!mountedRef.current || interviewerController.current !== controller) return;
      setInterviewerError(copy.interviewersUnavailable);
      setInterviewersOpen(true);
    } finally {
      if (mountedRef.current && interviewerController.current === controller) {
        setInterviewerBusy(false);
      }
    }
  }

  async function saveInterviewers() {
    if (interviewerBusy || interviewerRevision.current === null) return;
    const parsed = parseMemberIds(interviewerInput);
    if (!parsed) {
      setInterviewerError(copy.interviewerIdsInvalid);
      return;
    }
    interviewerController.current?.abort();
    const controller = new AbortController();
    interviewerController.current = controller;
    setInterviewerBusy(true);
    setInterviewerError(null);
    setInterviewerNotice(null);
    const pending = interviewerOp.current;
    try {
      let updated;
      if (pending !== 'refresh') {
        const payload = pending ?? {
          operation_id: newOperationId(),
          expected_revision: interviewerRevision.current,
          interviewer_ids: parsed,
        };
        interviewerOp.current = payload;
        updated = await assignApplicationInterviewers(application.id, payload, controller.signal);
        if (!mountedRef.current || interviewerController.current !== controller) return;
      }
      if (pending !== null) {
        interviewerOp.current = 'refresh';
        updated = await getApplicationInterviewers(application.id, controller.signal);
      }
      if (!mountedRef.current || interviewerController.current !== controller) return;
      if (!updated) return;
      interviewerOp.current = null;
      interviewerRevision.current = updated.workflow_revision;
      updateApplicationRevision(updated.workflow_revision);
      setInterviewerInput(updated.interviewer_ids.join(', '));
      setInterviewerNotice(copy.interviewersSaved);
    } catch (err) {
      if (!mountedRef.current || interviewerController.current !== controller) return;
      if (interviewerOp.current === 'refresh') {
        setInterviewerError(copy.interviewersRefreshFailed);
      } else if (err instanceof StaffApplicationError && err.kind === 'conflict') {
        interviewerOp.current = null;
        interviewerRevision.current = null;
        setInterviewerError(copy.interviewersConflict);
      } else if (err instanceof StaffApplicationError && err.kind === 'invalid') {
        interviewerOp.current = null;
        setInterviewerError(copy.interviewerIdsInvalid);
      } else if (err instanceof StaffApplicationError && (err.kind === 'denied' || err.kind === 'missing')) {
        interviewerOp.current = null;
        interviewerRevision.current = null;
        setInterviewerError(copy[err.kind]);
      } else {
        setInterviewerError(copy.interviewersUnavailable);
      }
    } finally {
      if (mountedRef.current && interviewerController.current === controller) {
        setInterviewerBusy(false);
      }
    }
  }

  async function loadScorecards() {
    if (scorecardBusy) return;
    scorecardController.current?.abort();
    const controller = new AbortController();
    scorecardController.current = controller;
    setScorecardBusy(true);
    setScorecardError(null);
    try {
      const [currentApplication, data] = await Promise.all([
        getStaffApplication(application.id, controller.signal),
        listApplicationScorecards(application.id, controller.signal),
      ]);
      if (!mountedRef.current || scorecardController.current !== controller) return;
      setResult({ id, status: 'ready', application: currentApplication });
      updateApplicationRevision(data.workflow_revision);
      setScorecards(data.items);
      setScorecardsOpen(true);
      if (pendingReopenCardId.current !== null) {
        pendingReopenCardId.current = null;
        setScorecardNotice(copy.scorecardReopened);
      }
    } catch {
      if (!mountedRef.current || scorecardController.current !== controller) return;
      setScorecardError(copy.scorecardUnavailable);
      setScorecardsOpen(true);
    } finally {
      if (mountedRef.current && scorecardController.current === controller) {
        setScorecardBusy(false);
      }
    }
  }

  async function handleReopenScorecard(cardId: string) {
    if (scorecardBusy || (reopenOp.current && reopenOp.current.cardId !== cardId) ||
        (pendingReopenCardId.current && pendingReopenCardId.current !== cardId)) return;
    scorecardController.current?.abort();
    const controller = new AbortController();
    scorecardController.current = controller;
    setScorecardBusy(true);
    setScorecardError(null);
    setScorecardNotice(null);
    const payload =
      reopenOp.current?.cardId === cardId
        ? reopenOp.current.payload
        : { operation_id: newOperationId(), expected_revision: workflowRevision };
    if (pendingReopenCardId.current !== cardId) {
      reopenOp.current = { cardId, payload };
    }
    try {
      if (pendingReopenCardId.current !== cardId) {
        const receipt = await reopenScorecard(
          application.id,
          cardId,
          payload,
          controller.signal,
        );
        if (!mountedRef.current || scorecardController.current !== controller) return;
        reopenOp.current = null;
        pendingReopenCardId.current = cardId;
        const persisted = getReopenedCardsForApplication(session, application.id);
        const supersededId = receipt.previous_version_id || cardId;
        const nextReopened = {
          ...persisted,
          ...reopenedCardsRef.current,
          [cardId]: { interviewerId: receipt.interviewer_id, version: receipt.version },
          [supersededId]: { interviewerId: receipt.interviewer_id, version: receipt.version },
        };
        reopenedCardsRef.current = nextReopened;
        setReopenedCards(nextReopened);
        setReopenedCardsForApplication(session, application.id, nextReopened);
        updateApplicationRevision(receipt.workflow_revision);
      }

      const refreshed = await listApplicationScorecards(application.id, controller.signal);
      if (!mountedRef.current || scorecardController.current !== controller) return;
      pendingReopenCardId.current = null;
      updateApplicationRevision(refreshed.workflow_revision);
      setScorecards(refreshed.items);
      setScorecardsOpen(true);
      setScorecardNotice(copy.scorecardReopened);
    } catch (err) {
      if (!mountedRef.current || scorecardController.current !== controller) return;
      if (err instanceof StaffApplicationError && ['conflict', 'denied', 'missing', 'invalid'].includes(err.kind)) {
        setScorecards(cards => cards.map(card => ({ ...card, can_reopen: false })));
        reopenOp.current = null;
        pendingReopenCardId.current = null;
        setScorecardError(copy.scorecardConflict);
      } else {
        setScorecardError(copy.scorecardUnavailable);
      }
    } finally {
      if (mountedRef.current && scorecardController.current === controller) {
        setScorecardBusy(false);
      }
    }
  }

  function isLatestCardForInterviewer(card: ScorecardRecord) {
    if (card.can_reopen !== true || card.superseded === true) {
      return false;
    }
    const persisted = getReopenedCardsForApplication(session, application.id);
    const knownReopened = { ...persisted, ...reopenedCardsRef.current, ...reopenedCards };
    if (knownReopened[card.id]) {
      return false;
    }
    const cardVersion = card.format === 'versioned' ? card.version : 0;
    const supersededInList = scorecards.some(
      other =>
        other.id !== card.id &&
        other.interviewer_id === card.interviewer_id &&
        (other.format === 'versioned' ? other.version : 0) > cardVersion,
    );
    if (supersededInList) return false;
    return !Object.values(knownReopened).some(
      entry => entry.interviewerId === card.interviewer_id && entry.version > cardVersion,
    );
  }

  return (
    <>
      {back}
      <PageHeading title={application.candidate.full_name} description={`${jobTitle} · ${application.id}`}>
        <StatusBadge>{staff.states[application.state]}</StatusBadge>
      </PageHeading>
      <div className="detail-grid">
        <div className="panel-stack">
          <LiveCandidateAssessment id={application.id}/>
          <Panel>
            <div className="section-heading">
              <h2>{copy.scorecardsHeading}</h2>
              <Button secondary disabled={scorecardBusy} onClick={loadScorecards}>
                {copy.loadScorecards}
              </Button>
            </div>
            {scorecardNotice && <Notice role="status">{scorecardNotice}</Notice>}
            {scorecardError && <p role="alert" className="field-error">{scorecardError}</p>}
            {reopenOp.current && (
              <Button secondary disabled={scorecardBusy} onClick={() => handleReopenScorecard(reopenOp.current!.cardId)}>
                {copy.retryReopen}
              </Button>
            )}
            {scorecardsOpen && (
              scorecards.length > 0 ? (
                <div className="panel-stack">
                  {scorecards.map(card => (
                    <div key={card.id} className="scorecard-item">
                      <div className="badge-row">
                        <StatusBadge>
                          {persona.interviewer}: {card.interviewer_id}
                        </StatusBadge>
                        {card.format === 'legacy' ? (
                          <StatusBadge tone="warning">{copy.legacyBadge}</StatusBadge>
                        ) : (
                          <>
                            <StatusBadge>
                              {copy.versionLabel} {card.version}
                            </StatusBadge>
                            <StatusBadge tone={card.status === 'submitted' ? 'success' : 'neutral'}>
                              {card.status === 'submitted' ? copy.readOnlyBadge : copy.draftBadge}
                            </StatusBadge>
                          </>
                        )}
                      </div>
                      {card.format === 'versioned' && card.status === 'submitted' && card.submitted_at && (
                        <p><strong>{copy.submittedTime}:</strong>{' '}
                          <time dateTime={card.submitted_at}>{formatReceivedDate(card.submitted_at, language, true)}</time>
                        </p>
                      )}
                      {card.format === 'legacy' ? (
                        <div>
                          <p>
                            <strong>{copy.technicalScore}:</strong> {card.technical_score}/5 ·{' '}
                            <strong>{copy.communicationScore}:</strong> {card.communication_score}/5
                          </p>
                          <p>
                            <strong>{copy.writtenFeedback}:</strong> {card.feedback}
                          </p>
                        </div>
                      ) : (
                        <ul>
                          {SCORECARD_CRITERIA.map(key => {
                            const entry = card.criteria[key];
                            return (
                              <li key={key}>
                                <strong>{criteriaLabels[key]}:</strong>{' '}
                                {entry?.rating ? `${entry.rating}/5` : persona.pendingRating}
                                {entry?.justification ? ` — ${entry.justification}` : ''}
                              </li>
                            );
                          })}
                        </ul>
                      )}
                      {isRecruiter &&
                        application.state === 'Technical Interview' &&
                        (card.format === 'legacy' || card.status === 'submitted') &&
                        isLatestCardForInterviewer(card) && (
                          <Button
                            secondary
                            disabled={scorecardBusy || (!!reopenOp.current && reopenOp.current.cardId !== card.id) || (!!pendingReopenCardId.current && pendingReopenCardId.current !== card.id)}
                            onClick={() => handleReopenScorecard(card.id)}
                          >
                            {copy.reopenScorecard}
                          </Button>
                        )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="muted">{copy.noScorecards}</p>
              )
            )}
          </Panel>
        </div>
        <div className="panel-stack">
        <Panel>
          <h2>{persona.details}</h2>
          <dl className="review-details">
            <div>
              <dt>{copy.email}</dt>
              <dd>{application.candidate.email}</dd>
            </div>
            <div>
              <dt>{copy.phone}</dt>
              <dd>{application.candidate.phone || copy.notProvided}</dd>
            </div>
            <div>
              <dt>{persona.received}</dt>
              <dd>{formatReceivedDate(application.created_at, language)}</dd>
            </div>
            <div>
              <dt>{staff.stage}</dt>
              <dd>{staff.states[application.state]}</dd>
            </div>
            {application.processing_status && (
              <div>
                <dt>{persona.state}</dt>
                <dd>{persona.processingStates[application.processing_status]}</dd>
              </div>
            )}
            <div>
              <dt>{copy.workflowRevision}</dt>
              <dd>{workflowRevision}</dd>
            </div>
          </dl>
          <Notice>{persona.noDecisions}</Notice>
        </Panel>
          {canTransition && (
            <Panel>
              <h2>{copy.workflowHeading}</h2>
              {transitionPending && (
                <Button secondary disabled={transitionBusy || transitionNeedsRefresh} onClick={submitTransition}>
                  {copy.retryTransition}
                </Button>
              )}
              {transitionNotice && <Notice role="status">{transitionNotice}</Notice>}
              {transitionError && (
                <div>
                  <p role="alert" className="field-error">{transitionError}</p>
                  <Button secondary onClick={reloadAll}>{copy.reloadCandidate}</Button>
                </div>
              )}
              {nextStates.length > 0 ? (
                <div className="application-form">
                  <div className="form-field">
                    <label htmlFor="target-stage-select">{copy.targetStage}</label>
                    <select
                      id="target-stage-select"
                      value={targetStage}
                      disabled={transitionBusy || transitionPending || transitionNeedsRefresh}
                      onChange={event => {
                        setTargetStage(event.target.value as PipelineState);
                        transitionOp.current = null;
                      }}
                    >
                      {nextStates.map(stateOption => (
                        <option key={stateOption} value={stateOption}>
                          {staff.states[stateOption]}
                        </option>
                      ))}
                    </select>
                  </div>
                  <TextAreaField
                    id="transition-reason"
                    label={copy.transitionReason}
                    hint={copy.transitionReasonHint}
                    rows={3}
                    maxLength={2000}
                    disabled={transitionBusy || transitionPending || transitionNeedsRefresh}
                    value={reason}
                    onChange={event => {
                      setReason(event.target.value);
                      transitionOp.current = null;
                    }}
                  />
                  <Button disabled={transitionBusy || transitionNeedsRefresh || !targetStage} onClick={submitTransition}>
                    {copy.recordTransition}
                  </Button>
                </div>
              ) : (
                <p className="muted">{copy.terminalStage}</p>
              )}
            </Panel>
          )}

          {isRecruiter && application.state === 'Technical Interview' && (
            <Panel>
              <h2>{copy.interviewerHeading}</h2>
              {!interviewersOpen ? (
                <Button secondary disabled={interviewerBusy} onClick={loadInterviewers}>
                  {copy.manageInterviewers}
                </Button>
              ) : (
                <div className="application-form">
                  <TextField
                    id="interviewer-ids-input"
                    label={copy.interviewerIdsLabel}
                    hint={copy.interviewerIdsHint}
                    disabled={interviewerBusy || interviewerRevision.current === null || interviewerOp.current !== null}
                    value={interviewerInput}
                    onChange={event => setInterviewerInput(event.target.value)}
                  />
                  {interviewerNotice && <Notice role="status">{interviewerNotice}</Notice>}
                  {interviewerError && <p role="alert" className="field-error">{interviewerError}</p>}
                  <div className="form-actions">
                    <Button disabled={interviewerBusy || interviewerRevision.current === null} onClick={saveInterviewers}>
                      {interviewerOp.current === 'refresh' ? persona.retry : copy.saveInterviewers}
                    </Button>
                    {interviewerOp.current !== 'refresh' && <Button secondary disabled={interviewerBusy || interviewerOp.current !== null} onClick={loadInterviewers}>
                      {persona.retry}
                    </Button>}
                  </div>
                </div>
              )}
            </Panel>
          )}
        </div>
      </div>
    </>
  );
}

type AssessmentResult =
  | { assessment: StaffAssessment }
  | { error: StaffApplicationError['kind'] };

function LiveCandidateAssessment({ id }: { id: string }) {
  const language = useLanguage(state => state.language);
  const copy = liveApplicationCopy[language];
  const persona = personaCopy[language];
  const [result, setResult] = useState<AssessmentResult | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getApplicationAssessment(id, controller.signal)
      .then(assessment => {
        if (!controller.signal.aborted) setResult({ assessment });
      })
      .catch(reason => {
        if (!controller.signal.aborted) {
          setResult({ error: reason instanceof StaffApplicationError ? reason.kind : 'unavailable' });
        }
      });
    return () => controller.abort();
  }, [id, attempt]);

  if (!result || 'error' in result) {
    const error = result?.error;
    return (
      <Panel>
        <h2>{persona.assessment}</h2>
        {error === 'denied' ? (
          <StatePanel kind="denied" message={copy.assessmentDenied}/>
        ) : error === 'missing' ? (
          <StatePanel kind="empty" message={copy.assessmentMissing}/>
        ) : error === 'unavailable' ? (
          <StatePanel kind="error" message={copy.assessmentUnavailable}>
            <Button onClick={() => { setResult(null); setAttempt(value => value + 1); }}>{copy.assessmentRetry}</Button>
          </StatePanel>
        ) : (
          <StatePanel kind="loading" message={copy.assessmentLoading}/>
        )}
      </Panel>
    );
  }

  const { assessment } = result;
  const last = assessment.last_successful;
  if (!last) return <AssessmentDetails assessment={assessment} />;
  const run = assessment.latest_run;
  const provenanceLabel = (value: boolean | null) => value === null ? copy.inputUnknown : value ? copy.inputCurrent : copy.inputOlder;
  return (
    <div className="panel-stack">
      {(!run || last.state !== 'available' || !last.is_latest) && (
        <Panel>
          <h2>{copy.latestAnalysis}</h2>
          {run ? <>
            <StatusBadge tone={processingTone(run.processing_status)}>{persona.processingStates[run.processing_status]}</StatusBadge>
            <dl className="review-details"><div><dt>{copy.runId}</dt><dd>{run.run_id}</dd></div></dl>
            {['pending', 'processing', 'failed'].includes(run.processing_status) && <p>{persona[run.processing_status as 'pending' | 'processing' | 'failed']}</p>}
            {run.anomaly_code && <p>{copy.anomalyCode}: {run.anomaly_code}</p>}
          </> : <p>{persona.pending}</p>}
        </Panel>
      )}
      {last.state === 'available' ? <>
        <Panel>
          <h2>{copy.publishedAssessment}</h2>
          <p><time dateTime={last.result_date}>{last.result_date}</time></p>
          <dl className="review-details">
            <div><dt>{copy.resumeVersion}</dt><dd>{provenanceLabel(last.provenance.resume_version_is_current)}</dd></div>
            <div><dt>{copy.criteriaVersion}</dt><dd>{provenanceLabel(last.provenance.job_criteria_is_current)}</dd></div>
          </dl>
        </Panel>
        <AssessmentDetails assessment={last.assessment} />
      </> : <Panel>
        <StatePanel kind={last.state === 'none' ? 'empty' : 'error'} message={last.state === 'none' ? copy.publishedNone : copy.publishedUnavailable} />
        {last.state === 'unavailable' && <Button onClick={() => { setResult(null); setAttempt(value => value + 1); }}>{copy.assessmentRetry}</Button>}
      </Panel>}
    </div>
  );
}

function AssessmentDetails({ assessment }: { assessment: AssessmentBody }) {
  const language = useLanguage(state => state.language);
  const copy = liveApplicationCopy[language];
  const persona = personaCopy[language];
  const processing = assessment.processing_status;
  const profile = assessment.profile;
  const showFitRating = processing === 'completed' && typeof assessment.fit_rating === 'number';

  return (
    <div className="panel-stack">
      <Panel>
        <h2>{persona.profile}</h2>
        {profile ? (
          <div className="candidate-profile">
            <p>
              <strong>{copy.totalExperience}:</strong> {profile.total_experience_years} {copy.years}
            </p>
            {profile.skills.length > 0 && (
              <div>
                <h3>{copy.skills}</h3>
                <div className="badge-row">
                  {profile.skills.map(skill => (
                    <StatusBadge key={skill}>{skill}</StatusBadge>
                  ))}
                </div>
              </div>
            )}
            {profile.experience.length > 0 && (
              <div>
                <h3>{copy.experience}</h3>
                <ul>
                  {profile.experience.map((exp, index) => {
                    const period = exp.start_year == null && exp.end_year == null
                      ? copy.datesUnknown
                      : `${exp.start_year ?? copy.startYearUnknown}–${exp.end_year ?? copy.present}`;
                    return (
                      <li key={`${exp.title}-${exp.start_year}-${index}`}>
                        <strong>{exp.title}</strong> ({period})
                        {exp.skills_used.length > 0 && ` · ${exp.skills_used.join(', ')}`}
                      </li>
                    );
                  })}
                </ul>
              </div>
            )}
            {profile.education.length > 0 && (
              <div>
                <h3>{copy.education}</h3>
                <ul>
                  {profile.education.map((edu, index) => (
                    <li key={`${edu.degree_level}-${index}`}>
                      <strong>{edu.degree_level}</strong>
                      {edu.field_of_study ? ` — ${edu.field_of_study}` : ''}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <p className="muted">{copy.profileUnavailable}</p>
        )}
      </Panel>

      <Panel>
        <div className="section-heading">
          <h2>{persona.assessment}</h2>
          <StatusBadge tone="success">{persona.advisory}</StatusBadge>
        </div>
        <div className="badge-row">
          <StatusBadge tone={processingTone(processing)}>
            {persona.processingStates[processing]}
          </StatusBadge>
          {assessment.anomaly_code && (
            <StatusBadge tone="warning">
              {copy.anomalyCode}: {assessment.anomaly_code}
            </StatusBadge>
          )}
        </div>

        {showFitRating && (
          <div className="fit-rating-summary">
            <p>
              <strong>{copy.fitRating}:</strong> {assessment.fit_rating}/100
            </p>
            {assessment.rating_basis && <p className="muted">{assessment.rating_basis}</p>}
          </div>
        )}

        {processing !== 'completed' && (
          <StatePanel
            kind={processing === 'failed' ? 'error' : processing === 'uncertain' ? 'uncertain' : 'loading'}
            message={assessment.uncertainty || persona[processing]}
          />
        )}

        {processing === 'completed' && assessment.uncertainty && (
          <Notice>{assessment.uncertainty}</Notice>
        )}

        {assessment.criteria && assessment.criteria.length > 0 && (
          <div>
            <h3>{copy.criteriaHeading}</h3>
            <ul>
              {assessment.criteria.map(item => (
                <li key={`${item.type}:${item.criterion}`}>
                  <StatusBadge tone={criterionTone(item.result)}>
                    {copy.criterionResults[item.result]}
                  </StatusBadge>{' '}
                  <strong>{item.criterion}</strong> ({copy.criterionTypes[item.type]})
                  {item.evidence_refs.length > 0 && (
                    <span className="muted"> — {copy.evidence}: {item.evidence_refs.join(', ')}</span>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}

        {(processing === 'completed' || assessment.qualification_gaps.length > 0) && (
          <div>
            <h3>{persona.gaps}</h3>
            {assessment.qualification_gaps.length > 0 ? (
              <ul>
                {assessment.qualification_gaps.map(gap => (
                  <li key={gap}>{gap}</li>
                ))}
              </ul>
            ) : (
              <p className="muted">{copy.noGaps}</p>
            )}
          </div>
        )}

        <dl className="review-details">
          <div>
            <dt>{copy.runId}</dt>
            <dd>{assessment.run_id}</dd>
          </div>
          {assessment.model_version && (
            <div>
              <dt>{copy.modelVersion}</dt>
              <dd>{assessment.model_version}</dd>
            </div>
          )}
          {assessment.prompt_version && (
            <div>
              <dt>{copy.promptVersion}</dt>
              <dd>{assessment.prompt_version}</dd>
            </div>
          )}
          {assessment.schema_version && (
            <div>
              <dt>{copy.schemaVersion}</dt>
              <dd>{assessment.schema_version}</dd>
            </div>
          )}
        </dl>
      </Panel>
    </div>
  );
}
