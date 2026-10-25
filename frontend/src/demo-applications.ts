export type Stage = 'Applied' | 'Screened' | 'Technical Interview' | 'Offer' | 'Rejected';
export type ProcessingState = 'pending' | 'processing' | 'completed' | 'failed' | 'uncertain';
export type DemoApplication = { id: string; name: string; jobId: string; stage: Stage; received: string; processing: ProcessingState; interviewerIds: string[] };
export const demoApplications: DemoApplication[] = [
  { id: 'demo-app-1', name: 'Sample Candidate A', jobId: 'demo-frontend', stage: 'Applied', received: '2026-10-08', processing: 'completed', interviewerIds: [] },
  { id: 'demo-app-2', name: 'Sample Candidate B', jobId: 'demo-backend', stage: 'Screened', received: '2026-10-07', processing: 'uncertain', interviewerIds: [] },
  { id: 'demo-app-3', name: 'Sample Candidate C', jobId: 'demo-frontend', stage: 'Technical Interview', received: '2026-10-07', processing: 'completed', interviewerIds: ['demo-interviewer'] },
  { id: 'demo-app-4', name: 'Sample Candidate D', jobId: 'demo-qa', stage: 'Applied', received: '2026-10-06', processing: 'failed', interviewerIds: [] },
];
export async function getDemoApplication(id: string, signal: AbortSignal): Promise<DemoApplication | undefined> {
  if (signal.aborted) return undefined;
  return demoApplications.find(application => application.id === id);
}
