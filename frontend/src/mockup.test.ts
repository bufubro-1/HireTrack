import { afterEach, expect, it, vi } from 'vitest';
import html from '../public/mockups/index.html?raw';
import script from '../public/mockups/mockup.js?raw';

afterEach(() => vi.restoreAllMocks());
function prototype(fragment = 'careers') {
  const doc = document.implementation.createHTMLDocument('Mockup test');
  doc.documentElement.innerHTML = html;
  const handlers: Record<string, () => void> = {};
  const location = { hash: `#${fragment}` };
  const win = { scrollTo: vi.fn(), addEventListener: (name: string, fn: () => void) => { handlers[name] = fn; } };
  new Function('window', 'document', 'location', script)(win, doc, location);
  return { doc, navigate: (target: string) => { location.hash = `#${target}`; handlers.hashchange(); } };
}
function change(doc: Document, selector: string, value: string) {
  const input = doc.querySelector<HTMLSelectElement>(selector)!;
  input.value = value;
  input.dispatchEvent(new Event('change', { bubbles: true }));
}
it('renders every documented screen and an accessible active navigation item', () => {
  const { doc, navigate } = prototype();
  for (const name of ['careers','job','application','application-review','submitted','login','overview','requisitions','candidates','assessment','pipeline','interviews','scorecard','scorecard-result','review']) {
    navigate(name);
    expect(doc.querySelector('#screen h1')).not.toBeNull();
    expect(doc.querySelector('a[aria-current="page"]')?.getAttribute('href')).toBe(`#${name}`);
  }
});
it('illustrates authentication and publication states without premature mutations', () => {
  const { doc, navigate } = prototype('login');
  change(doc, '#state-control', 'Session expired');
  expect(doc.querySelector('[role="alert"]')?.textContent).toContain('Sign in again');
  change(doc, '#state-control', 'Signing in');
  expect(doc.querySelector<HTMLButtonElement>('#auth-state button')?.disabled).toBe(true);
  navigate('requisitions');
  expect(doc.querySelector('#requisition-state')?.textContent).not.toContain('Publish job');
  change(doc, '#state-control', 'Draft saved');
  expect(doc.querySelector('#requisition-state')?.textContent).toContain('Publish job');
  change(doc, '#state-control', 'Access denied');
  expect(doc.querySelector('#requisition-state button')).toBeNull();
  change(doc, '#state-control', 'Service error');
  expect(doc.querySelector('[role="alert"]')?.textContent).toContain('previous request may have reached the server');
});
it('separates application, review, and confirmation without premature success', () => {
  const { doc, navigate } = prototype('application');
  expect(doc.querySelector('a[href="#application-review"]')).not.toBeNull();
  expect(doc.querySelector('#screen')?.textContent).not.toContain('Application received');
  change(doc, '#state-control', 'Validation errors');
  expect(doc.querySelector('#mockup-email')?.getAttribute('aria-invalid')).toBe('true');
  expect(doc.querySelector<HTMLButtonElement>('#application-body button:disabled')?.textContent).toContain('Review application');
  change(doc, '#state-control', 'Default');
  expect(doc.querySelector('#mockup-email')?.getAttribute('aria-invalid')).toBeNull();
  navigate('application-review');
  expect(doc.querySelector('#screen h1')?.textContent).toBe('Review your application');
  expect(doc.querySelector('.application-steps [aria-current="step"]')?.textContent).toContain('Review');
  expect(doc.querySelector('#screen')?.textContent).not.toContain('Application received');
  navigate('submitted');
  expect(doc.querySelector('#screen')?.textContent).toContain('Application received');
  expect(doc.querySelector('.application-steps [aria-current="step"]')?.textContent).toContain('Confirmation');
});
it('illustrates submission and upload recovery without allowing duplicate submits', () => {
  const { doc } = prototype('application-review');
  change(doc, '#state-control', 'Submitting');
  expect(doc.querySelector<HTMLButtonElement>('#review-state button')?.disabled).toBe(true);
  expect(doc.querySelector('#review-state a[href="#submitted"]')).toBeNull();
  change(doc, '#state-control', 'Submission error');
  expect(doc.querySelector('#review-state')?.textContent).toContain('already created');
  change(doc, '#state-control', 'Upload error');
  expect(doc.querySelector('#review-state')?.textContent).toContain('retry only the upload');
  expect(doc.querySelector('#review-state')?.textContent).toContain('Applied');
  change(doc, '#state-control', 'Ready');
  expect(doc.querySelector('#review-state a[href="#submitted"]')).not.toBeNull();
});
it('does not show a fit rating for failed or uncertain AI assessments', () => {
  const { doc } = prototype('assessment');
  expect(doc.querySelector('.score-number')).not.toBeNull();
  for (const status of ['Failed', 'Uncertain', 'Pending', 'Processing']) {
    change(doc, '#state-control', status);
    expect(doc.querySelector('.score-number')).toBeNull();
    expect(doc.querySelector('#assessment-content')?.textContent).toContain(status);
  }
  change(doc, '#state-control', 'Completed');
  expect(doc.querySelector('.score-number')).not.toBeNull();
});
it('shows interviewer permission and scorecard error states', () => {
  const { doc, navigate } = prototype('interviews');
  change(doc, '#state-control', 'Access denied');
  expect(doc.querySelector('#assignment-content')?.textContent).toContain('assigned to you');
  change(doc, '#state-control', 'Assigned');
  expect(doc.querySelector('#assignment-content')?.textContent).toContain('Sample Candidate C');
  navigate('scorecard');
  change(doc, '#state-control', 'Submission error');
  expect(doc.querySelector('#scorecard-message')?.textContent).toContain('Keep your draft visible');
});
it('locks scorecard submission when assignment or stage changes, without losing feedback', () => {
  const { doc } = prototype('scorecard');
  const feedback = doc.querySelector<HTMLTextAreaElement>('#scorecard-feedback')!;
  feedback.value = 'Fictional interview observations';
  for (const state of ['Submitting','Access denied','Stage changed','Submitted']) {
    change(doc, '#state-control', state);
    expect(doc.querySelector<HTMLFieldSetElement>('#scorecard-fields')?.disabled).toBe(true);
    expect(doc.querySelector('#scorecard-fields a[href]')).toBeNull();
    expect(feedback.value).toBe('Fictional interview observations');
  }
  change(doc, '#state-control', 'Submission error');
  expect(doc.querySelector<HTMLFieldSetElement>('#scorecard-fields')?.disabled).toBe(false);
  expect(feedback.value).toBe('Fictional interview observations');
  expect(doc.querySelector('a[href="#scorecard-result"]')).not.toBeNull();
});
it('does not invent a rating scale or turn missing evidence into zero', () => {
  const { doc, navigate } = prototype('scorecard');
  expect(doc.querySelectorAll('#scorecard-fields select')).toHaveLength(0);
  expect(doc.querySelector('#scorecard-fields')?.textContent).toContain('await Efe/Oğuzhan agreement');
  navigate('review');
  expect(doc.querySelector('#screen')?.textContent).toContain('Not assessed does not mean zero');
  expect(doc.querySelector('#screen a[href="#assessment?candidate=2"]')).not.toBeNull();
});
it('keeps interview submission separate from pipeline changes', () => {
  const { doc } = prototype('scorecard-result');
  expect(doc.querySelector('#screen h2')?.textContent).toBe('Scorecard submitted');
  expect(doc.querySelector('#screen')?.textContent).toContain('application remains in Technical Interview');
  expect(doc.querySelector('#screen')?.textContent).toContain('No feedback was sent');
  expect(doc.querySelector('#screen a[href="#pipeline"]')).toBeNull();
});
it('filters illustrative applications by role and stage', () => {
  const { doc } = prototype('candidates');
  change(doc, '#role-filter', 'Frontend Engineer');
  change(doc, '#stage-filter', 'Technical Interview');
  const visible = [...doc.querySelectorAll<HTMLElement>('tbody tr')].filter(row => !row.hidden);
  expect(visible).toHaveLength(1);
  expect(visible[0].textContent).toContain('Sample Candidate C');
  expect(doc.querySelector('#application-count')?.textContent).toBe('1 application');
  change(doc, '#stage-filter', 'Rejected');
  expect(doc.querySelector<HTMLElement>('#no-applications')?.hidden).toBe(false);
  doc.querySelector<HTMLButtonElement>('[data-clear-applications]')!.click();
  expect(doc.querySelector('#application-count')?.textContent).toBe('4 applications');
  expect(doc.querySelector<HTMLElement>('#no-applications')?.hidden).toBe(true);
});
it('opens the selected candidate with its own role and processing state', () => {
  const { doc, navigate } = prototype('candidates');
  expect(doc.querySelector('a[aria-label="Review Sample Candidate B"]')?.getAttribute('href')).toBe('#assessment?candidate=1');
  navigate('assessment?candidate=1');
  expect(doc.querySelector('#screen h1')?.textContent).toBe('Sample Candidate B');
  expect(doc.querySelector('#screen')?.textContent).toContain('Backend Engineer');
  expect(doc.querySelector<HTMLSelectElement>('#state-control')?.value).toBe('Uncertain');
  expect(doc.querySelector('.score-number')).toBeNull();
  navigate('assessment?candidate=3');
  expect(doc.querySelector('#screen h1')?.textContent).toBe('Sample Candidate D');
  expect(doc.querySelector('#assessment-content')?.textContent).toContain('Failed');
  expect(doc.querySelector('.score-number')).toBeNull();
  navigate('assessment?candidate=99');
  expect(doc.querySelector('#screen h1')?.textContent).toBe('Application not found');
});
it('shows only proposed allowed targets and never moves a candidate', () => {
  const { doc } = prototype('pipeline?candidate=0');
  const options = () => [...doc.querySelectorAll('#transition-target option')].map(option=>option.textContent);
  expect(options()).toEqual(['Screened','Rejected']);
  change(doc, '#transition-person', '2');
  expect(options()).toEqual(['Offer','Rejected']);
  doc.querySelector<HTMLButtonElement>('[data-review-transition]')!.click();
  expect(doc.querySelector('#transition-preview')?.textContent).toContain('Sample Candidate C · Technical Interview → Offer');
  expect(doc.querySelector('#transition-preview')?.textContent).toContain('not a saved change');
  const interviewColumn = [...doc.querySelectorAll('.column')].find(column=>column.querySelector('h2')?.textContent?.includes('Technical Interview'));
  expect(interviewColumn?.textContent).toContain('Sample Candidate C');
  change(doc, '#transition-target', 'Rejected');
  expect(doc.querySelector('#transition-preview')?.textContent).toBe('');
});
it('never sends or stores mockup submissions', () => {
  const fetchSpy = vi.spyOn(globalThis, 'fetch');
  const xhrSpy = vi.spyOn(XMLHttpRequest.prototype, 'send');
  const storageSpy = vi.spyOn(Storage.prototype, 'setItem');
  const { doc } = prototype('scorecard');
  doc.querySelector<HTMLButtonElement>('[data-notice]')!.click();
  expect(doc.querySelector('[role="status"]')?.textContent).toContain('No feedback was sent');
  expect(fetchSpy).not.toHaveBeenCalled();
  expect(xhrSpy).not.toHaveBeenCalled();
  expect(storageSpy).not.toHaveBeenCalled();
});
