import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, FileText } from 'lucide-react';
import { applicationCopy } from './application-copy';
import { candidateStatusCopy } from './candidate-status-copy';
import { ApplicationError, createCandidateApplication, isValidResumeFile, uploadAndCompleteResume, type ApplicationGrant } from './applications';
import { messages, useLanguage } from './i18n';
import { mockMode, type Job } from './jobs';
import { Button, Notice, StatePanel, StatusBadge, Steps, TextField } from './components/ui';

type Contact = { name: string; email: string; phone: string };
type ErrorKey = keyof Contact | 'file';
type ErrorReason = 'required' | 'invalidEmail' | 'invalidPhone' | 'invalidFile' | 'missingFile';
const emptyContact: Contact = { name: '', email: '', phone: '' };

export default function Application({ jobs, onStatusReference }: { jobs: Job[]; onStatusReference: (reference: string) => void }) {
  const { id } = useParams();
  const language = useLanguage(state => state.language);
  const job = jobs.find(item => item.id === id && item.status === 'published');
  if (!job) return <h1>{messages[language].missing}</h1>;
  // Key the form to its role so navigation cannot reuse another role's draft.
  return <ApplicationForm key={job.id} job={job} onStatusReference={onStatusReference} />;
}

function ApplicationForm({ job, onStatusReference }: { job: Job; onStatusReference: (reference: string) => void }) {
  const language = useLanguage(state => state.language);
  const t = applicationCopy[language];
  const statusCopy = candidateStatusCopy[language];
  const [contact, setContact] = useState<Contact>(emptyContact);
  const [file, setFile] = useState<File | null>(null);
  const [errors, setErrors] = useState<Partial<Record<ErrorKey, ErrorReason>>>({});
  const [step, setStep] = useState<'form' | 'review' | 'done' | 'stopped'>('form');
  const [busy, setBusy] = useState(false);
  const [submitError, setSubmitError] = useState<ApplicationError['kind'] | null>(null);
  const [hasGrant, setHasGrant] = useState(false);
  const [applicationReference, setApplicationReference] = useState<string | null>(null);
  const grant = useRef<ApplicationGrant | null>(null);
  const mutation = useRef<AbortController | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const form = useRef<HTMLFormElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => () => { mutation.current?.abort(); mutation.current = null; grant.current = null; }, []);

  function selectFile(selected: File | null) {
    if (busy || mutation.current) return;
    const valid = isValidResumeFile(selected);
    setFile(valid ? selected : null);
    setSubmitError(null);
    if (grant.current) {
      grant.current.target = undefined;
      grant.current.uploaded = false;
      grant.current.targetSha256 = undefined;
    }
    setErrors(previous => ({ ...previous, file: selected && !valid ? 'invalidFile' : undefined }));
    if (!valid && fileInput.current) fileInput.current.value = '';
  }

  function review(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next: Partial<Record<ErrorKey, ErrorReason>> = {};
    if (!contact.name.trim()) next.name = 'required';
    if (!contact.email.trim()) next.email = 'required';
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contact.email.trim())) next.email = 'invalidEmail';
    if (contact.phone.trim() && (contact.phone.trim().length < 7 || contact.phone.trim().length > 32)) next.phone = 'invalidPhone';
    if (!file) next.file = errors.file || 'missingFile';
    setErrors(next);
    const first = (['name', 'email', 'phone', 'file'] as const).find(key => next[key]);
    if (first) form.current?.querySelector<HTMLInputElement>(`#application-${first}`)?.focus();
    else {
      setContact({ name: contact.name.trim(), email: contact.email.trim(), phone: contact.phone.trim() });
      setSubmitError(null);
      setStep('review');
      requestAnimationFrame(() => heading.current?.focus());
    }
  }

  async function finish() {
    if (step === 'stopped') return;
    if (mockMode) {
      setContact(emptyContact); setFile(null); setErrors({}); setStep('done');
      requestAnimationFrame(() => heading.current?.focus());
      return;
    }
    if (mutation.current || !file) return;
    const controller = new AbortController(); mutation.current = controller;
    setBusy(true); setSubmitError(null);
    try {
      if (!grant.current) {
        grant.current = await createCandidateApplication(job.id, contact, controller.signal);
        if (!controller.signal.aborted) setHasGrant(true);
      }
      const receipt = await uploadAndCompleteResume(grant.current, file, controller.signal);
      if (!controller.signal.aborted) {
        setApplicationReference(receipt.applicationId);
        grant.current = null; setHasGrant(false);
        setContact(emptyContact); setFile(null); setErrors({}); setStep('done');
        requestAnimationFrame(() => heading.current?.focus());
      }
    } catch (reason) {
      if (!controller.signal.aborted && !(reason instanceof DOMException && reason.name === 'AbortError')) {
        const kind = reason instanceof ApplicationError ? reason.kind : grant.current ? 'uploadFailed' : 'unavailable';
        setSubmitError(kind);
        if ((kind === 'uploadExpired' || kind === 'uploadLimit') && grant.current) {
          setApplicationReference(grant.current.applicationId);
          grant.current = null; setHasGrant(false);
          setContact(emptyContact); setFile(null); setErrors({}); setStep('stopped');
          requestAnimationFrame(() => heading.current?.focus());
        }
      }
    } finally {
      if (mutation.current === controller) { mutation.current = null; setBusy(false); }
    }
  }

  const reviewTitle = mockMode ? t.reviewTitle : t.liveReviewTitle;
  const doneTitle = step === 'stopped' ? t.uploadStopped : mockMode ? t.finished : t.liveFinished;
  return <>
    <Link className="back" to={`/jobs/${job.id}`}><ArrowLeft size={17} />{t.back}</Link>
    <section className="detail-heading"><span className="tag">{job.title}</span><h1 ref={heading} tabIndex={-1}>{step === 'form' ? t.title : step === 'review' ? reviewTitle : doneTitle}</h1><p>{step === 'form' ? (mockMode ? t.intro : t.liveIntro) : step === 'review' ? (mockMode ? t.reviewIntro : t.liveReviewIntro) : step === 'stopped' ? t.uploadStoppedNote : (mockMode ? t.finishedNote : t.liveFinishedNote)}</p></section>
    <Steps label={t.title} labels={[t.contact, reviewTitle, doneTitle]} current={step === 'form' ? 0 : step === 'review' ? 1 : 2}/>
    {mockMode && step !== 'done' && <Notice>{t.demo}</Notice>}
    {submitError && <StatePanel kind="error" message={t[submitError]}/>}
    {step === 'form' && <form ref={form} className="application-form" onSubmit={review} noValidate>
      <fieldset><legend>{t.contact}</legend>
        {(['name', 'email', 'phone'] as const).map(key => <TextField key={key} id={`application-${key}`} label={t[key]} type={key === 'email' ? 'email' : key === 'phone' ? 'tel' : 'text'} autoComplete="off" required={key !== 'phone'} disabled={hasGrant} maxLength={key === 'name' ? 160 : key === 'email' ? 254 : 32} value={contact[key]} onChange={event => { if (!hasGrant) setContact(previous => ({ ...previous, [key]: event.target.value })); }} error={errors[key] ? t[errors[key]] : undefined}/>)}
      </fieldset>
      <fieldset><legend>{t.resume}</legend><div className="file-picker">
        <FileText size={26} aria-hidden="true" /><label htmlFor="application-file">{t.choose}</label>
        <p id="file-help">{t.fileHelp}</p>
        <input ref={fileInput} id="application-file" type="file" accept=".pdf,application/pdf" disabled={busy} onChange={event => selectFile(event.target.files?.[0] || null)} aria-invalid={!!errors.file} aria-describedby={`file-help${errors.file ? ' file-error' : ''}`} />
        {file && <div className="selected-file"><p>{t.selected}: {file.name} ({Math.ceil(file.size / 1024)} KB)</p><button type="button" className="secondary-button" disabled={busy} onClick={() => selectFile(null)}>{t.remove}</button></div>}
        {errors.file && <p className="field-error" id="file-error">{t[errors.file]}</p>}
      </div></fieldset>
      {!!Object.values(errors).filter(Boolean).length && <p role="alert" className="field-error">{t.fix}</p>}
      <Button type="submit">{mockMode ? t.review : t.liveReview}</Button>
    </form>}
    {step === 'review' && <section className="application-form" aria-label={reviewTitle}>
      <dl className="review-details">{(['name', 'email', 'phone'] as const).map(key => <div key={key}><dt>{t[key]}</dt><dd>{contact[key] || t.absent}</dd></div>)}<div><dt>{t.resume}</dt><dd>{file?.name || t.absent}</dd></div></dl>
      {hasGrant && (
        <div className="file-picker">
          <FileText size={26} aria-hidden="true" /><label htmlFor="application-file">{t.choose}</label>
          <p id="file-help">{t.fileHelp}</p>
          <input ref={fileInput} id="application-file" type="file" accept=".pdf,application/pdf" disabled={busy} onChange={event => selectFile(event.target.files?.[0] || null)} aria-invalid={!!errors.file} aria-describedby={`file-help${errors.file ? ' file-error' : ''}`} />
          {errors.file && <p className="field-error" id="file-error">{t[errors.file]}</p>}
        </div>
      )}
      <p>{t.next}</p><div className="form-actions"><Button secondary disabled={busy} onClick={() => { setSubmitError(null); setStep('form'); }}>{t.edit}</Button><Button disabled={busy || !file} onClick={finish}>{busy ? t.submitting : mockMode ? t.finish : hasGrant ? t.retryUpload : t.submit}</Button></div>
    </section>}
    {(step === 'done' || step === 'stopped') && <div className="application-form">
      {step === 'done' && <CheckCircle2 size={36} color="#0f766e" aria-hidden="true" />}
      {step === 'done' && !mockMode && <StatusBadge tone="success">{t.stageLabel}</StatusBadge>}
      {mockMode && <p>{t.next}</p>}
      {applicationReference && <>
        <dl className="review-details"><div><dt>{statusCopy.applicationId}</dt><dd>{applicationReference}</dd></div></dl>
        <p>{t.saveReference}</p>
        <Link className="role-link" to="/status" onClick={event => {
          if (event.button === 0 && !event.metaKey && !event.altKey && !event.ctrlKey && !event.shiftKey) {
            onStatusReference(applicationReference);
          }
        }}>{statusCopy.entry}</Link>
      </>}
      <Link className="role-link" to="/">{messages[language].back}</Link>
    </div>}
  </>;
}
