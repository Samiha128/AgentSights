import axios from "axios";
import { unwrapList } from "./mappers";
export interface BulkUploadCallResult {
  external_id?: string;
  filename: string;
  status?: "pending";
  error?: string;
}

export interface BulkUploadResponse {
  total: number;
  imported: number;
  failed: number;
  calls: BulkUploadCallResult[];
}

export interface QueueStatus {
  awaiting_import: number;
  in_queue: number;
  processing: number;
  completed_today: number;
  failed_today: number;
}

// Production builds talk to the SAME site (/api, proxied to the backend by Netlify/Next), so a forgotten env var can no
// longer send the browser to localhost. Local development keeps the direct backend address.
const DEFAULT_API_URL = process.env.NODE_ENV === "production" ? "/api" : "http://localhost:8000/api";
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || DEFAULT_API_URL;

// Create axios instance — withCredentials sends httpOnly cookies automatically
export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

// Request interceptor — strip Content-Type for multipart uploads
api.interceptors.request.use(
  (config) => {
    if (config.data instanceof FormData) {
      delete config.headers["Content-Type"];
    }
    return config;
  },
  (error) => Promise.reject(error),
);

// Guard against multiple simultaneous logout redirects
let isLoggingOut = false;

function forceLogout() {
  if (isLoggingOut) return;
  isLoggingOut = true;
  window.location.href = "/login";
}

// Response interceptor — refresh expired access token via cookie-based refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // A 401 from login means "wrong password" and from refresh means "session over": retrying either would loop
    // or, worse, reload the login page and erase the error message.
    const isAuthCall = /\/users\/(login|logout|token\/refresh)\//.test(originalRequest?.url ?? "");

    if (error.response?.status === 401 && !originalRequest._retry && !isAuthCall) {
      originalRequest._retry = true;

      try {
        // POST to refresh endpoint; the refresh_token cookie is sent automatically.
        // The server sets a new access_token cookie in the response.
        await axios.post(
          `${API_BASE_URL}/users/token/refresh/`,
          {},
          { withCredentials: true },
        );

        // Retry the original request — the new access_token cookie is now set
        return api(originalRequest);
      } catch {
        forceLogout();
        return Promise.reject(error);
      }
    }

    return Promise.reject(error);
  },
);

// Auth API functions
export const authApi = {
  // Tokens come back as httpOnly cookies; the body only carries the user.
  login: (username: string, password: string) =>
    api.post("/users/login/", { username, password }),
  logout: () => api.post("/users/logout/"),
};

// How many items a paginated endpoint has, without downloading them (the first page carries `count`).
export async function countOf(url: string, params?: Record<string, string>): Promise<number> {
  const { data } = await api.get(url, { params });
  return Array.isArray(data) ? data.length : (data?.count ?? 0);
}

// The list endpoints are paginated (20 per page): follow `next` until the end, with a hard cap.
export async function getAllPages(url: string, maxPages = 10) {
  const items: unknown[] = [];
  for (let page = 1; page <= maxPages; page++) {
    const { data } = await api.get(url, { params: { page } });
    items.push(...unwrapList(data));
    if (!data?.next) break;
  }
  return items;
}

// Calls API functions
export const callsApi = {
  uploadCall: (formData: FormData) => api.post("/calls/upload/", formData),

  // Calls of the logged-in user only (an agent's own list), all pages, as a plain array.
  listMyCalls: () => getAllPages("/calls/my-calls/"),

  // Every call this user is allowed to see (head: their team, admin: all), as a plain array.
  listVisibleCalls: () => getAllPages("/calls/"),

  // Headline numbers computed by the database over the calls this user may see.
  getStats: async () =>
    (await api.get("/calls/stats/")).data as {
      total_calls: number;
      analyzed_calls: number;
      avg_duration: number;
      avg_score: number | null;
    },

  // Old shape ({data: [...]}) still used by the dashboards that are not connected yet (next step of phase 5).
  getMyCalls: async () => ({ data: await getAllPages("/calls/my-calls/") as any[] }),

  getCallDetail: (id: number) => api.get(`/calls/${id}/`),

  getCallStatus: (id: number) => api.get(`/calls/${id}/status/`),

  getQueueStatus: () => api.get("/calls/queue-status/"),
};

