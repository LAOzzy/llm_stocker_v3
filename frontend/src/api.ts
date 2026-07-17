import type {
  AlertListResponse,
  AlertSummary,
  ArticleListResponse,
  JobListResponse,
  JobSummary,
  HealthDashboardResponse,
  LoginRequest,
  LoginResponse,
  PriceFreshnessResponse,
  RecommendationDecision,
  RecommendationListResponse,
  SettingsPatchRequest,
  SettingsResponse,
  SetupCompleteRequest,
  SetupStatus,
  UserResponse,
  ValidationResponse,
  WatchlistCsvImportResponse,
  WatchlistResponse,
} from "./types";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = response.statusText;
    try {
      const body = await response.json();
      message = body?.detail ?? body?.error?.message ?? message;
    } catch {
      // Keep statusText when response body is not JSON.
    }
    throw new ApiError(response.status, message);
  }
  return (await response.json()) as T;
}

function csrfToken(): string {
  return (
    document.cookie
      .split("; ")
      .find((row) => row.startsWith("llm_stocker_v3_csrf="))
      ?.split("=")[1] ?? ""
  );
}

async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    credentials: "include",
  });
  return parseResponse<T>(response);
}

async function post<T>(path: string, body?: unknown, includeCsrf = false): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (includeCsrf) {
    headers["X-CSRF-Token"] = csrfToken();
  }
  const response = await fetch(`${apiBaseUrl}${path}`, {
    method: "POST",
    credentials: "include",
    headers,
    body: JSON.stringify(body ?? {}),
  });
  return parseResponse<T>(response);
}

async function patch<T>(path: string, body?: unknown, includeCsrf = false): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (includeCsrf) {
    headers["X-CSRF-Token"] = csrfToken();
  }
  const response = await fetch(`${apiBaseUrl}${path}`, {
    method: "PATCH",
    credentials: "include",
    headers,
    body: JSON.stringify(body ?? {}),
  });
  return parseResponse<T>(response);
}

async function del<T>(path: string, includeCsrf = false): Promise<T> {
  const headers: Record<string, string> = {};
  if (includeCsrf) {
    headers["X-CSRF-Token"] = csrfToken();
  }
  const response = await fetch(`${apiBaseUrl}${path}`, {
    method: "DELETE",
    credentials: "include",
    headers,
  });
  return parseResponse<T>(response);
}

export const api = {
  apiBaseUrl,
  setupStatus: () => get<SetupStatus>("/api/setup/status"),
  completeSetup: (payload: SetupCompleteRequest) =>
    post<SetupStatus>("/api/setup/complete", payload),
  login: (payload: LoginRequest) => post<LoginResponse>("/api/auth/login", payload),
  logout: () => post<{ ok: boolean }>("/api/auth/logout", {}, true),
  me: () => get<UserResponse>("/api/auth/me"),
  settings: () => get<SettingsResponse>("/api/settings"),
  updateSettings: (payload: SettingsPatchRequest) =>
    patch<SettingsResponse>("/api/settings", payload, true),
  testMariaDb: () =>
    post<ValidationResponse>("/api/settings/test-mariadb", { check_connection: false }, true),
  testAlpaca: () => post<ValidationResponse>("/api/settings/test-alpaca", {}, true),
  testOpenAI: () => post<ValidationResponse>("/api/settings/test-openai", {}, true),
  jobs: () => get<JobListResponse>("/api/jobs"),
  startSampleJob: () => post<JobSummary>("/api/jobs/sample", { steps: 3 }, true),
  jobEventsUrl: (jobId: number) => `${apiBaseUrl}/api/jobs/${jobId}/events`,
  watchlist: () => get<WatchlistResponse>("/api/watchlist"),
  addWatchlistSymbol: (symbol: string) =>
    post<WatchlistResponse>("/api/watchlist/symbols", { symbol }, true),
  removeWatchlistSymbol: (symbol: string) =>
    del<WatchlistResponse>(`/api/watchlist/symbols/${encodeURIComponent(symbol)}`, true),
  importWatchlistCsv: (csvText: string) =>
    post<WatchlistCsvImportResponse>("/api/watchlist/import-csv", { csv_text: csvText }, true),
  priceFreshness: () => get<PriceFreshnessResponse>("/api/prices/freshness"),
  startPriceImport: () => post<JobSummary>("/api/prices/import", { days: 365 }, true),
  articles: () => get<ArticleListResponse>("/api/articles"),
  ingestArticles: (sourceUrl: string) =>
    post<JobSummary>(
      "/api/articles/ingest",
      { source_name: "Dashboard RSS Source", source_url: sourceUrl },
      true,
    ),
  analyzeArticle: (articleId: number) =>
    post<JobSummary>(`/api/articles/${articleId}/analyze`, {}, true),
  recommendations: () => get<RecommendationListResponse>("/api/recommendations"),
  generateRecommendations: () =>
    post<JobSummary>("/api/recommendations/generate", { profile: "balanced" }, true),
  decideRecommendation: (recommendationId: number, decision: "accepted" | "rejected" | "ignored") =>
    post<RecommendationDecision>(
      `/api/recommendations/${recommendationId}/decision`,
      { decision },
      true,
    ),
  alerts: () => get<AlertListResponse>("/api/alerts"),
  acknowledgeAlert: (alertId: number) =>
    post<AlertSummary>(`/api/alerts/${alertId}/acknowledge`, {}, true),
  healthDashboard: () => get<HealthDashboardResponse>("/api/health/dashboard"),
};
