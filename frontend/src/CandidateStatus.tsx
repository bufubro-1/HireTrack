import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { candidateStatusCopy } from './candidate-status-copy';
import {
  CandidateStatusError, exchangeCandidateCode, getCandidateView, requestCandidateAccess,
  type CandidateView,
} from './candidate-status';
import { messages, useLanguage } from './i18n';
import { mockMode } from './jobs';
import { Button, Notice, Panel, StatePanel, StatusBadge, Steps, TextField } from './components/ui';

type Step = 'request' | 'code' | 'status';
type Banner = 'invalidRequest' | 'badCode' | 'unavailable' | 'exchangeUnconfirmed' | 'sessionExpired' | 'notFound';
const RESEND_WAIT_MS = 60_000;

function formatDate(value: string | undefined, language: 'en' | 'tr') {
  if (!value) return '';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '' : date.toLocaleString(language === 'tr' ? 'tr-TR' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' });
}

export default function CandidateStatus({ initialReference }: { initialReference: string }) {
  const language = useLanguage(state => state.language);
  const t = candidateStatusCopy[language];
  const back = messages[language].back;
  return <>
    <Link className="back" to="/"><ArrowLeft size={17} />{back}</Link>
    <section className="detail-heading"><h1>{t.title}</h1></section>
    {mockMode ? <Notice>{t.previewOnly}</Notice> : <StatusLookup initialReference={initialReference} />}
  </>;
}

function StatusLookup({ initialReference }: { initialReference: string }) {
  const language = useLanguage(state => state.language);
  const t = candidateStatusCopy[language];
  const [step, setStep] = useState<Step>('request');
  const [applicationId, setApplicationId] = useState(initialReference);
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [errors, setErrors] = useState<{ applicationId?: boolean; email?: 'required' | 'invalidEmail'; code?: boolean }>({});
  const [accepted, setAccepted] = useState(false);
  const [banner, setBanner] = useState<Banner | null>(null);
  const [busy, setBusy] = useState(false);
  const [cooldownUntil, setCooldownUntil] = useState(0);
  const [now, setNow] = useState(() => Date.now());
  const [view, setView] = useState<CandidateView | null>(null);
  const [viewState, setViewState] = useState<'idle' | 'loading' | 'error'>('idle');
  const token = useRef<string | null>(null);
  const mutation = useRef<AbortController | null>(null);
  const expiry = useRef<ReturnType<typeof setTimeout> | null>(null);
  const heading = useRef<HTMLDivElement>(null);

  function clearSession() {
    mutation.current?.abort(); mutation.current = null; setBusy(false);
    token.current = null;
    if (expiry.current) { clearTimeout(expiry.current); expiry.current = null; }
    setView(null); setViewState('idle');
  }
  useEffect(() => () => { mutation.current?.abort(); mutation.current = null; clearSession(); }, []);
  useEffect(() => {
    if (step !== 'code' || cooldownUntil <= Date.now()) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [step, cooldownUntil]);

  const waitSeconds = Math.max(0, Math.ceil((cooldownUntil - now) / 1000));
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function begin() {
    mutation.current?.abort();
    const controller = new AbortController();
    mutation.current = controller;
    setBusy(true); setBanner(null);
    return controller;
  }
  function end(controller: AbortController) {
    if (mutation.current === controller) { mutation.current = null; setBusy(false); }
  }
  function isAbort(reason: unknown, controller: AbortController) {
    return controller.signal.aborted || (reason instanceof DOMException && reason.name === 'AbortError');
  }

  async function sendCode(event?: FormEvent) {
    event?.preventDefault();
    if (mutation.current) return;
    const next: typeof errors = {};
    if (!applicationId.trim()) next.applicationId = true;
    if (!email.trim()) next.email = 'required';
    else if (!emailPattern.test(email.trim())) next.email = 'invalidEmail';
    setErrors(next);
    if (next.applicationId || next.email) return;
    const controller = begin();
    try {
      await requestCandidateAccess(applicationId, email, controller.signal);
      if (controller.signal.aborted) return;
      setAccepted(true); setCode(''); setErrors({});
      const until = Date.now() + RESEND_WAIT_MS;
      setCooldownUntil(until); setNow(Date.now());
      setStep('code');
    } catch (reason) {
      if (isAbort(reason, controller)) return;
      setBanner(reason instanceof CandidateStatusError && reason.kind === 'invalid' ? 'invalidRequest' : 'unavailable');
    } finally { end(controller); }
  }

  async function loadView(sessionToken: string, id: string) {
    const controller = begin();
    setViewState('loading');
    try {
      const result = await getCandidateView(id, sessionToken, controller.signal);
      if (controller.signal.aborted || token.current !== sessionToken) return;
      setView(result); setViewState('idle');
      requestAnimationFrame(() => heading.current?.focus());
    } catch (reason) {
      if (isAbort(reason, controller)) return;
      const kind = reason instanceof CandidateStatusError ? reason.kind : 'unavailable';
      if (kind === 'denied') { clearSession(); setBanner('sessionExpired'); setStep('request'); }
      else if (kind === 'missing') { clearSession(); setBanner('notFound'); setStep('request'); }
      else setViewState('error');
    } finally { end(controller); }
  }

  async function verify(event: FormEvent) {
    event.preventDefault();
    if (mutation.current) return;
    if (!code.trim()) { setErrors({ code: true }); return; }
    setErrors({});
    const controller = begin();
    try {
      const session = await exchangeCandidateCode(applicationId, code, controller.signal);
      if (controller.signal.aborted) return;
      // The code is single-use: drop it and the email as soon as the exchange succeeds.
      setCode(''); setEmail(''); setAccepted(false);
      token.current = session.token;
      expiry.current = setTimeout(() => {
        clearSession(); setBanner('sessionExpired'); setStep('request');
      }, session.expiresInSeconds * 1000);
      setStep('status');
      end(controller);
      await loadView(session.token, applicationId);
      return;
    } catch (reason) {
      if (isAbort(reason, controller)) return;
      setCode('');
      const kind = reason instanceof CandidateStatusError ? reason.kind : 'unavailable';
      setBanner(kind === 'denied' ? 'badCode' : kind === 'invalid' ? 'invalidRequest' : 'exchangeUnconfirmed');
    } finally { end(controller); }
  }

  function finish() {
    mutation.current?.abort(); mutation.current = null; setBusy(false);
    clearSession();
    setApplicationId(''); setEmail(''); setCode(''); setAccepted(false); setBanner(null); setErrors({});
    setCooldownUntil(0); setStep('request');
  }

  const current = step === 'request' ? 0 : step === 'code' ? 1 : 2;
  return <>
    <Steps label={t.steps} labels={[t.stepRequest, t.stepCode, t.stepStatus]} current={current} />
    {banner && <Notice tone="error" role="alert">{t[banner]}</Notice>}
    {step === 'request' && <form className="application-form" onSubmit={sendCode} noValidate>
      <p>{t.requestIntro}</p>
      <TextField id="status-application-id" label={t.applicationId} hint={t.applicationIdHint} autoComplete="off" required maxLength={64}
        value={applicationId} error={errors.applicationId ? t.required : undefined} disabled={busy}
        onChange={event => setApplicationId(event.target.value)} />
      <TextField id="status-email" label={t.email} type="email" autoComplete="off" required maxLength={254}
        value={email} error={errors.email ? (errors.email === 'required' ? t.required : t.invalidEmail) : undefined} disabled={busy}
        onChange={event => setEmail(event.target.value)} />
      <div className="form-actions"><Button type="submit" disabled={busy}>{busy ? t.sending : t.sendCode}</Button></div>
    </form>}
    {step === 'code' && <form className="application-form" onSubmit={verify} noValidate>
      {accepted && <Notice role="status">{t.accepted}</Notice>}
      <p>{t.codeIntro}</p>
      <TextField id="status-code" label={t.code} autoComplete="off" required maxLength={128} inputMode="numeric"
        value={code} error={errors.code ? t.required : undefined} onChange={event => setCode(event.target.value)} />
      <div className="form-actions">
        <Button type="submit" disabled={busy}>{busy ? t.verifying : t.verify}</Button>
        <Button secondary disabled={busy || waitSeconds > 0} onClick={() => sendCode()}>{t.resend}</Button>
        <Button secondary disabled={busy} onClick={() => { setBanner(null); setCode(''); setStep('request'); }}>{t.change}</Button>
      </div>
      {waitSeconds > 0 && <p role="status">{t.resendWait(waitSeconds)}</p>}
    </form>}
    {step === 'status' && <Panel aria-label={t.statusTitle}>
      <div ref={heading} tabIndex={-1}><h2>{t.statusTitle}</h2></div>
      {viewState === 'loading' && <StatePanel kind="loading" message={messages[language].loading} />}
      {viewState === 'error' && <StatePanel kind="error" message={t.unavailable}>
        <Button disabled={busy} onClick={() => token.current && loadView(token.current, applicationId)}>{t.retryStatus}</Button>
      </StatePanel>}
      {view && <>
        <dl className="review-details">
          <div><dt>{t.stage}</dt><dd><StatusBadge>{t.states[view.state]}</StatusBadge></dd></div>
          <div><dt>{t.submitted}</dt><dd>{formatDate(view.created_at, language)}</dd></div>
          {view.updated_at && <div><dt>{t.updated}</dt><dd>{formatDate(view.updated_at, language)}</dd></div>}
          <div><dt>{t.reference}</dt><dd>{view.id}</dd></div>
        </dl>
        <Notice>{t.decisions}</Notice>
        <p className="muted">{t.sessionNote}</p>
      </>}
      <div className="form-actions"><Button secondary onClick={finish}>{t.done}</Button></div>
    </Panel>}
  </>;
}
