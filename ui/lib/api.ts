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
  return apiRequest<SaveSelectedJobsResponse>("/api/users/selected-jobs", {
    method: "POST",
    body: JSON.stringify({ job_ids: jobIds, session_id: sessionId }),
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
