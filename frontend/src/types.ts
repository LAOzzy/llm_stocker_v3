export interface SetupStatus {
  setup_required: boolean;
  admin_configured: boolean;
  required_settings_configured: boolean;
}

export interface SetupCompleteRequest {
  admin: {
    username: string;
    password: string;
  };
  mariadb: {
    host: string;
    port: number;
    database: string;
    user: string;
    password: string;
  };
  alpaca: {
    api_key: string;
    secret_key: string;
    base_url: string;
  };
  openai: {
    api_key: string;
    default_model: string;
  };
  alerts: {
    basic_threshold: number;
  };
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  authenticated: boolean;
  username: string;
  csrf_token: string;
}

export interface UserResponse {
  authenticated: boolean;
  username: string;
}

export interface SettingItem {
  key: string;
  value: unknown | null;
  is_secret: boolean;
  is_configured: boolean;
  display_value: string | null;
}

export interface SettingsResponse {
  settings: SettingItem[];
}

export interface SettingsPatchRequest {
  settings: Record<string, unknown>;
}

export interface ValidationResponse {
  status: string;
  message: string;
  connection_checked: boolean;
}

export type JobStatus = "queued" | "running" | "succeeded" | "failed";

export interface JobSummary {
  id: number;
  type: string;
  status: JobStatus;
  progress_percent: number;
  message: string;
  related_entity_type: string | null;
  related_entity_id: string | null;
  celery_task_id: string | null;
  failure_details: Record<string, unknown> | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  updated_at: string;
}

export interface JobListResponse {
  jobs: JobSummary[];
}

export interface JobEvent {
  id: number;
  job_id: number;
  event_type: string;
  status: JobStatus;
  progress_percent: number;
  message: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface StockSummary {
  id: number;
  symbol: string;
  name: string | null;
  exchange: string | null;
  asset_class: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface WatchlistItem {
  id: number;
  stock: StockSummary;
  notes: string | null;
  created_at: string;
  latest_price_date: string | null;
  candle_count: number;
}

export interface WatchlistResponse {
  symbols: WatchlistItem[];
}

export interface WatchlistCsvImportResponse {
  added: string[];
  skipped: string[];
  watchlist: WatchlistResponse;
}

export interface PriceFreshnessItem {
  symbol: string;
  latest_price_date: string | null;
  candle_count: number;
  is_stale: boolean;
}

export interface PriceFreshnessResponse {
  symbols: PriceFreshnessItem[];
}

export interface SourceSummary {
  id: number;
  name: string;
  source_type: string;
  url: string;
  is_enabled: boolean;
  data_classification: string;
  created_at: string;
  updated_at: string;
}

export interface ArticleStockLink {
  id: number;
  symbol: string;
  relationship_type: string;
  sentiment_score: number;
  impact_score: number;
  confidence_score: number;
  reasoning_summary: string;
  openai_audit_id: number | null;
}

export interface ArticleSummary {
  id: number;
  source: SourceSummary;
  url: string;
  canonical_url: string;
  title: string;
  author: string | null;
  published_at: string | null;
  retrieved_at: string;
  summary: string | null;
  analysis_status: string;
  openai_audit_id: number | null;
  data_classification: string;
  links: ArticleStockLink[];
  created_at: string;
  updated_at: string;
}

export interface ArticleListResponse {
  articles: ArticleSummary[];
}

export interface RecommendationInput {
  entity_type: string;
  entity_id: string;
  weight: number;
}

export interface RecommendationDecision {
  id: number;
  recommendation_id: number;
  decision: string;
  notes: string | null;
  created_at: string;
}

export interface RecommendationSummary {
  id: number;
  symbol: string;
  profile: string;
  category: string;
  score: number;
  confidence: number;
  explanation: string;
  generated_at: string;
  openai_audit_id: number | null;
  data_classification: string;
  inputs: RecommendationInput[];
  latest_decision: RecommendationDecision | null;
}

export interface RecommendationListResponse {
  recommendations: RecommendationSummary[];
}

export interface AlertSummary {
  id: number;
  severity: string;
  title: string;
  message: string;
  symbol: string | null;
  related_entity_type: string | null;
  related_entity_id: string | null;
  status: string;
  created_at: string;
  acknowledged_at: string | null;
  data_classification: string;
}

export interface AlertListResponse {
  alerts: AlertSummary[];
}

export interface HealthCheckItem {
  status: string;
  message: string;
}

export interface HealthDashboardResponse {
  status: string;
  checks: Record<string, HealthCheckItem>;
  counts: Record<string, number>;
}
