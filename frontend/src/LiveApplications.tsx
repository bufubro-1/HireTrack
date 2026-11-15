import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { canViewRecruitment, useAuth } from './auth';
import {
  getApplicationAssessment,
  getStaffApplication,
  listStaffApplications,
  StaffApplicationError,
  type CriterionResult,
  type PipelineState,
  type ProcessingStatus,
  type StaffApplication,
  type StaffAssessment,
} from './applications';
import { useLanguage } from './i18n';
import { listJobs, type Job } from './jobs';
import { personaCopy } from './persona-copy';
import { listRequisitions } from './requisitions';
import { staffCopy } from './staff-copy';
import { Button, DataTable, Notice, PageHeading, Panel, StatePanel, StatusBadge } from './components/ui';

export const liveApplicationCopy = {
  en: {
    loading: 'Loading applications…',
    denied: 'You do not have permission to view candidate applications.',
    missing: 'Application not found.',
    unavailable: 'Applications could not be loaded right now.',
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
  },
  tr: {
    loading: 'Başvurular yükleniyor…',
    denied: 'Aday başvurularını görüntüleme yetkin yok.',
    missing: 'Başvuru bulunamadı.',
    unavailable: 'Başvurular şu anda yüklenemedi.',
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
  },
};

function canReadRequisitions(roles: string[]) {
  return roles.some(role => role === 'recruiter' || role === 'administrator');
}

async function loadJobLookup(roles: string[], signal: AbortSignal): Promise<Record<string, Job>> {
  try {
    const items = canReadRequisitions(roles) ? await listRequisitions(signal) : await listJobs(signal);
    return Object.fromEntries(items.map(job => [job.id, job]));
  } catch {
    return {};
  }
}

function formatReceivedDate(iso: string, language: 'en' | 'tr') {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat(language, { dateStyle: 'medium', timeZone: 'UTC' }).format(date);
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
  return allowed ? <LiveApplicationsContent key={session.token} roles={session.user.roles}/> : <StatePanel kind="denied" message={copy.denied}/>;
}

function LiveApplicationsContent({ roles }: { roles: string[] }) {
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

  useEffect(() => {
    const controller = new AbortController();
    const filters = {
      ...(jobId ? { job_id: jobId } : {}),
      ...(stage ? { state: stage as PipelineState } : {}),
    };
    Promise.all([listStaffApplications(controller.signal, filters), loadJobLookup(roles, controller.signal)])
      .then(([applications, jobMap]) => {
        if (!controller.signal.aborted) {
          setItems(applications);
          setJobsById(jobMap);
          setKnownJobIds(prev =>
            Array.from(new Set([...prev, ...Object.keys(jobMap), ...applications.map(item => item.job_id)])),
          );
          setStatus('ready');
        }
      })
      .catch(reason => {
        if (!controller.signal.aborted) {
          setErrorKind(reason instanceof StaffApplicationError ? reason.kind : 'unavailable');
          setStatus('error');
        }
      });
    return () => controller.abort();
  }, [revision, roles, jobId, stage]);

  function refresh() {
    setStatus('loading');
    setErrorKind(null);
    setRevision(value => value + 1);
  }

  function updateJobId(nextJobId: string) {
    setJobId(nextJobId);
    setStatus('loading');
    setErrorKind(null);
  }

  function updateStage(nextStage: string) {
    setStage(nextStage);
    setStatus('loading');
    setErrorKind(null);
  }

  function clearFilters() {
    setJobId('');
    setStage('');
    setStatus('loading');
    setErrorKind(null);
  }

  const denied = errorKind === 'denied';
  const distinctJobIds = Array.from(
    new Set([...knownJobIds, ...Object.keys(jobsById), ...items.map(item => item.job_id)]),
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
      {status === 'loading' && <StatePanel kind="loading" message={copy.loading}/>}
      {status === 'error' && errorKind && (
        <StatePanel kind={denied ? 'denied' : 'error'} message={copy[errorKind]}>
          {!denied && <Button onClick={refresh}>{ persona.retry }</Button>}
        </StatePanel>
      )}
      {status === 'ready' && (
        <>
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
    <LiveCandidateDetailContent key={`${session.token}:${id}`} id={id} roles={session.user.roles}/>
  ) : (
    <StatePanel kind="denied" message={copy.denied}/>
  );
}

type DetailResult =
  | { id: string; status: 'ready'; application: StaffApplication; assessment: StaffAssessment; jobTitle: string }
  | { id: string; status: 'error'; errorKind: StaffApplicationError['kind'] };

function LiveCandidateDetailContent({ id, roles }: { id: string; roles: string[] }) {
  const language = useLanguage(state => state.language);
  const copy = liveApplicationCopy[language];
  const persona = personaCopy[language];
  const staff = staffCopy[language];
  const [result, setResult] = useState<DetailResult | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      getStaffApplication(id, controller.signal),
      getApplicationAssessment(id, controller.signal),
      loadJobLookup(roles, controller.signal),
    ])
      .then(([application, assessment, jobsById]) => {
        if (!controller.signal.aborted) {
          setResult({
            id,
            status: 'ready',
            application,
            assessment,
            jobTitle: jobsById[application.job_id]?.title || application.job_id,
          });
        }
      })
      .catch(reason => {
        if (!controller.signal.aborted) {
          setResult({
            id,
            status: 'error',
            errorKind: reason instanceof StaffApplicationError ? reason.kind : 'unavailable',
          });
        }
      });
    return () => controller.abort();
  }, [id, attempt, roles]);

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
            <Button onClick={() => { setResult(null); setAttempt(value => value + 1); }}>
              {persona.retry}
            </Button>
          )}
        </StatePanel>
      </>
    );
  }

  const { application, assessment, jobTitle } = result;
  const processing = assessment.processing_status;
  const profile = assessment.profile;
  const showFitRating = processing === 'completed' && typeof assessment.fit_rating === 'number';

  return (
    <>
      {back}
      <PageHeading title={application.candidate.full_name} description={`${jobTitle} · ${application.id}`}>
        <StatusBadge>{staff.states[application.state]}</StatusBadge>
      </PageHeading>
      <div className="detail-grid">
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
                      {profile.experience.map((exp, index) => (
                        <li key={`${exp.title}-${exp.start_year}-${index}`}>
                          <strong>{exp.title}</strong> ({exp.start_year}–{exp.end_year ?? copy.present})
                          {exp.skills_used.length > 0 && ` · ${exp.skills_used.join(', ')}`}
                        </li>
                      ))}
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
            <div>
              <dt>{persona.state}</dt>
              <dd>{persona.processingStates[processing]}</dd>
            </div>
          </dl>
          <Notice>{persona.noDecisions}</Notice>
        </Panel>
      </div>
    </>
  );
}
