export type SearchCategory = "PROJECT" | "PROMOTER" | "AGENT";
export type JobStatus =
  | "PENDING"
  | "PROCESSING"
  | "COMPLETED"
  | "FAILED"
  | "WAITING_FOR_VERIFICATION"
  | "CANCELLED";
export type DownloadStatus =
  | "PENDING"
  | "DOWNLOADED"
  | "FAILED"
  | "SKIPPED"
  | "RESTRICTED";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

export interface SearchRequestPayload {
  category: SearchCategory;
  project_name?: string;
  registration_number?: string;
  promoter_name?: string;
  agent_name?: string;
  agent_registration_number?: string;
  state?: string;
  district?: string;
  location?: string;
  pincode?: string;
  project_type?: string;
  project_status?: string;
  completion_date?: string;
  max_pages?: number;
  fetch_details?: boolean;
  download_documents?: boolean;
}

export interface SearchJobCreated {
  job_id: string;
  search_request_id: string;
  status: JobStatus;
  category: SearchCategory;
  message: string;
}

export interface AutomationLog {
  id: string;
  level: string;
  stage: string;
  message: string;
  metadata_json?: Record<string, unknown> | null;
  created_at: string;
}

export interface SearchRequestSummary {
  id: string;
  category: SearchCategory;
  project_name?: string | null;
  registration_number?: string | null;
  promoter_name?: string | null;
  agent_name?: string | null;
  state?: string | null;
  district?: string | null;
  pincode?: string | null;
  project_type?: string | null;
  completion_date?: string | null;
  max_pages: number;
  fetch_details: boolean;
  query_params: Record<string, unknown>;
  created_at: string;
}

export interface JobSummary {
  id: string;
  search_request_id: string;
  status: JobStatus;
  pages_scraped: number;
  total_results_reported?: number | null;
  records_extracted: number;
  documents_downloaded: number;
  error_message?: string | null;
  retry_count?: number;
  duration_seconds?: number | null;
  verification_reason?: string | null;
  verification_target_url?: string | null;
  verification_screenshot_path?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
  updated_at: string;
  search_request?: SearchRequestSummary | null;
}

export interface JobDetail extends JobSummary {
  logs: AutomationLog[];
}

export interface ProjectSummary {
  id: string;
  registration_number: string;
  name: string;
  project_type?: string | null;
  status?: string | null;
  state?: string | null;
  district?: string | null;
  taluka?: string | null;
  pincode?: string | null;
  location_text?: string | null;
  promoter_name?: string | null;
  registration_date?: string | null;
  proposed_completion_date?: string | null;
  revised_completion_date?: string | null;
  last_modified_on_portal?: string | null;
  detail_url?: string | null;
  qr_url?: string | null;
  certificate_url?: string | null;
  extension_certificate_url?: string | null;
  details_extracted: boolean;
  updated_at: string;
}

export interface PromoterSummary {
  id: string;
  name: string;
  registration_number?: string | null;
  promoter_type?: string | null;
  address?: string | null;
  state?: string | null;
  district?: string | null;
  pincode?: string | null;
  email?: string | null;
  phone?: string | null;
  website?: string | null;
  past_experience?: string | null;
  project_count: number;
  created_at: string;
  updated_at: string;
}

export interface ProjectDocument {
  id: string;
  project_id: string;
  project_registration_number: string;
  document_name: string;
  document_category: string;
  source_url: string;
  local_path?: string | null;
  content_type?: string | null;
  file_size_bytes?: number | null;
  sha256_hash?: string | null;
  download_status: DownloadStatus;
  error_message?: string | null;
  downloaded_at?: string | null;
  created_at: string;
}

export interface DocumentDownloadHistoryItem {
  id: string;
  document_id: string;
  status: DownloadStatus;
  http_status_code?: number | null;
  file_size_bytes?: number | null;
  error_message?: string | null;
  attempted_at: string;
}

export interface PromoterDetail extends PromoterSummary {
  projects: ProjectSummary[];
}

export interface ProjectDetail extends ProjectSummary {
  address?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  maps_url?: string | null;
  route_url?: string | null;
  portal_detail_id?: string | null;
  original_application_url?: string | null;
  complaints_summary?: string | null;
  litigation_info?: string | null;
  qpr_summary?: Array<Record<string, string>> | null;
  last_extracted_at?: string | null;
  promoter?: PromoterSummary | null;
  agents: AgentRecord[];
  architects: Array<{ id: string; name: string; coa_number?: string | null; address?: string | null }>;
  engineers: Array<{ id: string; name: string; engineer_type: string; license_number?: string | null; address?: string | null }>;
  building_configurations: Array<{
    id: string;
    building_name: string;
    wing_name: string;
    unit_type: string;
    proposed_completion_date?: string | null;
    number_of_floors?: number | null;
    number_of_apartments?: number | null;
    booked_apartments?: number | null;
    carpet_area_sqm?: number | null;
  }>;
  approvals: Array<{
    id: string;
    approval_name: string;
    issuing_authority?: string | null;
    approval_number: string;
    approval_date?: string | null;
    status?: string | null;
    remarks?: string | null;
  }>;
  documents: ProjectDocument[];
}

