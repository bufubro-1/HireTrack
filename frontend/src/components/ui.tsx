import type { ComponentProps, ReactNode } from 'react';
import { Link, type LinkProps } from 'react-router-dom';

export function Button({ secondary = false, className = '', type = 'button', ...props }: ComponentProps<'button'> & { secondary?: boolean }) {
  return <button {...props} type={type} className={`${secondary ? 'secondary-button' : 'primary-button'} ${className}`.trim()} />;
}
export function ActionLink({ secondary = false, className = '', ...props }: LinkProps & { secondary?: boolean }) {
  return <Link {...props} className={`${secondary ? 'secondary-button' : 'primary-button'} ${className}`.trim()} />;
}
export function Panel({ className = '', ...props }: ComponentProps<'section'>) {
  return <section {...props} className={`ui-panel ${className}`.trim()} />;
}
export function Notice({ children, tone = 'info', role }: { children: ReactNode; tone?: 'info' | 'warning' | 'error'; role?: 'status' | 'alert' }) {
  return <div className={`notice notice-${tone}`} role={role}>{children}</div>;
}
export function StatusBadge({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'success' | 'warning' }) {
  return <span className={`stage-badge badge-${tone}`}>{children}</span>;
}
export function StatePanel({ kind, message, children }: { kind: 'loading' | 'empty' | 'error' | 'denied' | 'uncertain'; message: ReactNode; children?: ReactNode }) {
  return <div className={`state state-${kind}`} role={kind === 'error' || kind === 'denied' ? 'alert' : 'status'}><div>{message}</div>{children}</div>;
}
export function PageHeading({ title, description, children }: { title: string; description?: string; children?: ReactNode }) {
  return <div className="section-heading"><div><h1>{title}</h1>{description && <p className="muted">{description}</p>}</div>{children}</div>;
}
export function Steps({ labels, current, label }: { labels: string[]; current: number; label: string }) {
  return <ol className="ui-steps" aria-label={label}>{labels.map((text, index) => <li key={text} aria-current={index === current ? 'step' : undefined}><span aria-hidden="true">{index + 1}</span>{text}</li>)}</ol>;
}
type FieldInfo = { id: string; label: string; error?: string; hint?: string };
function descriptions(id: string, hint?: string, error?: string, extra?: string) {
  return [hint ? `${id}-hint` : '', error ? `${id}-error` : '', extra || ''].filter(Boolean).join(' ') || undefined;
}
export function TextField({ id, label, error, hint, ...props }: ComponentProps<'input'> & FieldInfo) {
  return <div className="form-field"><label htmlFor={id}>{label}</label><input {...props} id={id} aria-invalid={!!error} aria-describedby={descriptions(id, hint, error, props['aria-describedby'])}/>{hint && <p className="muted" id={`${id}-hint`}>{hint}</p>}{error && <p className="field-error" id={`${id}-error`}>{error}</p>}</div>;
}
export function TextAreaField({ id, label, error, hint, ...props }: ComponentProps<'textarea'> & FieldInfo) {
  return <div className="form-field"><label htmlFor={id}>{label}</label><textarea {...props} id={id} aria-invalid={!!error} aria-describedby={descriptions(id, hint, error, props['aria-describedby'])}/>{hint && <p className="muted" id={`${id}-hint`}>{hint}</p>}{error && <p className="field-error" id={`${id}-error`}>{error}</p>}</div>;
}
export function DataTable({ caption, children }: { caption: string; children: ReactNode }) {
  return <div className="table-scroll"><table><caption className="sr-only">{caption}</caption>{children}</table></div>;
}
