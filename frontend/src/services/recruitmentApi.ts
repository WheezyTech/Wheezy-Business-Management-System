
import api from "../lib/api";

const BASE = "/recruitment";

export interface JobPosting {
  id: string;
  company: string;
  department?: string | null;
  position?: string | null;
  title: string;
  slug: string;
  reference_number: string;
  employment_type: string;
  work_mode: string;
  location: string;
  summary: string;
  description: string;
  responsibilities: string;
  requirements: string;
  qualifications: string;
  salary_min?: string | number | null;
  salary_max?: string | number | null;
  salary_currency: string;
  salary_visible: boolean;
  vacancies: number;
  application_deadline?: string | null;
  status: string;
  is_public: boolean;
  published_at?: string | null;
  created_at: string;
}

export interface Applicant {
  id: string;
  first_name: string;
  last_name: string;
  other_names?: string;
  full_name?: string;
  email: string;
  phone: string;
  alternative_phone?: string;
  address?: string;
  country?: string;
  linkedin_url?: string;
  portfolio_url?: string;
}

export interface JobApplication {
  id: string;
  application_number: string;
  company: string;
  job: string;
  job_title?: string;
  applicant: string;
  applicant_details?: Applicant;
  cover_letter?: string;
  source?: string;
  status: string;
  applied_at: string;
  reviewed_at?: string | null;
  internal_notes?: string;
  rejection_reason?: string;
  stage_history?: Array<{
    id: string;
    previous_status?: string;
    new_status: string;
    notes?: string;
    changed_at: string;
    changed_by?: string | null;
  }>;
}

export interface Interview {
  id: string;
  application: string;
  application_number?: string;
  applicant_name?: string;
  interview_round: number;
  title: string;
  scheduled_at: string;
  duration_minutes: number;
  mode: string;
  location?: string;
  meeting_link?: string;
  status: string;
  instructions?: string;
  panel_members?: Array<{
    id: string;
    interviewer: string;
    interviewer_name?: string;
    is_lead: boolean;
    confirmed_at?: string | null;
  }>;
}

export interface InterviewFeedback {
  id: string;
  interview: string;
  interviewer: string;
  interviewer_name?: string;
  score: number;
  recommendation: string;
  strengths?: string;
  concerns?: string;
  comments?: string;
  submitted_at?: string;
}

export interface JobOffer {
  id: string;
  application: string;
  application_number?: string;
  applicant_name?: string;
  job_title: string;
  employment_type: string;
  salary_amount: string | number;
  currency: string;
  start_date: string;
  expiry_date?: string | null;
  terms?: string;
  status: string;
  sent_at?: string | null;
  accepted_at?: string | null;
}

export interface RecruitmentOnboarding {
  id: string;
  application: string;
  application_number?: string;
  employee?: string | null;
  employee_name?: string;
  status: string;
  completed_at?: string | null;
  notes?: string;
}

export interface ListResponse<T> {
  results: T[];
  count?: number;
  next?: string | null;
  previous?: string | null;
}

export interface PublicApplicationPayload {
  first_name: string;
  last_name: string;
  other_names?: string;
  email: string;
  phone: string;
  alternative_phone?: string;
  address?: string;
  country?: string;
  linkedin_url?: string;
  portfolio_url?: string;
  cover_letter?: string;
  resume: File;
  consent_given: boolean;
  privacy_notice_version: string;
}

function list<T>(data: T[] | ListResponse<T>): T[] {
  return Array.isArray(data) ? data : data.results ?? [];
}

// Internal vacancies
export async function getRecruitmentJobs(params?: Record<string, unknown>) {
  const response = await api.get(`${BASE}/jobs/`, { params });
  return list<JobPosting>(response.data);
}

export async function createRecruitmentJob(payload: Partial<JobPosting>) {
  const response = await api.post(`${BASE}/jobs/`, payload);
  return response.data as JobPosting;
}

export async function updateRecruitmentJob(
  id: string,
  payload: Partial<JobPosting>
) {
  const response = await api.patch(`${BASE}/jobs/${id}/`, payload);
  return response.data as JobPosting;
}

