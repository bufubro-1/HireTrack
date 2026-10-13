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
  for (const name of ['careers','job','application','submitted','login','overview','requisitions','candidates','assessment','pipeline','interviews','scorecard','review']) {
    navigate(name);
    expect(doc.querySelector('#screen h1')).not.toBeNull();
    expect(doc.querySelector('a[aria-current="page"]')?.getAttribute('href')).toBe(`#${name}`);
  }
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
it('filters illustrative applications by role and stage', () => {
  const { doc } = prototype('candidates');
  change(doc, '#role-filter', 'Frontend Engineer');
  change(doc, '#stage-filter', 'Technical Interview');
  const visible = [...doc.querySelectorAll<HTMLElement>('tbody tr')].filter(row => !row.hidden);
  expect(visible).toHaveLength(1);
  expect(visible[0].textContent).toContain('Sample Candidate C');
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