// Reports API functions
export const reportsApi = {
  // Generates (or regenerates) the report of one agent for a period. "week" | "month".
  generateReport: (agentId: number, reportType: "week" | "month", startDate?: string, endDate?: string) =>
    api.post("/reports/generate/", {
      agent_id: agentId,
      report_type: reportType,
      start_date: startDate,
      end_date: endDate,
    }),

  listMy: () => getAllPages("/reports/my-reports/"),
  listVisible: () => getAllPages("/reports/all/"),
  listForAgent: (agentId: number) => getAllPages(`/reports/agent/${agentId}/`),
  getReportDetail: (reportId: number) => api.get(`/reports/${reportId}/`),
};

// Users API functions
export const usersApi = {
  getAllUsers: async (role?: string) => ({ data: (await usersApi.listAll(role)) as any[] }),

  getSubordinates: () => api.get("/users/subordinates/"),

  // All pages, as plain arrays.
  listSubordinates: () => getAllPages("/users/subordinates/"),
  listAll: (role?: string) => getAllPages(role ? `/users/all/?role=${encodeURIComponent(role)}` : "/users/all/"),

  createAgent: (data: {
    username: string;
    email: string;
    password: string;
    first_name?: string;
    last_name?: string;
    phone?: string;
    company?: number | null;
    reporting_to?: number | null;
  }) => api.post("/users/create-agent/", data),

  createHead: (data: {
    username: string;
    email: string;
    password: string;
    first_name?: string;
    last_name?: string;
    phone?: string;
    company?: number | null;
    reporting_to?: number | null;
  }) => api.post("/users/create-head/", data),

  getUserDetail: (id: number) => api.get(`/users/${id}/`),

  updateUser: (id: number, data: any) => api.patch(`/users/${id}/`, data),

  deleteUser: (id: number) => api.delete(`/users/${id}/`),
};

// Companies API functions
export const companiesApi = {
  // All pages, as a plain array.
  listAll: () => getAllPages("/companies/all/"),
  getAllCompanies: async () => ({ data: (await getAllPages("/companies/all/")) as any[] }),

  createCompany: (data: { name: string; industry?: string; address?: string; phone_number?: string; purpose?: string }) =>
    api.post("/companies/create/", data),

  getCompanyDetail: (id: number) => api.get(`/companies/${id}/`),

  updateCompany: (id: number, data: any) =>
    api.patch(`/companies/${id}/`, data),

  deleteCompany: (id: number) => api.delete(`/companies/${id}/`),

  getCompanyEmployees: (id: number) => api.get(`/companies/${id}/employees/`),

  assignHead: (companyId: number, headId: number) =>
    api.post("/companies/assign-head/", {
      company_id: companyId,
      head_id: headId,
    }),
};

// Mock Call Center API — separate axios instance authenticated with X-API-Key.
// This simulates an external call center platform. The API key must be set via
// NEXT_PUBLIC_MOCK_API_KEY in Vercel (production) or frontend/.env.local (dev).
const MOCK_API_KEY = process.env.NEXT_PUBLIC_MOCK_API_KEY || "";

const MOCK_BASE_URL =
  API_BASE_URL +
  "/mock-callcenter";

export const mockApi = axios.create({
  baseURL: MOCK_BASE_URL,
  headers: {
    "Content-Type": "application/json",
    "X-API-Key": MOCK_API_KEY,
  },
});

// Strip Content-Type for multipart uploads
mockApi.interceptors.request.use((config) => {
  if (config.data instanceof FormData) {
    delete config.headers["Content-Type"];
  }
  return config;
});

export const mockCallCenterApi = {
  // Upload a new call recording to the mock call center
  uploadCall: (formData: FormData) =>
    mockApi.post("/calls/upload/", formData),

  // Upload multiple call recordings in a single request
  bulkUploadCalls: (formData: FormData) =>
    mockApi.post("/calls/bulk-upload/", formData),

  // Get calls — optionally filter by analyzed status and/or agent email
  getCalls: (analyzed?: boolean, agentEmail?: string) => {
    const params: Record<string, string> = {};
    if (analyzed !== undefined) params.analyzed = String(analyzed);
    if (agentEmail) params.agent_email = agentEmail;
    return mockApi.get("/calls/", { params });
  },

  // Get unanalyzed calls only
  getUnanalyzedCalls: () =>
    mockApi.get("/calls/", { params: { analyzed: "false" } }),
};

export default api;