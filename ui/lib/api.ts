/**
 * API Client for FastAPI backend
 * 
 * Endpoints:
 * - Auth: POST /auth/signup, POST /auth/login, POST /auth/logout, GET /auth/me
 * - Jobs: GET /api/jobs, GET /api/jobs/{job_id}
 * - Selected Jobs: POST /api/users/selected-jobs, GET /api/users/selected-jobs
 * - Profile: POST /profile, GET /profile
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

// ============ Types ============

export interface AuthResponse {
  user_id: string;
  email: string;
  token: string;
  expires_at: string;
}

export interface User {
  user_id: string;
  email: string;
  full_name?: string;
}

export interface JobData {
  id: string;
  title: string;
  company?: string;
  companyName?: string;
  location?: string;
  description?: string;
  salaryRange?: string;
  employmentType?: string;
  companyUrl?: string;
  jobUrl?: string;
  postedAt?: string;
  applicantsCount?: number;
  source?: string;
  created_at?: string;
}

export interface JobsListResponse {
  page: number;
  total: number;
  page_size: number;
  jobs: JobData[];
}

export interface SaveSelectedJobsResponse {
  success: boolean;
  saved_count: number;
  skipped_count: number;
  message: string;
}

export interface SectionedProfileData {
  personal_details?: Record<string, unknown>;
  contact?: Record<string, unknown>;
  education?: Record<string, unknown>;
  work_experience?: Record<string, unknown>;
  skills?: Record<string, unknown>;
  certifications?: Record<string, unknown>;
  projects?: Record<string, unknown>;
  documents?: Record<string, unknown>;
  disclosures?: Record<string, unknown>;
  other?: Record<string, unknown>;
}

// ============ Helper ============

async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  
  const response = await fetch(url, {
    ...options,
    credentials: "include", // Include cookies for auth
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

// ============ Auth API ============

export async function signup(email: string, password: string, fullName: string): Promise<AuthResponse> {
  return apiRequest<AuthResponse>("/auth/signup", {
    method: "POST",
    body: JSON.stringify({ email, password, full_name: fullName }),
  });
}

export async function login(email: string, password: string): Promise<AuthResponse> {
  return apiRequest<AuthResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function logout(): Promise<{ success: boolean; message: string }> {
  return apiRequest("/auth/logout", { method: "POST" });
}

export async function getCurrentUser(): Promise<User> {
  return apiRequest<User>("/auth/me");
}

// ============ Jobs API ============

export interface GetJobsParams {
  page?: number;
  page_size?: number;
  company?: string;
  location?: string;
  employment_type?: string;
  title?: string;
}

export async function getJobs(params: GetJobsParams = {}): Promise<JobsListResponse> {
  const searchParams = new URLSearchParams();
  if (params.page) searchParams.set("page", params.page.toString());
  if (params.page_size) searchParams.set("page_size", params.page_size.toString());
  if (params.company) searchParams.set("company", params.company);
  if (params.location) searchParams.set("location", params.location);
  if (params.employment_type) searchParams.set("employment_type", params.employment_type);
  if (params.title) searchParams.set("title", params.title);

  const queryString = searchParams.toString();
  return apiRequest<JobsListResponse>(`/api/jobs${queryString ? `?${queryString}` : ""}`);
}

export async function getJobById(jobId: string): Promise<JobData> {
  return apiRequest<JobData>(`/api/jobs/${jobId}`);
}

// ============ Selected Jobs API ============

export async function saveSelectedJobs(jobIds: string[], sessionId?: string): Promise<SaveSelectedJobsResponse> {
  const session_id = sessionId || crypto.randomUUID();
  return apiRequest<SaveSelectedJobsResponse>("/api/users/selected-jobs", {
    method: "POST",
    body: JSON.stringify({ job_ids: jobIds, session_id }),
  });
}

export async function getSelectedJobs(sessionId?: string): Promise<{ jobs: JobData[] }> {
  const queryString = sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : "";
  return apiRequest(`/api/users/selected-jobs${queryString}`);
}

// ============ Profile API ============

export async function submitProfile(profile: SectionedProfileData): Promise<{ status: string; message: string }> {
  return apiRequest("/profile", {
    method: "POST",
    body: JSON.stringify(profile),
  });
}

export interface GetProfileResponse {
  user_id: string;
  profile: SectionedProfileData;
  sections: string[];
}

export async function getProfile(): Promise<GetProfileResponse> {
  return apiRequest<GetProfileResponse>("/profile");
}

export async function updateProfile(data: Record<string, unknown>): Promise<{ status: string; message: string }> {
  return apiRequest("/profile/update", {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

// ============ Resume Parsing API ============

const PDF_EXTRACTOR_URL = process.env.NEXT_PUBLIC_PDF_EXTRACTOR_URL || "http://localhost:8081";

export interface ParsedResumeData {
  success: boolean;
  data?: {
    metadata: {
      filename: string;
      page_count: number;
      is_scanned: boolean;
      ocr_applied: boolean;
    };
    key_values: Array<{
      key: string;
      value: string;
      confidence: string;
    }>;
    sections: Array<{
      title: string;
      content: string;
      level: number;
    }>;
    raw_text: string;
  };
  error?: string;
}

export async function parseResume(file: File): Promise<ParsedResumeData> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${PDF_EXTRACTOR_URL}/extract`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Failed to parse resume" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}


// ============ Analytics API ============

export interface AnalyticsStats {
  total_applied: number;
  total_applied_trend: string;
  interviews: number;
  interviews_trend: string;
  offers: number;
  offers_trend: string;
  rejections: number;
  rejections_trend: string;
}

export interface FunnelStage {
  stage: string;
  count: number;
  percentage: number;
}

export interface WeeklyActivity {
  day: string;
  count: number;
  height: string;
}

export interface RecentActivity {
  company: string;
  role: string;
  status: string;
  date: string;
}

export interface AnalyticsResponse {
  stats: AnalyticsStats;
  funnel: FunnelStage[];
  weekly_activity: WeeklyActivity[];
  recent_activity: RecentActivity[];
}

export async function getAnalytics(): Promise<AnalyticsResponse> {
  return apiRequest<AnalyticsResponse>("/api/analytics");
}

// ============ Dashboard Stats API ============

export interface DashboardStats {
  forms_filled: number;
  in_progress: number;
  cold_emails_sent: number;
  offers_received: number;
}

export interface ProfileCompletionResponse {
  percentage: number;
  missing_fields: string[];
  suggestion?: string;
}

export interface RecentApplication {
  id: string;
  title: string;
  company: string;
  location: string;
  type: string;
  experience: string;
  status: "Applied" | "Interview" | "Screening" | "Assessment" | "Offering" | "Rejected" | "In Progress";
  created_at: string;
  logo?: string;
  logoColor?: string;
}

export interface DashboardResponse {
  stats: DashboardStats;
  profile_completion: ProfileCompletionResponse;
  recent_applications: RecentApplication[];
}

export async function getDashboardData(): Promise<DashboardResponse> {
  return apiRequest<DashboardResponse>("/api/dashboard");
}

export async function getProfileCompletion(): Promise<ProfileCompletionResponse> {
  return apiRequest<ProfileCompletionResponse>("/api/profile/completion");
}

export async function getRecentApplications(limit: number = 6): Promise<{ applications: RecentApplication[] }> {
  return apiRequest<{ applications: RecentApplication[] }>(`/api/applications/recent?limit=${limit}`);
}

// Application data for the applications list page
export interface ApplicationData {
  id: string;
  title: string;
  company: string;
  location?: string;
  status: "pending" | "in_progress" | "completed" | "failed";
  result: "success" | "failure" | null;
  appliedAt?: string;
  createdAt?: string;
  form_url?: string;
  error?: string;
  fields_filled_count?: number;
}

export interface ApplicationsListResponse {
  applications: ApplicationData[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ApplicationDetailResponse extends ApplicationData {
  aiGeneratedDetails?: {
    coverLetter?: string;
    answers?: Record<string, string>;
    customizations?: string[];
  };
  filled_fields?: {
    field_name: string;
    field_label?: string;
    field_type?: string;
    filled_value: string;
    source: string;
    confidence?: string;
  }[];
  actions_count?: number;
}

export async function getApplications(
  page: number = 1,
  pageSize: number = 50,
  status?: string
): Promise<ApplicationsListResponse> {
  const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
  if (status) params.append("status", status);
  return apiRequest<ApplicationsListResponse>(`/api/applications?${params.toString()}`);
}

export async function getApplicationDetails(applicationId: string): Promise<ApplicationDetailResponse> {
  return apiRequest<ApplicationDetailResponse>(`/api/applications/${applicationId}`);
}

export async function getAppliedJobIds(): Promise<{ job_ids: string[] }> {
  return apiRequest<{ job_ids: string[] }>("/api/applications/ids");
}

// ============ Application Status API ============

export async function updateApplicationStatus(
  applicationId: string,
  status: string
): Promise<{ success: boolean; message: string }> {
  return apiRequest(`/api/applications/${applicationId}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
}

// ============ Saved Jobs API ============

export interface SavedJob {
  id: string;
  title?: string;
  companyName?: string;
  location?: string;
  employmentType?: string;
  saved_at: string;
  notes?: string;
  // Job fields from join
  descriptionText?: string;
  salary?: string;
  postedAt?: string;
  applyUrl?: string;
}

export interface SavedJobsResponse {
  total: number;
  jobs: SavedJob[];
}

export async function saveJob(jobId: string, notes?: string): Promise<{ success: boolean; message: string }> {
  return apiRequest("/api/saved-jobs", {
    method: "POST",
    body: JSON.stringify({ job_id: jobId, notes }),
  });
}

export async function unsaveJob(jobId: string): Promise<{ success: boolean; message: string }> {
  return apiRequest(`/api/saved-jobs/${jobId}`, {
    method: "DELETE",
  });
}

export async function getSavedJobs(page: number = 1, pageSize: number = 20): Promise<SavedJobsResponse> {
  return apiRequest<SavedJobsResponse>(`/api/saved-jobs?page=${page}&page_size=${pageSize}`);
}

export async function checkJobSaved(jobId: string): Promise<{ is_saved: boolean; saved_at?: string }> {
  return apiRequest(`/api/saved-jobs/check/${jobId}`);
}

export async function getSavedJobIds(): Promise<{ job_ids: string[] }> {
  return apiRequest("/api/saved-jobs/ids");
}

// ============ Form Filling Job Details API ============

export interface JobDetail {
  job_id: string;
  status: "pending" | "running" | "success" | "failed" | "partial";
  user_id: string;
  form_url: string;
  created_at?: string;
  started_at?: string;
  completed_at?: string;
  fields_filled: string[];
  confirmation_detected: boolean;
  error?: string;
}

export interface AgentAction {
  id: number;
  action_type: string;
  action_data?: string;
  field_name?: string;
  field_value?: string;
  status?: string;
  error?: string;
  page_url?: string;
  page_section?: string;
  timestamp: string;
}

export interface FilledField {
  id: number;
  field_name: string;
  field_label?: string;
  field_type?: string;
  filled_value: string;
  source?: string;
  confidence?: string;
  page_section?: string;
  timestamp: string;
}

export interface JobActionsResponse {
  job_id: string;
  actions: AgentAction[];
  count: number;
}

export interface JobFilledFieldsResponse {
  job_id: string;
  fields: FilledField[];
  count: number;
}

export async function getJobDetail(jobId: string): Promise<JobDetail> {
  return apiRequest<JobDetail>(`/jobs/${jobId}`);
}

export async function getJobActions(jobId: string, limit: number = 100): Promise<JobActionsResponse> {
  return apiRequest<JobActionsResponse>(`/jobs/${jobId}/actions?limit=${limit}`);
}

export async function getJobFilledFields(jobId: string): Promise<JobFilledFieldsResponse> {
  return apiRequest<JobFilledFieldsResponse>(`/jobs/${jobId}/filled-fields`);
}

// ============ Google OAuth API ============

export interface GoogleOAuthStatus {
  connected: boolean;
  scopes: string[];
  configured?: boolean;
  message?: string;
  error?: string;
}

export async function getGoogleOAuthUrl(): Promise<{ url: string }> {
  return apiRequest<{ url: string }>("/api/auth/google/url");
}

export async function getGoogleOAuthStatus(): Promise<GoogleOAuthStatus> {
  return apiRequest<GoogleOAuthStatus>("/api/auth/google/status");
}

export async function revokeGoogleOAuth(): Promise<{ success: boolean; message: string }> {
  return apiRequest("/api/auth/google", {
    method: "DELETE",
  });
}

// ============ Cold Email API ============

export interface ColdEmailTemplate {
  id: number;
  name: string;
  subject: string;
  body: string;
  created_at?: string;
  updated_at?: string;
}

export interface ColdEmailContact {
  id: number;
  name: string;
  company?: string;
  sector?: string;
  email: string;
  created_at?: string;
}

export interface ColdEmailStats {
  emails_sent: number;
  templates_count: number;
  contacts_count: number;
}

export async function getColdTemplates(): Promise<ColdEmailTemplate[]> {
  return apiRequest<ColdEmailTemplate[]>("/api/cold-templates");
}

export async function createColdTemplate(template: {
  name: string;
  subject: string;
  body: string;
}): Promise<ColdEmailTemplate> {
  return apiRequest<ColdEmailTemplate>("/api/cold-templates", {
    method: "POST",
    body: JSON.stringify(template),
  });
}

export async function updateColdTemplate(
  id: number,
  template: { name?: string; subject?: string; body?: string }
): Promise<ColdEmailTemplate> {
  return apiRequest<ColdEmailTemplate>(`/api/cold-templates/${id}`, {
    method: "PUT",
    body: JSON.stringify(template),
  });
}

export async function deleteColdTemplate(id: number): Promise<{ message: string }> {
  return apiRequest<{ message: string }>(`/api/cold-templates/${id}`, {
    method: "DELETE",
  });
}

export async function getColdContacts(): Promise<ColdEmailContact[]> {
  return apiRequest<ColdEmailContact[]>("/api/cold-contacts");
}

export async function createColdContact(contact: {
  name: string;
  company?: string;
  sector?: string;
  email: string;
}): Promise<ColdEmailContact> {
  return apiRequest<ColdEmailContact>("/api/cold-contacts", {
    method: "POST",
    body: JSON.stringify(contact),
  });
}

export async function bulkCreateColdContacts(
  contacts: Array<{ name: string; company?: string; sector?: string; email: string }>
): Promise<ColdEmailContact[]> {
  return apiRequest<ColdEmailContact[]>("/api/cold-contacts/bulk", {
    method: "POST",
    body: JSON.stringify(contacts),
  });
}

export async function deleteColdContact(id: number): Promise<{ message: string }> {
  return apiRequest<{ message: string }>(`/api/cold-contacts/${id}`, {
    method: "DELETE",
  });
}

export async function sendColdEmails(
  contactIds: number[],
  templateId: number
): Promise<{
  message: string;
  sent_count: number;
  template_name: string;
  contacts: Array<{ id: number; name: string; email: string }>;
}> {
  return apiRequest("/api/cold-emails/send", {
    method: "POST",
    body: JSON.stringify({ contact_ids: contactIds, template_id: templateId }),
  });
}

export async function getColdEmailStats(): Promise<ColdEmailStats> {
  return apiRequest<ColdEmailStats>("/api/cold-emails/stats");
}

// ============ Founders API ============

export interface Founder {
  id: number;
  name: string;
  email: string;
  company?: string;
  sector?: string;
  linkedin_url?: string;
  funding_stage?: string;
  location?: string;
  created_at?: string;
}

export async function getFounders(
  page: number = 1,
  pageSize: number = 50,
  sector?: string
): Promise<Founder[]> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (sector) params.append("sector", sector);
  return apiRequest<Founder[]>(`/api/founders?${params.toString()}`);
}

export async function getFoundersCount(): Promise<{ count: number }> {
  return apiRequest<{ count: number }>("/api/founders/count");
}

export async function sendColdEmailsToFounders(
  founderIds: number[],
  templateId: number
): Promise<{
  message: string;
  sent_count: number;
  template_name: string;
  founders: Array<{ id: number; name: string; email: string }>;
}> {
  return apiRequest("/api/cold-emails/send-to-founders", {
    method: "POST",
    body: JSON.stringify({ founder_ids: founderIds, template_id: templateId }),
  });
}