export interface AgentRecord {
  id: string;
  registration_number: string;
  name: string;
  state?: string | null;
  district?: string | null;
  pincode?: string | null;
  address?: string | null;
  status?: string | null;
  validity_date?: string | null;
  detail_url?: string | null;
  application_url?: string | null;
  certificate_url?: string | null;
  updated_at: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface DashboardOverview {
  total_searches: number;
  completed_searches: number;
  pending_searches: number;
  processing_searches: number;
  failed_searches: number;
  cancelled_searches: number;
  waiting_verification_searches: number;
  total_projects: number;
  total_promoters: number;
  total_agents: number;
  total_documents_downloaded: number;
  recent_jobs: JobSummary[];
}

export interface HealthStatus {
  status: string;
  database_connected: boolean;
  database_error?: string | null;
  playwright_available: boolean;
  environment: string;
  max_result_pages?: number;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail || err);
    } catch {
      // Keep HTTP status fallback
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthStatus>("/api/health"),
  overview: () => request<DashboardOverview>("/api/overview"),
  createSearch: (payload: SearchRequestPayload) =>
    request<SearchJobCreated>("/api/search", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listJobs: (params?: { status?: string; page?: number; page_size?: number }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.page) qs.set("page", String(params.page));
    if (params?.page_size) qs.set("page_size", String(params.page_size));
    return request<Paginated<JobSummary>>(`/api/jobs?${qs.toString()}`);
  },
  getJob: (jobId: string) => request<JobDetail>(`/api/jobs/${encodeURIComponent(jobId)}`),
  verifyJob: (jobId: string, body: { action: "submit" | "skip" | "cancel"; captcha_text?: string }) =>
    request<{ job_id: string; action: string; resumed: boolean }>(
      `/api/jobs/${encodeURIComponent(jobId)}/verify`,
      { method: "POST", body: JSON.stringify(body) }
    ),
  cancelJob: (jobId: string) =>
    request<{ job_id: string; status: string; signal_sent: boolean }>(
      `/api/jobs/${encodeURIComponent(jobId)}/cancel`,
      { method: "POST" }
    ),
  retryJob: (jobId: string) =>
    request<SearchJobCreated>(`/api/jobs/${encodeURIComponent(jobId)}/retry`, {
      method: "POST",
    }),
  verificationScreenshotUrl: (jobId: string) =>
    `${API_BASE_URL}/api/jobs/${encodeURIComponent(jobId)}/verification-screenshot?t=${Date.now()}`,
  listProjects: (params?: {
    q?: string;
    district?: string;
    status?: string;
    promoter?: string;
    sort_by?: string;
    sort_dir?: string;
    page?: number;
    page_size?: number;
  }) => {
    const qs = new URLSearchParams();
    Object.entries(params || {}).forEach(([k, v]) => {
      if (v !== undefined && v !== null && String(v).trim() !== "") qs.set(k, String(v));
    });
    return request<Paginated<ProjectSummary>>(`/api/projects?${qs.toString()}`);
  },
  getProject: (regNo: string) =>
    request<ProjectDetail>(`/api/projects/${encodeURIComponent(regNo)}`),
  listPromoters: (params?: { q?: string; page?: number; page_size?: number }) => {
    const qs = new URLSearchParams();
    if (params?.q) qs.set("q", params.q);
    if (params?.page) qs.set("page", String(params.page));
    if (params?.page_size) qs.set("page_size", String(params.page_size));
    return request<Paginated<PromoterSummary>>(`/api/promoters?${qs.toString()}`);
  },
  getPromoter: (promoterId: string) =>
    request<PromoterDetail>(`/api/promoters/${encodeURIComponent(promoterId)}`),
  getDocumentHistory: (docId: string) =>
    request<DocumentDownloadHistoryItem[]>(
      `/api/documents/${encodeURIComponent(docId)}/history`
    ),
  listAgents: (params?: { q?: string; district?: string; page?: number; page_size?: number }) => {
    const qs = new URLSearchParams();
    if (params?.q) qs.set("q", params.q);
    if (params?.district) qs.set("district", params.district);
    if (params?.page) qs.set("page", String(params.page));
    if (params?.page_size) qs.set("page_size", String(params.page_size));
    return request<Paginated<AgentRecord>>(`/api/agents?${qs.toString()}`);
  },
  listDocuments: (params?: { registration_number?: string; status?: string; page?: number }) => {
    const qs = new URLSearchParams();
    if (params?.registration_number) qs.set("registration_number", params.registration_number);
    if (params?.status) qs.set("status", params.status);
    if (params?.page) qs.set("page", String(params.page));
    return request<Paginated<ProjectDocument>>(`/api/documents?${qs.toString()}`);
  },
  documentDownloadUrl: (docId: string) =>
    `${API_BASE_URL}/api/documents/${encodeURIComponent(docId)}/file`,
};

export const MAHARASHTRA_DISTRICTS = [
  "Pune",
  "Mumbai City",
  "Mumbai Suburban",
  "Thane",
  "Raigarh",
  "Palghar",
  "Nashik",
  "Nagpur",
  "Chhatrapati Sambhajinagar",
  "Kolhapur",
  "Satara",
  "Sangli",
  "Solapur",
  "Ahmednagar",
  "Jalgaon",
  "Amravati",
  "Nanded",
  "Ratnagiri",
  "Sindhudurg",
];

export function formatDateTime(value?: string | null): string {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatBytes(bytes?: number | null): string {
  if (!bytes || bytes <= 0) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