export async function performJobAction(
  id: string,
  action: "submit" | "publish" | "close"
) {
  const response = await api.post(`${BASE}/jobs/${id}/${action}/`);
  return response.data;
}

// Public careers vacancies
export async function getPublicJobs(params?: Record<string, unknown>) {
  const response = await api.get(`${BASE}/public/jobs/`, { params });
  return list<JobPosting>(response.data);
}

export async function getPublicJob(slug: string) {
  const response = await api.get(`${BASE}/public/jobs/${slug}/`);
  return response.data as JobPosting;
}

// Applicants
export async function getApplicants(params?: Record<string, unknown>) {
  const response = await api.get(`${BASE}/applicants/`, { params });
  return list<Applicant>(response.data);
}

export async function getApplicant(id: string) {
  const response = await api.get(`${BASE}/applicants/${id}/`);
  return response.data as Applicant;
}

// Applications
export async function getApplications(params?: Record<string, unknown>) {
  const response = await api.get(`${BASE}/applications/`, { params });
  return list<JobApplication>(response.data);
}

export async function getApplication(id: string) {
  const response = await api.get(`${BASE}/applications/${id}/`);
  return response.data as JobApplication;
}

export async function updateApplicationStatus(
  id: string,
  payload: {
    new_status: string;
    notes?: string;
    rejection_reason?: string;
  }
) {
  const response = await api.post(
    `${BASE}/applications/${id}/status/`,
    payload
  );
  return response.data;
}

// Interviews
export async function getInterviews(params?: Record<string, unknown>) {
  const response = await api.get(`${BASE}/interviews/`, { params });
  return list<Interview>(response.data);
}

export async function scheduleInterview(payload: {
  application_id: string;
  scheduled_at: string;
  mode: string;
  interviewer_ids: string[];
  title?: string;
  interview_round?: number;
  duration_minutes?: number;
  location?: string;
  meeting_link?: string;
  instructions?: string;
}) {
  const response = await api.post(`${BASE}/interviews/schedule/`, payload);
  return response.data;
}

export async function updateInterviewStatus(
  id: string,
  status: string
) {
  const response = await api.patch(`${BASE}/interviews/${id}/status/`, {
    status,
  });
  return response.data;
}

export async function getInterviewFeedback(interviewId: string) {
  const response = await api.get(
    `${BASE}/interviews/${interviewId}/feedback/`
  );
  return list<InterviewFeedback>(response.data);
}

export async function submitInterviewFeedback(
  interviewId: string,
  payload: {
    score: number;
    recommendation: string;
    strengths?: string;
    concerns?: string;
    comments?: string;
  }
) {
  const response = await api.post(
    `${BASE}/interviews/${interviewId}/feedback/`,
    payload
  );
  return response.data;
}

// Employment offers
export async function getJobOffers(params?: Record<string, unknown>) {
  const response = await api.get(`${BASE}/offers/`, { params });
  return list<JobOffer>(response.data);
}

export async function createJobOffer(payload: {
  application_id: string;
  job_title: string;
  employment_type: string;
  salary_amount: number;
  currency?: string;
  start_date: string;
  expiry_date?: string;
  terms?: string;
}) {
  const response = await api.post(`${BASE}/offers/create/`, payload);
  return response.data;
}

export async function sendJobOffer(id: string) {
  const response = await api.post(`${BASE}/offers/${id}/send/`);
  return response.data;
}

// Recruitment onboarding
export async function getRecruitmentOnboarding(params?: Record<string, unknown>) {
  const response = await api.get(`${BASE}/onboarding/`, { params });
  return list<RecruitmentOnboarding>(response.data);
}

export async function createRecruitmentOnboarding(payload: {
  application_id: string;
  employee_id: string;
  notes?: string;
}) {
  const response = await api.post(`${BASE}/onboarding/create/`, payload);
  return response.data;
}

// Public application submission
export async function submitPublicApplication(
  jobId: string,
  payload: PublicApplicationPayload
) {
  const formData = new FormData();

  Object.entries(payload).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      formData.append(key, value instanceof File ? value : String(value));
    }
  });

  const response = await api.post(
    `${BASE}/public/jobs/${jobId}/apply/`,
    formData,
    {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    }
  );

  return response.data;
}
