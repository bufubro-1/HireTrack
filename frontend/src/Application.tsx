import { useRef, useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, FileText } from 'lucide-react';
import { applicationCopy } from './application-copy';
import { messages, useLanguage } from './i18n';
import { mockMode, type Job } from './jobs';

type Contact = { name: string; email: string; phone: string };
type ErrorKey = keyof Contact | 'file';
type ErrorReason = 'required' | 'invalidEmail' | 'invalidPhone' | 'invalidFile' | 'missingFile';
const emptyContact: Contact = { name: '', email: '', phone: '' };

export default function Application({ jobs }: { jobs: Job[] }) {
  const { id } = useParams();
  const language = useLanguage(state => state.language);
  const job = jobs.find(item => item.id === id && item.status === 'published');
  if (!job) return <h1>{messages[language].missing}</h1>;
  // Key the form to its role so navigation cannot reuse another role's draft.
  return <ApplicationForm key={job.id} job={job} />;
}

function ApplicationForm({ job }: { job: Job }) {
  const t = applicationCopy[useLanguage(state => state.language)];
  const [contact, setContact] = useState<Contact>(emptyContact);
  const [file, setFile] = useState<File | null>(null);
  const [errors, setErrors] = useState<Partial<Record<ErrorKey, ErrorReason>>>({});
  const [step, setStep] = useState<'form' | 'review' | 'done'>('form');
  const fileInput = useRef<HTMLInputElement>(null);
  const form = useRef<HTMLFormElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  function selectFile(selected: File | null) {
    const valid = selected && /\.pdf$/i.test(selected.name) && selected.name.length <= 255 && selected.size > 0 && (!selected.type || selected.type === 'application/pdf');
    setFile(valid ? selected : null);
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
      setStep('review');
      requestAnimationFrame(() => heading.current?.focus());
    }
  }

  function finish() {
    setContact(emptyContact);
    setFile(null);
    setErrors({});
    setStep('done');
    requestAnimationFrame(() => heading.current?.focus());
  }

  return <>
    <Link className="back" to={`/jobs/${job.id}`}><ArrowLeft size={17} />{t.back}</Link>
    <section className="detail-heading"><span className="tag">{job.title}</span><h1 ref={heading} tabIndex={-1}>{step === 'form' ? t.title : step === 'review' ? t.reviewTitle : t.finished}</h1><p>{step === 'form' ? t.intro : step === 'review' ? t.reviewIntro : t.finishedNote}</p></section>
    {!mockMode ? <p role="status" className="notice">{t.unavailable}</p> : <>
      {step !== 'done' && <p className="notice">{t.demo}</p>}
      {step === 'form' && <form ref={form} className="application-form" onSubmit={review} noValidate>
        <fieldset><legend>{t.contact}</legend>
          {(['name', 'email', 'phone'] as const).map(key => <div className="form-field" key={key}>
            <label htmlFor={`application-${key}`}>{t[key]}</label>
            <input id={`application-${key}`} type={key === 'email' ? 'email' : key === 'phone' ? 'tel' : 'text'} autoComplete="off" required={key !== 'phone'} maxLength={key === 'name' ? 160 : key === 'email' ? 254 : 32} value={contact[key]} onChange={event => setContact(previous => ({ ...previous, [key]: event.target.value }))} aria-invalid={!!errors[key]} aria-describedby={errors[key] ? `${key}-error` : undefined} />
            {errors[key] && <p className="field-error" id={`${key}-error`}>{t[errors[key]]}</p>}
          </div>)}
        </fieldset>
        <fieldset><legend>{t.resume}</legend><div className="file-picker">
          <FileText size={26} aria-hidden="true" /><label htmlFor="application-file">{t.choose}</label>
          <p id="file-help">{t.fileHelp}</p>
          <input ref={fileInput} id="application-file" type="file" accept=".pdf,application/pdf" onChange={event => selectFile(event.target.files?.[0] || null)} aria-invalid={!!errors.file} aria-describedby={`file-help${errors.file ? ' file-error' : ''}`} />
          {file && <div className="selected-file"><p>{t.selected}: {file.name} ({Math.ceil(file.size / 1024)} KB)</p><button type="button" className="secondary-button" onClick={() => selectFile(null)}>{t.remove}</button></div>}
          {errors.file && <p className="field-error" id="file-error">{t[errors.file]}</p>}
        </div></fieldset>
        {!!Object.values(errors).filter(Boolean).length && <p role="alert" className="field-error">{t.fix}</p>}
        <button type="submit" className="primary-button">{t.review}</button>
      </form>}
      {step === 'review' && <section className="application-form" aria-label={t.reviewTitle}>
        <dl className="review-details">{(['name', 'email', 'phone'] as const).map(key => <div key={key}><dt>{t[key]}</dt><dd>{contact[key] || t.absent}</dd></div>)}<div><dt>{t.resume}</dt><dd>{file?.name}</dd></div></dl>
        <p>{t.next}</p><div className="form-actions"><button className="secondary-button" onClick={() => setStep('form')}>{t.edit}</button><button className="primary-button" onClick={finish}>{t.finish}</button></div>
      </section>}
      {step === 'done' && <div className="application-form"><CheckCircle2 size={36} color="#0f766e" aria-hidden="true" /><p>{t.next}</p><Link className="role-link" to="/">{messages[useLanguage.getState().language].back}</Link></div>}
    </>}
  </>;
}
