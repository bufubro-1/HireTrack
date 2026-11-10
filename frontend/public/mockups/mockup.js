const screen = document.getElementById('screen');
const button = (text, target, secondary = false) => `<a class="button${secondary ? ' secondary' : ''}" href="#${target}">${text}</a>`;
const tag = (text, color = '') => `<span class="tag ${color}">${text}</span>`;
const heading = (title, subtitle, action = '') => `<div class="heading-row"><div><h1>${title}</h1><p class="subtitle">${subtitle}</p></div>${action}</div>`;
const field = (label, value = '', type = 'text') => `<div class="field"><label>${label}<input type="${type}" value="${value}" ${type === 'password' ? 'autocomplete="off"' : ''}></label></div>`;
const stateControl = (label, values, initial = values[0]) => `<label class="screen-state">${label}<select id="state-control">${values.map(value => `<option ${value === initial ? 'selected' : ''}>${value}</option>`).join('')}</select></label>`;
const people = [
  ['Sample Candidate A', 'Frontend Engineer', 'Applied', 'Completed', '13 Oct 2026'],
  ['Sample Candidate B', 'Backend Engineer', 'Screened', 'Uncertain', '12 Oct 2026'],
  ['Sample Candidate C', 'Frontend Engineer', 'Technical Interview', 'Completed', '12 Oct 2026'],
  ['Sample Candidate D', 'QA Engineer', 'Applied', 'Failed', '11 Oct 2026'],
];
function applicationTable() {
  return `<div class="table-wrap"><table><caption class="sr-only">Illustrative applications</caption><thead><tr><th>Candidate</th><th>Role</th><th>Stage</th><th>AI processing</th><th>Received</th><th>Action</th></tr></thead><tbody>${people.map((p,i) => `<tr><td><strong>${p[0]}</strong><small>Application DEMO-0${i+1}</small></td><td>${p[1]}</td><td>${tag(p[2], 'blue')}</td><td>${tag(p[3], ['Uncertain','Failed'].includes(p[3]) ? 'amber' : 'gray')}</td><td>${p[4]}</td><td><a class="text-link" href="#assessment?candidate=${i}" aria-label="Review ${p[0]}">Review candidate →</a></td></tr>`).join('')}</tbody></table></div>`;
}
const screens = {
  careers: () => `<p class="eyebrow">YOUR NEXT CHAPTER</p>${heading('Find a role where you can make a difference.', 'Explore open opportunities. Learn what each role needs before you apply.')}${stateControl('Inspect list state', ['Results','Loading','No results','Service error'])}<div id="list-content"><div class="filters"><label class="sr-only" for="job-search">Search roles</label><input id="job-search" placeholder="Search job titles or skills"><select aria-label="Location"><option>All locations</option><option>Remote</option><option>Istanbul · Hybrid</option></select></div><p class="muted">3 open roles</p>${['Frontend Engineer','Backend Engineer','QA Engineer'].map((role,i) => `<article class="card job-card"><div class="row"><div>${tag('Full-time')}<h2>${role}</h2><p class="muted">${i === 2 ? 'Remote' : 'Istanbul · Hybrid'}</p></div>${button('View role →','job')}</div><div class="chips"><span>${i === 0 ? 'React & TypeScript' : 'Engineering fundamentals'}</span><span>Collaboration</span><span>Quality and reliability</span></div></article>`).join('')}</div>`,
  job: () => `<a class="text-link" href="#careers">← All open roles</a><div style="margin-top:26px">${tag('Full-time')}${heading('Frontend Engineer', 'Istanbul · Hybrid')}</div><div class="grid"><article class="card"><h2>About the role</h2><p class="body">Build accessible web experiences with a collaborative engineering team. Turn product requirements into clear, reliable interfaces and work closely with backend engineers and designers.</p><div class="separator"></div><h2>Required qualifications</h2><ul><li>React and TypeScript</li><li>Accessible HTML and responsive CSS</li><li>Experience integrating REST APIs</li></ul><h2>Preferred qualifications</h2><ul><li>Frontend testing experience</li><li>Client-side state management</li></ul></article><aside class="card"><h2>Ready for your next step?</h2><p class="body">Share your contact details and a PDF resume. No candidate account is required in this proposed flow.</p>${button('Start application','application')}<p class="flow-note">Candidate access method remains a design decision.</p></aside></div>`,
  application: () => applicationScreen(),
  'application-review': () => reviewApplicationScreen(),
  submitted: () => applicationConfirmationScreen(),
  login: () => staffLoginMockup(),
  overview: () => `${heading('Your recruitment overview', 'Keep your open roles and candidate reviews moving.', button('Create opening','requisitions'))}<div class="metrics">${[['Published openings',3],['Applications',4],['Awaiting screening',2],['Technical interviews',1]].map(m => `<div class="card metric"><p>${m[0]}</p><strong>${m[1]}</strong></div>`).join('')}</div><div class="row" style="margin-bottom:18px"><h2>Recent applications</h2><a class="text-link" href="#candidates">View all applications →</a></div>${applicationTable()}<div class="banner" style="margin-top:24px">Processing failures and uncertainty remain visible. Candidate applications are preserved for human review.</div>`,
  requisitions: () => requisitionsMockup(),
  candidates: () => recruiterApplicationsScreen(),
  assessment: () => recruiterAssessmentScreen(),
  pipeline: () => recruiterPipelineScreen(),
  interviews: () => interviewerAssignmentsScreen(),
  scorecard: () => interviewerScorecardScreen(),
  'scorecard-result': () => interviewerScorecardResult(),
  review: () => reviewerScorecardScreen(),
};
function staffLoginMockup() {
  return `<section class="card login"><p class="eyebrow">RECRUITMENT WORKSPACE</p><h1>Welcome back</h1><p class="subtitle">Sign in with your organization account.</p>${stateControl('Inspect authentication state', ['Default','Signing in','Invalid credentials','Session expired','Access denied','Service error'])}<div id="auth-state">${authenticationState('Default')}</div><p class="rating-note">Internal accounts are created by your administrator. No public registration. Design preview only; do not enter real credentials.</p></section>`;
}
function authenticationState(state) {
  const messages = { 'Signing in': 'Signing in…', 'Invalid credentials': 'Sign-in failed. Check your email and password.', 'Session expired': 'Your session ended. Sign in again.', 'Access denied': 'Your role cannot access this workspace.', 'Service error': 'Sign-in is unavailable. Please try again.' };
  return `${state === 'Default' ? '' : `<div class="banner warning" role="${state === 'Signing in' ? 'status' : 'alert'}">${messages[state]}</div>`}${field('Work email','staff@example.test','email')}${field('Password','','password')}${state === 'Signing in' || state === 'Access denied' ? '<button class="button" disabled>Sign in</button>' : button('Preview job management','requisitions')}${button('Preview interviewer workspace','interviews',true)}<p class="rating-note">Navigation only. No authentication request or password storage.</p>`;
}
function requisitionsMockup() {
  return `${heading('Job openings', 'Create a draft, then publish it through a separate authorized action.')}${stateControl('Inspect job management state', ['Draft form','Loading','Empty','Draft saved','Published','Session expired','Access denied','Validation rejected','Service error'])}<div id="requisition-state">${requisitionState('Draft form')}</div>`;
}
function requisitionState(state) {
  const messages = { Loading: 'Loading jobs…', Empty: 'No job openings yet.', 'Draft saved': 'Draft saved. It is not public until published.', Published: 'Job published. Only published openings appear publicly.', 'Session expired': 'Your session ended. Sign in again.', 'Access denied': 'You do not have permission to manage job openings.', 'Validation rejected': 'The server rejected this draft or publication. Check the fields and refresh the job list.', 'Service error': 'The action could not be completed. Check the list before retrying; a previous request may have reached the server.' };
  if (state !== 'Draft form') return `<section class="card"><div class="banner ${['Access denied','Validation rejected','Service error'].includes(state) ? 'warning' : ''}" role="${['Session expired','Access denied','Validation rejected','Service error'].includes(state) ? 'alert' : 'status'}">${messages[state]}</div>${state === 'Session expired' ? button('Sign in again','login') : state === 'Access denied' || state === 'Loading' ? '' : button('Refresh layout','requisitions',true)}${state === 'Draft saved' ? `<h2>Frontend Engineer</h2>${tag('Draft')}<button class="button" data-notice="Publication preview only. No job was published.">Publish job</button>` : ''}</section>`;
  return `<div class="grid"><section class="card">${field('Job title','Frontend Engineer')}${field('Location','Remote')}${field('Employment type','Full-time')}<div class="field"><label>Job description<textarea rows="4">Build accessible, reliable web experiences with a collaborative team.</textarea></label></div><div class="field"><label>Required qualifications<textarea rows="3">React and TypeScript</textarea></label><small>One per line. Up to 30 items, 200 characters each.</small></div><div class="field"><label>Preferred qualifications<textarea rows="2">Frontend testing</textarea></label></div><button class="button" data-notice="Draft-save preview only. No job was saved.">Save draft</button></section><aside class="card"><h2>Publication checklist</h2><ul><li>Save a validated draft first</li><li>Publish from the draft list</li><li>Only published jobs appear publicly</li></ul><p class="rating-note">Recruiter/administrator management only in the current API slice. Manager resource scope awaits shared review. Live editing and closing are not part of this increment. State selectors illustrate outcomes; they never call an API or persist data.</p></aside></div>`;
}
function completedAssessment() {
  return `<div class="row"><h2>AI-assisted assessment</h2>${tag('Advisory only')}</div><div class="score-number">82 <span style="font-size:15px;color:#78918c">/ 100</span></div><p class="rating-note">Illustrative fit rating — not calculated from a resume and not a hiring recommendation.</p><div class="progress"><span></span></div><h3>Why this rating?</h3><p class="body">This example illustrates matching evidence against required and preferred qualifications for the selected role. Verify each claim against the resume.</p><h3>Qualification gaps</h3><ul><li>Evidence for one required qualification needs further verification.</li><li>Depth of experience for a preferred qualification needs verification.</li></ul><div class="banner warning">Uncertainty: experience depth cannot be confirmed from the resume alone. Review with the candidate.</div>`;
}
function recruiterApplicationsScreen() {
  return `${heading('Applications', 'Review applicants within your permission scope.')}
    <div class="banner">AI supports review. A failed or uncertain analysis does not mean an unsuitable candidate.</div>
    <div class="filters"><label class="filter-label">Role<select id="role-filter"><option>All roles</option><option>Frontend Engineer</option><option>Backend Engineer</option><option>QA Engineer</option></select></label><label class="filter-label">Stage<select id="stage-filter"><option>All stages</option><option>Applied</option><option>Screened</option><option>Technical Interview</option><option>Offer</option><option>Rejected</option></select></label><span class="muted">Newest first · not ranked by AI</span></div>
    <p id="application-count" class="rating-note" role="status">4 applications</p><div id="applications-content">${applicationTable()}</div><section id="no-applications" class="card center" hidden><h2>No matching applications</h2><p class="body">Try another role or stage.</p><button class="button secondary" data-clear-applications>Clear filters</button></section>`;
}
function assessmentState(state) {
  if (state === 'Completed') return completedAssessment();
  const copy = { Pending: 'Resume analysis is queued. Human review can continue.', Processing: 'Resume analysis is in progress. No assessment is available yet.', Failed: 'Resume processing failed. The application is preserved; review the resume manually.', Uncertain: 'The assessment requires verification. A reliable fit rating is unavailable in this example.' };
  return `<h2>AI-assisted assessment</h2>${tag('Advisory only')}${tag(state,'amber')}<p class="body">${copy[state]}</p><div class="banner warning">Do not infer candidate suitability from a processing state. No automatic decision or pipeline transition occurs.</div>`;
}
function recruiterAssessmentScreen() {
  const person = people[selectedCandidate];
  if (!person) return `${heading('Application not found', 'Choose an available sample application.')}${button('Back to applications','candidates',true)}`;
  const [name, role, stage, state, received] = person;
  return `<a class="text-link" href="#candidates">← Back to applications</a>${heading(name, `${role} · Application DEMO-0${selectedCandidate + 1}`, tag(stage,'blue'))}${stateControl('Inspect AI processing state', ['Completed','Pending','Processing','Failed','Uncertain'], state)}<div class="grid"><div class="stack"><section class="card"><h2>Candidate profile</h2><p class="body">${state === 'Completed' ? 'Illustrative frontend experience using React, TypeScript, and REST APIs. Verify experience depth against the resume and interview evidence.' : state === 'Failed' ? 'A structured profile could not be produced in this example. The resume remains available for manual review.' : 'Extracted qualifications need verification against the role. No complete profile is asserted in this sample.'}</p><p class="rating-note">Profile and assessment refer to this application and role only.</p></section><section id="assessment-content" class="card">${assessmentState(state)}</section><section class="card"><h2>Human review</h2><p class="body">Read the resume, job requirements, and interview evidence before deciding the next step.</p>${button('Review pipeline actions', `pipeline?candidate=${selectedCandidate}`, true)}<p class="rating-note">Only recruiters and relevant hiring managers can initiate permitted transitions. Administrators and AI services cannot.</p></section></div><aside class="stack"><section class="card"><h2>Application information</h2><p class="body"><strong>${name}</strong><br>candidate-${selectedCandidate + 1}@example.com</p><dl class="application-summary"><div><dt>Role</dt><dd>${role}</dd></div><div><dt>Current stage</dt><dd>${stage}</dd></div><div><dt>Received</dt><dd>${received}</dd></div><div><dt>Resume</dt><dd>sample-resume-${selectedCandidate + 1}.pdf</dd></div></dl></section><section class="card"><h2>Traceability</h2><div class="timeline"><div><strong>Application created</strong>DEMO-0${selectedCandidate + 1} · synthetic candidate submission</div><div><strong>AI processing: ${state}</strong>Illustrative processing record</div></div><details class="audit-details"><summary>Processing metadata</summary><p class="rating-note">Application: DEMO-0${selectedCandidate + 1}<br>Model: design-example-v1<br>Assessment data: fictional<br>No raw prompts, tokens, or provider responses.</p></details></section></aside></div>`;
}
const transitionTargets = { Applied: ['Screened','Rejected'], Screened: ['Technical Interview','Rejected'], 'Technical Interview': ['Offer','Rejected'], Offer: [], Rejected: [] };
function recruiterPipelineScreen() {
  const index = people[selectedCandidate] ? selectedCandidate : 0;
  return `${heading('Recruitment pipeline', 'All roles · human-initiated transitions only.')}<div class="banner">Offer and Rejected require an explicit authorized human decision. AI never moves a card or rejects an applicant.</div><div class="kanban">${Object.keys(transitionTargets).map(stage => { const count = people.filter(person=>person[2]===stage).length; return `<section class="column"><h2>${stage}<span>${count}</span></h2>${people.map((person,i)=>person[2]===stage ? `<article class="candidate-tile"><h3>${person[0]}</h3><p>${person[1]}<br>AI processing: ${person[3]}</p><a class="text-link" href="#assessment?candidate=${i}">Review candidate →</a></article>` : '').join('')}${count ? '' : '<p class="empty">No applicants in this stage</p>'}</section>`; }).join('')}</div><section class="card" style="margin-top:22px"><h2>Review a proposed transition</h2><p class="rating-note">Actor preview: recruiter. The backend must verify the human identity and application scope.</p><div class="filters"><label class="filter-label">Candidate<select id="transition-person">${people.map((person,i)=>`<option value="${i}" ${i===index ? 'selected' : ''}>${person[0]} · ${person[2]}</option>`).join('')}</select></label><label class="filter-label">Target stage<select id="transition-target">${transitionTargets[people[index][2]].map(stage=>`<option>${stage}</option>`).join('')}</select></label></div><div class="field"><label>Reason (optional)<textarea rows="2" placeholder="Record context for the human decision"></textarea></label></div><button class="button" data-review-transition>Review proposed change</button><div id="transition-preview" aria-live="polite"></div><p class="rating-note">This prototype does not move cards or send notifications. Invalid or denied requests in the product must retain the original stage. Offer and Rejected are terminal stages in the proposed workflow.</p></section>`;
}
function assignmentContent(state) {
  if (state !== 'Assigned') return `<section class="card center"><h2>${state === 'Access denied' ? 'Access restricted' : 'No assigned interviews'}</h2><p class="body">${state === 'Access denied' ? 'You can only review candidates assigned to you. This preview does not grant access.' : 'Assigned interviews will appear here when a recruiter adds you.'}</p></section>`;
  return `<article class="card"><div class="row"><div>${tag('Technical Interview','blue')}<h2 style="margin-top:16px">Sample Candidate C</h2><p class="muted">Frontend Engineer · Application DEMO-03</p></div>${button('Open scorecard','scorecard')}</div><dl class="application-summary"><div><dt>Assigned interviewer</dt><dd>Sample Interviewer</dd></div><div><dt>Assignment</dt><dd>Active · illustrative assignment</dd></div><div><dt>Scorecard</dt><dd>Not submitted</dd></div></dl><p class="body">Review the role criteria and record evidence from the interview. Only this assigned candidate is shown.</p><p class="rating-note">No interview date, meeting link, or other reviewer feedback is invented.</p></article>`;
}
function interviewerAssignmentsScreen() {
  return `${heading('Your assigned interviews','Prepare structured feedback for candidates assigned to you.')}${stateControl('Inspect assignment state',['Assigned','No assignments','Access denied'])}<div class="banner">Interviewers provide evidence. They cannot issue offers, reject applicants, or move pipeline cards.</div><div id="assignment-content">${assignmentContent('Assigned')}</div>`;
}
function interviewerScorecardScreen() {
  return `<a class="text-link" href="#interviews">← Assigned interviews</a>${heading('Interview scorecard','Sample Candidate C · Frontend Engineer · DEMO-03',tag('Technical Interview','blue'))}${stateControl('Inspect form state',['Default','Validation errors','Submitting','Submitted','Submission error','Access denied','Stage changed'])}<div id="scorecard-message" aria-live="polite"></div><div class="grid"><section class="card"><fieldset id="scorecard-fields"><legend>Structured evaluation</legend><p class="rating-note">Criterion names, required fields, and rating scale await Efe/Oğuzhan agreement. These are layout placeholders, not an approved rubric.</p>${['1','2','3'].map(n=>`<div class="rating-grid"><div><strong>Criterion ${n}</strong><small>Definition pending shared scorecard schema.</small></div><span class="tag gray">Rating pending</span></div>`).join('')}<div class="field" style="margin-top:24px"><label for="scorecard-feedback">Written feedback <span aria-hidden="true">*</span></label><textarea id="scorecard-feedback" rows="5" required placeholder="Describe job-relevant strengths, gaps, and supporting evidence."></textarea><small>Required. Use fictional examples in this prototype.</small></div><div class="field"><label for="scorecard-limitations">Uncertainty or limitations (optional)</label><textarea id="scorecard-limitations" rows="2" placeholder="Explain what you could not assess; do not convert missing evidence into a zero rating."></textarea></div><div class="form-buttons"><button type="button" class="button secondary" data-notice="Scorecard submission is illustrated only. No feedback was sent.">Preview submission check</button>${button('Preview submission result','scorecard-result')}</div></fieldset><p class="flow-note">Navigation uses fixed samples; typed feedback is never transferred, saved, or submitted.</p></section><aside class="stack"><section class="card"><h2>Assignment context</h2><p class="body"><strong>Sample Candidate C</strong><br>Frontend Engineer<br>Sample Interviewer</p>${tag('Active assignment')}<p class="rating-note">Only assigned interviewers can submit. Assignment and current application stage must be checked again by the backend.</p></section><section class="card"><h2>Evidence, not a decision</h2><ul><li>Use job-relevant observations</li><li>Distinguish facts from uncertainty</li><li>Do not include unrelated personal information</li><li>No automatic hiring recommendation</li></ul></section></aside></div>`;
}
function updateScorecardState(state) {
  const messages = {
    'Validation errors':'Complete written feedback and all rating fields required by the agreed schema. No submission occurred.',
    Submitting:'Submitting scorecard… Wait for confirmation before trying again.',
    Submitted:'Illustrative submitted state. Feedback is linked to the interviewer and application. No hiring decision was made.',
    'Submission error':'Your feedback was not submitted. Keep your draft visible and allow a retry.',
    'Access denied':'Your assignment is no longer active. Submission is blocked; ask the recruiter to review access.',
    'Stage changed':'This application is no longer in Technical Interview. Submission is blocked pending a current-stage check.',
  };
  document.getElementById('scorecard-message').innerHTML = state === 'Default' ? '' : `<p class="banner ${['Validation errors','Submission error','Access denied','Stage changed'].includes(state) ? 'error' : ''}" role="status">${messages[state]}</p>`;
  const locked = ['Submitting','Submitted','Access denied','Stage changed'].includes(state);
  document.getElementById('scorecard-fields').disabled = locked;
  document.querySelectorAll('#scorecard-fields a').forEach(link=>{ if (locked) { link.removeAttribute('href'); link.setAttribute('aria-disabled','true'); } else { link.setAttribute('href','#scorecard-result'); link.removeAttribute('aria-disabled'); } });
  const feedback = document.getElementById('scorecard-feedback');
  if (state === 'Validation errors') { feedback.setAttribute('aria-invalid','true'); feedback.setAttribute('aria-describedby','scorecard-message'); }
  else { feedback.removeAttribute('aria-invalid'); feedback.removeAttribute('aria-describedby'); }
}
function interviewerScorecardResult() {
  return `${heading('Scorecard submission result','Sample Candidate C · Frontend Engineer')}<section class="card confirmation-card center"><div class="success-icon" aria-hidden="true">✓</div><h2>Scorecard submitted</h2><p class="body">Your feedback has been linked to this application in the illustrated success state.</p><dl class="application-summary"><div><dt>Application</dt><dd>DEMO-03 · Sample Candidate C</dd></div><div><dt>Interviewer</dt><dd>Sample Interviewer</dd></div><div><dt>Submission time</dt><dd>16 October 2026 · 12:00 UTC · fictional</dd></div></dl><div class="banner">The application remains in Technical Interview. Submitting a scorecard does not change its stage or make a hiring decision.</div>${button('Back to assigned interviews','interviews',true)}<p class="rating-note">Prototype result only. No feedback was sent, no record was saved, and no notification was created. Editing/resubmission policy requires team agreement.</p></section>`;
}
function reviewerScorecardScreen() {
  return `${heading('Interview evidence','Sample Candidate C · Frontend Engineer · DEMO-03')}<div class="grid"><section class="card"><div class="row"><div><h2>Sample Interviewer</h2><p class="muted">Submitted 16 October 2026 · 12:00 UTC · fictional</p></div>${tag('Submitted')}</div><div class="separator"></div><h2>Structured ratings</h2><p class="rating-note">Rubric and numerical scale are pending. These labels illustrate presentation only; they are not real ratings.</p>${[['Criterion 1','Rating pending'],['Criterion 2','Rating pending'],['Criterion 3','Not assessed']].map(row=>`<div class="rating-grid"><span>${row[0]}</span><strong>${row[1]}</strong></div>`).join('')}<h2 style="margin-top:26px">Written feedback</h2><p class="body">The sample candidate described their approach clearly and identified trade-offs in component design. Further evidence is needed for production accessibility testing.</p><h3>Uncertainty and limitations</h3><p class="body">One criterion was not assessed in this example.</p><div class="banner warning">Not assessed does not mean zero. No aggregate or hiring threshold is inferred.</div></section><aside class="card"><h2>Authorized review</h2><p class="body">Recruiters and relevant hiring managers combine interview evidence with the resume and job requirements.</p>${button('View this candidate','assessment?candidate=2',true)}<p class="body">Offer and rejection remain separate authorized human actions.</p><p class="rating-note">Administrator assignment/review scope, rubric, and correction policy still need Efe/Oğuzhan agreement. The prototype grants no access.</p></aside></div>`;
}
function applicationSteps(active) {
  return `<ol class="application-steps" aria-label="Application progress">${['Contact & resume', 'Review', 'Confirmation'].map((step, index) => `<li${index === active ? ' aria-current="step"' : ''}><span>${index + 1}</span>${step}</li>`).join('')}</ol>`;
}
function applicationScreen() {
  return `<a class="text-link" href="#job">← Back to role</a>${heading('Apply for Frontend Engineer', 'Share your contact details and choose your PDF resume.')}${applicationSteps(0)}${stateControl('Inspect form state', ['Default','Validation errors'])}<div class="grid"><section class="card" id="application-body">${applicationFields('Default')}</section><aside class="card"><h2>Your application</h2><p class="body"><strong>Frontend Engineer</strong><br>Istanbul · Hybrid · Full-time</p><div class="separator"></div><h3>Only the essentials</h3><p class="body">Name, email, an optional phone number, and your PDF resume. You can review everything before submitting.</p><h3>People make the decisions</h3><p class="body">The recruitment team reviews applications. AI may assist their review but never makes a hiring decision.</p><div class="banner">Design preview only. Use fictional details. No file is accessed and nothing is submitted or saved.</div></aside></div>`;
}
function applicationFields(state) {
  const invalid = state === 'Validation errors';
  return `<h2>Contact details</h2>${invalid ? '<p class="banner error" role="alert">Check the highlighted fields before continuing.</p>' : ''}<div class="field"><label for="mockup-name">Full name <span aria-hidden="true">*</span></label><input id="mockup-name" value="${invalid ? '' : 'Sample Candidate A'}" required maxlength="160" autocomplete="off" ${invalid ? 'aria-invalid="true" aria-describedby="name-error"' : ''}>${invalid ? '<small class="error-text" id="name-error">Enter your full name.</small>' : ''}</div><div class="field"><label for="mockup-email">Email address <span aria-hidden="true">*</span></label><input id="mockup-email" type="email" value="${invalid ? 'not-an-email' : 'candidate@example.com'}" required maxlength="254" autocomplete="off" ${invalid ? 'aria-invalid="true" aria-describedby="email-error"' : ''}>${invalid ? '<small class="error-text" id="email-error">Enter a valid email address.</small>' : ''}</div>${field('Phone number (optional)', '', 'tel')}<div class="separator"></div><h2>Resume <span aria-hidden="true">*</span></h2><div class="upload-box"><strong>sample-resume.pdf</strong><p class="muted">Illustrative selection · PDF</p><button type="button" class="button secondary" data-notice="File selection is a visual example. This mockup does not open or upload files.">Change PDF</button></div><p class="rating-note">PDF only. The final upload limit will be shown here once the shared API contract is aligned.</p><div class="form-buttons"><a class="button secondary" href="#job">Back to role</a>${invalid ? '<button class="button" disabled>Review application</button>' : button('Review application →', 'application-review')}</div><p class="flow-note">Fields marked * are required. The preview uses fixed sample details on the review screen.</p>`;
}
function reviewApplicationScreen() {
  return `${heading('Review your application', 'Check your details before the final submission.')}${applicationSteps(1)}${stateControl('Inspect submission state', ['Ready','Submitting','Submission error','Upload error'])}<div class="grid"><section class="card"><div class="row"><h2>Contact & resume</h2><a class="text-link" href="#application">Edit details</a></div><dl class="application-summary"><div><dt>Role</dt><dd>Frontend Engineer</dd></div><div><dt>Full name</dt><dd>Sample Candidate A</dd></div><div><dt>Email</dt><dd>candidate@example.com</dd></div><div><dt>Phone</dt><dd>Not provided</dd></div><div><dt>PDF resume</dt><dd>sample-resume.pdf</dd></div></dl><div id="review-state">${applicationReviewState('Ready')}</div></section><aside class="card"><h2>Before you submit</h2><p class="body">Make sure your contact information is correct and your resume matches this application.</p><p class="body">After submission, the application begins in Applied. Resume processing follows; hiring decisions remain with the recruitment team.</p><div class="banner">Illustrative review only. These are fixed fictional details. No application or upload is sent.</div></aside></div>`;
}
function applicationReviewState(state) {
  if (state === 'Submitting') return '<p class="banner" role="status">Submitting application and uploading resume…</p><button class="button" disabled>Please wait…</button>';
  if (state === 'Submission error') return `<p class="banner error" role="alert">We could not confirm your submission. Your details remain visible. A retry must first check whether an application was already created.</p><button class="button" data-notice="Recovery preview only. No duplicate application is created and no request is sent.">Check submission and retry</button>`;
  if (state === 'Upload error') return `<p class="banner error" role="alert">Application created, but your resume upload did not finish. Keep this application and retry only the upload.</p>${tag('Applied','blue')}<p class="body">Your selected sample PDF remains available in this illustrated flow.</p><button class="button" data-notice="Upload retry preview. The existing application is reused; no new application or network request is made.">Retry resume upload</button>`;
  return `<div class="form-buttons">${button('Edit details', 'application', true)}${button('Submit application', 'submitted')}</div><p class="rating-note">This button opens the sample confirmation screen only.</p>`;
}
function applicationConfirmationScreen() {
  return `${heading('Application confirmation', 'Your next step starts here.')}${applicationSteps(2)}<section class="card confirmation-card center"><div class="success-icon" aria-hidden="true">✓</div><h2>Application received</h2><p class="subtitle">Frontend Engineer</p>${tag('Applied', 'blue')}<p class="body">Your application and PDF resume have been received in this illustrative success state. The recruitment team will review your information and notify you about relevant status changes.</p><div class="banner">A resume-processing issue will not remove your application. AI does not decide your outcome.</div>${button('Explore other roles', 'careers', true)}<p class="rating-note">Design preview only. No real application, file upload, or confirmation email was created.</p></section>`;
}
let activeScreen = '';
let selectedCandidate = 0;
function render() {
  const [requested = 'careers', query = ''] = (location.hash.slice(1) || 'careers').split('?');
  const candidateParam = new URLSearchParams(query).get('candidate');
  selectedCandidate = candidateParam === null ? 0 : /^\d+$/.test(candidateParam) ? Number(candidateParam) : -1;
  activeScreen = Object.hasOwn(screens, requested) ? requested : 'careers';
  screen.innerHTML = screens[activeScreen]();
  document.querySelectorAll('.sidebar nav a').forEach(link => { const active = link.hash === `#${activeScreen}`; link.classList.toggle('active', active); if (active) link.setAttribute('aria-current','page'); else link.removeAttribute('aria-current'); });
  document.getElementById('persona').textContent = ['careers','job','application','application-review','submitted'].includes(activeScreen) ? 'Candidate portal / Public experience' : ['interviews','scorecard','scorecard-result'].includes(activeScreen) ? 'Interviewer workspace / Assigned access' : 'Recruitment workspace / Authorized staff';
  document.title = `HireTrack mockup — ${screen.querySelector('h1')?.textContent || activeScreen}`;
  window.scrollTo(0,0);
  screen.focus({preventScroll:true});
}
document.addEventListener('click', event => {
  if (event.target.closest('[data-clear-applications]')) { document.getElementById('role-filter').value = 'All roles'; document.getElementById('stage-filter').value = 'All stages'; filterApplications(); }
  if (event.target.closest('[data-review-transition]')) {
    const person = people[Number(document.getElementById('transition-person').value)];
    const target = document.getElementById('transition-target').value;
    const preview = document.getElementById('transition-preview');
    preview.className = 'banner warning';
    preview.textContent = `Human review preview: ${person[0]} · ${person[2]} → ${target}. This is not a saved change; no decision, audit event, or notification was created.`;
  }
  const link = event.target.closest('a[href^="#"]');
  if (link && link.hash === location.hash && link.hash !== '#screen') { event.preventDefault(); render(); }
  const notice = event.target.closest('[data-notice]');
  if (!notice) return;
  document.getElementById('interaction-notice')?.remove();
  const message = document.createElement('div'); message.id = 'interaction-notice'; message.className = 'banner'; message.setAttribute('role','status'); message.textContent = notice.dataset.notice;
  notice.parentElement.append(message);
});
function filterApplications() {
  const role = document.getElementById('role-filter').value;
  const stage = document.getElementById('stage-filter').value;
  const rows = [...document.querySelectorAll('#applications-content tbody tr')];
  rows.forEach(row => { row.hidden = (role !== 'All roles' && row.children[1].textContent !== role) || (stage !== 'All stages' && row.children[2].textContent !== stage); });
  const count = rows.filter(row=>!row.hidden).length;
  document.getElementById('application-count').textContent = `${count} ${count === 1 ? 'application' : 'applications'}`;
  document.getElementById('no-applications').hidden = count !== 0;
}
document.addEventListener('change', event => {
  if (event.target.id === 'transition-person') {
    const stage = people[Number(event.target.value)][2];
    document.getElementById('transition-target').innerHTML = transitionTargets[stage].map(target=>`<option>${target}</option>`).join('');
    document.getElementById('transition-preview').textContent = '';
  }
  if (event.target.id === 'transition-target') document.getElementById('transition-preview').textContent = '';
  if (['role-filter','stage-filter'].includes(event.target.id)) {
    filterApplications();
  }
  if (event.target.id !== 'state-control') return;
  const value = event.target.value;
  if (activeScreen === 'login') document.getElementById('auth-state').innerHTML = authenticationState(value);
  if (activeScreen === 'requisitions') document.getElementById('requisition-state').innerHTML = requisitionState(value);
  if (activeScreen === 'assessment') document.getElementById('assessment-content').innerHTML = assessmentState(value);
  if (activeScreen === 'application') document.getElementById('application-body').innerHTML = applicationFields(value);
  if (activeScreen === 'application-review') document.getElementById('review-state').innerHTML = applicationReviewState(value);
  if (activeScreen === 'scorecard') updateScorecardState(value);
  if (activeScreen === 'interviews') document.getElementById('assignment-content').innerHTML = assignmentContent(value);
  if (activeScreen === 'careers') document.getElementById('list-content').innerHTML = value === 'Results' ? screens.careers().split('<div id="list-content">')[1].slice(0,-6) : `<section class="card center"><h2>${{'Loading':'Loading opportunities…','No results':'No matching roles','Service error':'Job openings could not be loaded'}[value]}</h2><p class="body">${value === 'Service error' ? 'Please try again. No technical secrets are shown.' : value === 'No results' ? 'Adjust your search or clear the filters.' : 'Please wait while published roles are retrieved.'}</p>${value === 'Service error' ? button('Retry layout','careers',true) : ''}</section>`;
});
document.addEventListener('input', event => {
  if (event.target.id !== 'job-search') return;
  const query = event.target.value.trim().toLowerCase();
  document.querySelectorAll('#list-content .job-card').forEach(card => { card.hidden = !card.textContent.toLowerCase().includes(query); });
});
window.addEventListener('hashchange',render);
render();
