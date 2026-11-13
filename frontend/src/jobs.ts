import axios from 'axios';
import { create } from 'zustand';
export type Job = {
  id: string; title: string; description: string; location: string; employment_type: string;
  qualifications: { required?: string[]; preferred?: string[] };
  status: 'draft' | 'published' | 'closed'; created_at: string; updated_at: string;
};
export const demoJobs: Job[] = [
  { id: 'demo-frontend', title: 'Frontend Engineer', location: 'Istanbul · Hybrid', employment_type: 'Full-time', description: 'Build accessible web experiences with a collaborative engineering team. You will turn product requirements into reliable interfaces and work closely with backend engineers and designers.', qualifications: { required: ['React and TypeScript', 'Accessible HTML and responsive CSS', 'Working with REST APIs'], preferred: ['Frontend testing experience', 'Experience with client-side state management'] }, status: 'published', created_at: '2026-10-07T09:00:00Z', updated_at: '2026-10-07T09:00:00Z' },
  { id: 'demo-backend', title: 'Backend Engineer', location: 'Ankara · Hybrid', employment_type: 'Full-time', description: 'Develop secure, well-documented APIs and data services. Collaborate with frontend and quality engineers to deliver dependable software and protect user data.', qualifications: { required: ['Python and REST API development', 'Database modeling', 'Authentication and authorization fundamentals'], preferred: ['FastAPI experience', 'MongoDB experience'] }, status: 'published', created_at: '2026-10-06T09:00:00Z', updated_at: '2026-10-06T09:00:00Z' },
  { id: 'demo-qa', title: 'QA Engineer', location: 'Remote', employment_type: 'Full-time', description: 'Help teams ship dependable software through thoughtful test planning and automation. Investigate failures and build coverage for important user journeys.', qualifications: { required: ['Test planning and defect reporting', 'Automated testing fundamentals'], preferred: ['API testing experience', 'BDD experience'] }, status: 'published', created_at: '2026-10-05T09:00:00Z', updated_at: '2026-10-05T09:00:00Z' },
];
export const mockMode = import.meta.env.VITE_USE_MOCKS !== 'false';
export const useDemoJobs = create<{ jobs: Job[] }>(() => ({ jobs: [...demoJobs] }));
export function resetDemoJobs() { useDemoJobs.setState({ jobs: [...demoJobs] }); }
export function saveDemoJob(input: Omit<Job, 'id' | 'status' | 'created_at' | 'updated_at'>, id?: string) {
  if (!mockMode) throw new Error('Demo changes are disabled in live mode');
  const existing = id ? useDemoJobs.getState().jobs.find(job => job.id === id) : undefined;
  if (id && !existing) throw new Error('Job not found');
  const now = new Date().toISOString();
  const job: Job = { ...input, id: existing?.id || `demo-${crypto.randomUUID()}`, status: existing?.status || 'draft', created_at: existing?.created_at || now, updated_at: now };
  useDemoJobs.setState(state => ({ jobs: existing ? state.jobs.map(item => item.id === job.id ? job : item) : [job, ...state.jobs] }));
  return job;
}
export function changeDemoJobStatus(id: string, status: 'published' | 'closed') {
  if (!mockMode) throw new Error('Demo changes are disabled in live mode');
  const job = useDemoJobs.getState().jobs.find(item => item.id === id);
  if (!job || (status === 'published' && job.status !== 'draft') || (status === 'closed' && job.status !== 'published')) throw new Error('Invalid job state change');
  useDemoJobs.setState(state => ({ jobs: state.jobs.map(item => item.id === id ? { ...item, status, updated_at: new Date().toISOString() } : item) }));
}
const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/v1', timeout: 10000 });
export async function listJobs(signal: AbortSignal): Promise<Job[]> {
  if (mockMode) return useDemoJobs.getState().jobs.filter(job => job.status === 'published');
  const { data } = await api.get<{ items: Job[]; next_cursor?: string | null }>('/jobs', { signal });
  const items = [...data.items];
  let cursor = data.next_cursor;
  const seen = new Set<string>();
  while (cursor) {
    if (seen.has(cursor)) throw new Error('Repeated pagination cursor');
    seen.add(cursor);
    const page = await api.get<{ items: Job[]; next_cursor?: string | null }>('/jobs', { signal, params: { cursor } });
    items.push(...page.data.items);
    cursor = page.data.next_cursor;
  }
  return items.filter(job => job.status === 'published');
}
export async function getJob(id: string, signal: AbortSignal): Promise<Job> {
  if (mockMode) {
    const job = useDemoJobs.getState().jobs.find(item => item.id === id && item.status === 'published');
    if (!job) throw new Error('Job not found');
    return job;
  }
  const { data } = await api.get<Job>(`/jobs/${encodeURIComponent(id)}`, { signal });
  if (data.status !== 'published') throw new Error('Job not found');
  return data;
}
