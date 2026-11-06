import { useRef, useState, type FormEvent, type ChangeEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useAuth } from './auth';
import { changeDemoJobStatus, saveDemoJob, useDemoJobs, type Job } from './jobs';
import { useLanguage } from './i18n';
import { jobEditorCopy } from './job-editor-copy';
import { Button, TextAreaField, TextField } from './components/ui';

function useCanManageJobs() {
  return useAuth(state => !!state.session?.user.active && !!state.session.user.roles.some(role => role === 'recruiter' || role === 'administrator'));
}
export function JobManagement() {
  const t = jobEditorCopy[useLanguage(state => state.language)];
  const jobs = useDemoJobs(state => state.jobs);
  const canManage = useCanManageJobs();
  const [notice, setNotice] = useState<'saved' | 'published' | 'closed' | null>(null);
  const navigate = useNavigate();
  function changeStatus(job: Job, status: 'published' | 'closed') {
    if (!canManage) return;
    changeDemoJobStatus(job.id, status);
    setNotice(status);
  }
  return <><div className="section-heading"><h1>{t.heading}</h1>{canManage && <button className="primary-button" onClick={() => navigate('/staff/jobs/new')}>{t.create}</button>}</div>
    <p className="notice">{t.demo}</p>{!canManage && <p className="muted">{t.readOnly}</p>}{notice && <p role="status" className="notice">{t[notice]}</p>}
    <div className="jobs">{jobs.map(job => <article className="job" key={job.id}><div><span className="tag">{t.statuses[job.status]}</span><h2>{job.title}</h2><p className="meta">{job.location}</p></div><div className="job-actions">
      {canManage && <Link className="secondary-button" to={`/staff/jobs/${job.id}/edit`} aria-label={`${t.edit}: ${job.title}`}>{t.edit}</Link>}
      {canManage && job.status === 'draft' && <button className="primary-button" onClick={() => changeStatus(job, 'published')} aria-label={`${t.publish}: ${job.title}`}>{t.publish}</button>}
      {canManage && job.status === 'published' && <button className="secondary-button" onClick={() => changeStatus(job, 'closed')} aria-label={`${t.close}: ${job.title}`}>{t.close}</button>}
      {job.status === 'published' && <Link className="role-link" to={`/jobs/${job.id}`}>{t.preview}</Link>}
    </div></article>)}</div>
  </>;
}
export function JobEditor() {
  const { id } = useParams();
  const t = jobEditorCopy[useLanguage(state => state.language)];
  const jobs = useDemoJobs(state => state.jobs);
  const canManage = useCanManageJobs();
  const job = jobs.find(item => item.id === id);
  if (!canManage) return <p role="alert">{t.readOnly}</p>;
  if (id && !job) return <h1>{t.missing}</h1>;
  return <JobForm key={id || 'new'} job={job}/>;
}
export type JobInput = Omit<Job, 'id' | 'status' | 'created_at' | 'updated_at'>;
type Fields = { title: string; description: string; location: string; employment: string; required: string; preferred: string };
type ErrorKey = keyof Fields;
export function JobForm({ job, onSave, busy = false }: { job?: Job; onSave?: (input: JobInput) => Promise<void>; busy?: boolean }) {
  const t = jobEditorCopy[useLanguage(state => state.language)];
  const navigate = useNavigate();
  const canManage = useCanManageJobs();
  const formRef = useRef<HTMLFormElement>(null);
  const [values, setValues] = useState<Fields>({ title: job?.title || '', description: job?.description || '', location: job?.location || '', employment: job?.employment_type || '', required: job?.qualifications.required?.join('\n') || '', preferred: job?.qualifications.preferred?.join('\n') || '' });
  const [errors, setErrors] = useState<ErrorKey[]>([]);
  const parse = (text: string) => text.split(/\r?\n/).map(line => line.trim()).filter(Boolean);
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canManage || busy) return;
    const limits = { title: [3, 160], description: [20, 20000], location: [2, 160], employment: [2, 80] };
    const invalid: ErrorKey[] = [];
    for (const key of ['title', 'description', 'location', 'employment'] as const) {
      const length = values[key].trim().length;
      if (length < limits[key][0] || length > limits[key][1]) invalid.push(key);
    }
    for (const key of ['required', 'preferred'] as const) {
      const items = parse(values[key]);
      if (items.length > 30 || items.some(item => item.length > 200)) invalid.push(key);
    }
    setErrors(invalid);
    if (invalid.length) { formRef.current?.querySelector<HTMLElement>(`#job-${invalid[0]}`)?.focus(); return; }
    const input = { title: values.title.trim(), description: values.description.trim(), location: values.location.trim(), employment_type: values.employment.trim(), qualifications: { required: parse(values.required), preferred: parse(values.preferred) } };
    if (onSave) { await onSave(input); return; }
    saveDemoJob(input, job?.id);
    navigate('/staff/jobs');
  }
  return <><h1>{job ? t.edit : t.create}</h1>{!onSave && <p className="notice">{t.demo}</p>}<form ref={formRef} className="application-form" onSubmit={save} noValidate aria-busy={busy}>
    {(['title', 'description', 'location', 'employment', 'required', 'preferred'] as const).map(key => {
      const qualification = key === 'required' || key === 'preferred';
      const inputProps = { id: `job-${key}`, value: values[key], onChange: (event: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setValues(previous => ({ ...previous, [key]: event.target.value })), 'aria-invalid': errors.includes(key), 'aria-describedby': `${qualification ? `${key}-help ` : ''}${errors.includes(key) ? `${key}-error` : ''}`.trim() || undefined, required: !qualification };
      const error = errors.includes(key) ? t.errors[qualification ? 'qualifications' : key as 'title' | 'description' | 'location' | 'employment'] : undefined;
      const sharedProps = { ...inputProps, disabled: busy, 'aria-describedby': undefined, label: t[key], error, hint: qualification ? t.help : undefined };
      return key === 'description' || qualification ? <TextAreaField key={key} {...sharedProps} rows={qualification ? 4 : 6}/> : <TextField key={key} {...sharedProps}/>;
    })}
    {!!errors.length && <p className="field-error" role="alert">{t.invalid}</p>}<div className="form-actions"><Link className="secondary-button" to="/staff/jobs">{t.cancel}</Link><Button type="submit" disabled={busy}>{onSave ? (useLanguage.getState().language === 'en' ? 'Save draft' : 'Taslağı kaydet') : job ? t.save : t.saveDraft}</Button></div>
  </form></>;
}
