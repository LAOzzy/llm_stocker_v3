import { FormEvent, useEffect, useMemo, useRef, useState } from "react";

import { ApiError, api } from "./api";
import type {
  AlertSummary,
  ArticleSummary,
  HealthDashboardResponse,
  JobEvent,
  JobSummary,
  PriceFreshnessItem,
  RecommendationSummary,
  SettingItem,
  SettingsPatchRequest,
  SetupCompleteRequest,
  UserResponse,
  ValidationResponse,
  WatchlistItem,
} from "./types";

export function App() {
  const [screen, setScreen] = useState<"loading" | "setup" | "login" | "dashboard">("loading");
  const [user, setUser] = useState<UserResponse | null>(null);
  const [settings, setSettings] = useState<SettingItem[]>([]);
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [freshness, setFreshness] = useState<PriceFreshnessItem[]>([]);
  const [articles, setArticles] = useState<ArticleSummary[]>([]);
  const [recommendations, setRecommendations] = useState<RecommendationSummary[]>([]);
  const [alerts, setAlerts] = useState<AlertSummary[]>([]);
  const [healthDashboard, setHealthDashboard] = useState<HealthDashboardResponse | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const eventSourceRef = useRef<EventSource | null>(null);

  function mergeJob(updatedJob: JobSummary) {
    setJobs((currentJobs) => {
      const existing = currentJobs.some((job) => job.id === updatedJob.id);
      if (!existing) {
        return [updatedJob, ...currentJobs];
      }
      return currentJobs.map((job) => (job.id === updatedJob.id ? updatedJob : job));
    });
  }

  async function refreshJobs() {
    const jobsResponse = await api.jobs();
    setJobs(jobsResponse.jobs);
  }

  async function refreshMarketData() {
    const [
      watchlistResponse,
      freshnessResponse,
      articlesResponse,
      recommendationsResponse,
      alertsResponse,
      healthResponse,
    ] = await Promise.all([
      api.watchlist(),
      api.priceFreshness(),
      api.articles(),
      api.recommendations(),
      api.alerts(),
      api.healthDashboard(),
    ]);
    setWatchlist(watchlistResponse.symbols);
    setFreshness(freshnessResponse.symbols);
    setArticles(articlesResponse.articles);
    setRecommendations(recommendationsResponse.recommendations);
    setAlerts(alertsResponse.alerts);
    setHealthDashboard(healthResponse);
  }

  function watchJob(jobId: number) {
    eventSourceRef.current?.close();
    if (!("EventSource" in window)) {
      void Promise.all([refreshJobs(), refreshMarketData()]);
      return;
    }

    const source = new EventSource(api.jobEventsUrl(jobId), { withCredentials: true });
    eventSourceRef.current = source;
    source.addEventListener("job", (event) => {
      const jobEvent = JSON.parse((event as MessageEvent).data) as JobEvent;
      setJobs((currentJobs) =>
        currentJobs.map((job) =>
          job.id === jobEvent.job_id
            ? {
                ...job,
                status: jobEvent.status,
                progress_percent: jobEvent.progress_percent,
                message: jobEvent.message,
                updated_at: jobEvent.created_at,
                completed_at:
                  jobEvent.status === "succeeded" || jobEvent.status === "failed"
                    ? jobEvent.created_at
                    : job.completed_at,
              }
            : job,
        ),
      );
      if (jobEvent.status === "succeeded" || jobEvent.status === "failed") {
        source.close();
        if (eventSourceRef.current === source) {
          eventSourceRef.current = null;
        }
        void Promise.all([refreshJobs(), refreshMarketData()]);
      }
    });
    source.onerror = () => {
      source.close();
      if (eventSourceRef.current === source) {
        eventSourceRef.current = null;
      }
      void Promise.all([refreshJobs(), refreshMarketData()]);
    };
  }

  async function loadApplication() {
    setError("");
    try {
      const status = await api.setupStatus();
      if (status.setup_required) {
        setScreen("setup");
        return;
      }

      try {
        const currentUser = await api.me();
        if (!currentUser.authenticated) {
          setScreen("login");
          return;
        }
        setUser(currentUser);
        const [
          settingsResponse,
          jobsResponse,
          watchlistResponse,
          freshnessResponse,
          articlesResponse,
          recommendationsResponse,
          alertsResponse,
          healthResponse,
        ] = await Promise.all([
          api.settings(),
          api.jobs(),
          api.watchlist(),
          api.priceFreshness(),
          api.articles(),
          api.recommendations(),
          api.alerts(),
          api.healthDashboard(),
        ]);
        setSettings(settingsResponse.settings);
        setJobs(jobsResponse.jobs);
        setWatchlist(watchlistResponse.symbols);
        setFreshness(freshnessResponse.symbols);
        setArticles(articlesResponse.articles);
        setRecommendations(recommendationsResponse.recommendations);
        setAlerts(alertsResponse.alerts);
        setHealthDashboard(healthResponse);
        setScreen("dashboard");
      } catch (authError) {
        if (authError instanceof ApiError && authError.status === 401) {
          setScreen("login");
          return;
        }
        throw authError;
      }
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Application failed to load");
      setScreen("login");
    }
  }

  useEffect(() => {
    void loadApplication();
    return () => {
      eventSourceRef.current?.close();
    };
  }, []);

  async function handleSetup(payload: SetupCompleteRequest) {
    setError("");
    await api.completeSetup(payload);
    setMessage("Setup complete. Sign in with the local admin account.");
    setScreen("login");
  }

  async function handleLogin(username: string, password: string) {
    setError("");
    await api.login({ username, password });
    setMessage("");
    await loadApplication();
  }

  async function handleLogout() {
    setError("");
    await api.logout();
    eventSourceRef.current?.close();
    setUser(null);
    setSettings([]);
    setJobs([]);
    setWatchlist([]);
    setFreshness([]);
    setArticles([]);
    setRecommendations([]);
    setAlerts([]);
    setHealthDashboard(null);
    setMessage("");
    setScreen("login");
  }

  async function handleValidation(action: () => Promise<ValidationResponse>) {
    setError("");
    const result = await action();
    setMessage(result.message);
  }

  async function handleSaveSettings(settingsPatch: SettingsPatchRequest) {
    setError("");
    const settingsResponse = await api.updateSettings(settingsPatch);
    const healthResponse = await api.healthDashboard();
    setSettings(settingsResponse.settings);
    setHealthDashboard(healthResponse);
    setMessage("Admin settings saved. Secret values remain masked.");
  }

  async function handleStartSampleJob() {
    setError("");
    const job = await api.startSampleJob();
    mergeJob(job);
    setMessage("Sample job queued.");
    watchJob(job.id);
  }

  async function handleAddSymbol(symbol: string) {
    setError("");
    const response = await api.addWatchlistSymbol(symbol);
    setWatchlist(response.symbols);
    await refreshMarketData();
    setMessage(`${symbol.trim().toUpperCase()} added to the watchlist.`);
  }

  async function handleRemoveSymbol(symbol: string) {
    setError("");
    const response = await api.removeWatchlistSymbol(symbol);
    setWatchlist(response.symbols);
    await refreshMarketData();
    setMessage(`${symbol} removed from the watchlist.`);
  }

  async function handleImportCsv(csvText: string) {
    setError("");
    const response = await api.importWatchlistCsv(csvText);
    setWatchlist(response.watchlist.symbols);
    await refreshMarketData();
    setMessage(`Imported ${response.added.length} symbols. Skipped ${response.skipped.length}.`);
  }

  async function handleStartPriceImport() {
    setError("");
    const job = await api.startPriceImport();
    mergeJob(job);
    setMessage("Daily price import queued.");
    watchJob(job.id);
  }

  async function handleIngestArticles(sourceUrl: string) {
    setError("");
    const job = await api.ingestArticles(sourceUrl);
    mergeJob(job);
    setMessage("Article ingestion queued.");
    watchJob(job.id);
  }

  async function handleAnalyzeArticle(articleId: number) {
    setError("");
    const job = await api.analyzeArticle(articleId);
    mergeJob(job);
    setMessage("Article analysis queued.");
    watchJob(job.id);
  }

  async function handleGenerateRecommendations() {
    setError("");
    const job = await api.generateRecommendations();
    mergeJob(job);
    setMessage("Recommendation generation queued.");
    watchJob(job.id);
  }

  async function handleRecommendationDecision(
    recommendationId: number,
    decision: "accepted" | "rejected" | "ignored",
  ) {
    setError("");
    await api.decideRecommendation(recommendationId, decision);
    const recommendationsResponse = await api.recommendations();
    setRecommendations(recommendationsResponse.recommendations);
    setMessage(`Recommendation ${decision}.`);
  }

  async function handleAcknowledgeAlert(alertId: number) {
    setError("");
    await api.acknowledgeAlert(alertId);
    const alertsResponse = await api.alerts();
    setAlerts(alertsResponse.alerts);
    setMessage("Alert acknowledged.");
  }

  if (screen === "loading") {
    return (
      <main className="app-shell">
        <p className="eyebrow">Loading</p>
        <h1>LLM Stocker V3</h1>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <section className="page-header" aria-labelledby="page-title">
        <div>
          <p className="eyebrow">Phase 7 MVP</p>
          <h1 id="page-title">LLM Stocker V3</h1>
          <p className="summary">
            Local single-admin research dashboard. Research signals only; not financial advice,
            and no trade can be placed.
          </p>
        </div>
        <a className="health-link" href={`${api.apiBaseUrl}/api/health`}>
          API Health
        </a>
      </section>

      {message ? <p className="notice">{message}</p> : null}
      {error ? <p className="error" role="alert">{error}</p> : null}

      {screen === "setup" ? <SetupWizard onSubmit={handleSetup} onError={setError} /> : null}
      {screen === "login" ? <LoginPanel onSubmit={handleLogin} onError={setError} /> : null}
      {screen === "dashboard" && user ? (
        <Dashboard
          user={user}
          settings={settings}
          jobs={jobs}
          watchlist={watchlist}
          freshness={freshness}
          articles={articles}
          recommendations={recommendations}
          alerts={alerts}
          healthDashboard={healthDashboard}
          onLogout={handleLogout}
          onValidate={handleValidation}
          onSaveSettings={handleSaveSettings}
          onStartSampleJob={handleStartSampleJob}
          onAddSymbol={handleAddSymbol}
          onRemoveSymbol={handleRemoveSymbol}
          onImportCsv={handleImportCsv}
          onStartPriceImport={handleStartPriceImport}
          onIngestArticles={handleIngestArticles}
          onAnalyzeArticle={handleAnalyzeArticle}
          onGenerateRecommendations={handleGenerateRecommendations}
          onRecommendationDecision={handleRecommendationDecision}
          onAcknowledgeAlert={handleAcknowledgeAlert}
        />
      ) : null}
    </main>
  );
}

interface FormProps {
  onError: (message: string) => void;
}

function SetupWizard({
  onSubmit,
  onError,
}: FormProps & { onSubmit: (payload: SetupCompleteRequest) => Promise<void> }) {
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    onError("");
    const form = new FormData(event.currentTarget);
    const payload: SetupCompleteRequest = {
      admin: {
        username: String(form.get("username") ?? ""),
        password: String(form.get("password") ?? ""),
      },
      mariadb: {
        host: String(form.get("mariadb_host") ?? ""),
        port: Number(form.get("mariadb_port") ?? 3306),
        database: String(form.get("mariadb_database") ?? ""),
        user: String(form.get("mariadb_user") ?? ""),
        password: String(form.get("mariadb_password") ?? ""),
      },
      alpaca: {
        api_key: String(form.get("alpaca_api_key") ?? ""),
        secret_key: String(form.get("alpaca_secret_key") ?? ""),
        base_url: String(form.get("alpaca_base_url") ?? ""),
      },
      openai: {
        api_key: String(form.get("openai_api_key") ?? ""),
        default_model: String(form.get("openai_default_model") ?? ""),
      },
      alerts: {
        basic_threshold: Number(form.get("basic_threshold") ?? 50),
      },
    };
    try {
      await onSubmit(payload);
    } catch (submitError) {
      onError(submitError instanceof Error ? submitError.message : "Setup failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="form-panel" onSubmit={submit}>
      <h2>First-run setup</h2>
      <div className="form-grid">
        <label>
          Admin username
          <input name="username" required defaultValue="admin" />
        </label>
        <label>
          Admin password
          <input name="password" type="password" required minLength={8} />
        </label>
        <label>
          MariaDB host
          <input name="mariadb_host" required defaultValue="host.docker.internal" />
        </label>
        <label>
          MariaDB port
          <input name="mariadb_port" type="number" required defaultValue="3306" />
        </label>
        <label>
          MariaDB database
          <input name="mariadb_database" required defaultValue="llm_stocker_v3" />
        </label>
        <label>
          MariaDB user
          <input name="mariadb_user" required defaultValue="llm_stocker" />
        </label>
        <label>
          MariaDB password
          <input name="mariadb_password" type="password" required />
        </label>
        <label>
          Alpaca API key
          <input name="alpaca_api_key" type="password" required />
        </label>
        <label>
          Alpaca secret key
          <input name="alpaca_secret_key" type="password" required />
        </label>
        <label>
          Alpaca base URL
          <input name="alpaca_base_url" defaultValue="https://paper-api.alpaca.markets" />
        </label>
        <label>
          OpenAI API key
          <input name="openai_api_key" type="password" required />
        </label>
        <label>
          OpenAI default model
          <input name="openai_default_model" required defaultValue="gpt-4.1-mini" />
        </label>
        <label>
          Basic alert threshold
          <input name="basic_threshold" type="number" min="0" max="100" defaultValue="50" />
        </label>
      </div>
      <button type="submit" disabled={submitting}>
        {submitting ? "Saving setup..." : "Complete setup"}
      </button>
    </form>
  );
}

function LoginPanel({
  onSubmit,
  onError,
}: FormProps & { onSubmit: (username: string, password: string) => Promise<void> }) {
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    onError("");
    const form = new FormData(event.currentTarget);
    try {
      await onSubmit(String(form.get("username") ?? ""), String(form.get("password") ?? ""));
    } catch (submitError) {
      onError(submitError instanceof Error ? submitError.message : "Login failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="form-panel narrow" onSubmit={submit}>
      <h2>Admin login</h2>
      <label>
        Username
        <input name="username" required autoComplete="username" />
      </label>
      <label>
        Password
        <input name="password" required type="password" autoComplete="current-password" />
      </label>
      <button type="submit" disabled={submitting}>
        {submitting ? "Signing in..." : "Sign in"}
      </button>
    </form>
  );
}

function AdminSettingsForm({
  settingsByKey,
  onSaveSettings,
}: {
  settingsByKey: Map<string, SettingItem>;
  onSaveSettings: (settingsPatch: SettingsPatchRequest) => Promise<void>;
}) {
  const [submitting, setSubmitting] = useState(false);

  function settingValue(key: string, fallback = ""): string {
    const setting = settingsByKey.get(key);
    if (!setting || setting.is_secret) {
      return fallback;
    }
    return String(setting.value ?? fallback);
  }

  function secretStatus(key: string): string {
    return settingsByKey.get(key)?.is_configured ? "configured" : "missing";
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const settings: Record<string, unknown> = {
      "mariadb.host": String(form.get("mariadb.host") ?? "").trim(),
      "mariadb.port": Number(form.get("mariadb.port") ?? 3306),
      "mariadb.database": String(form.get("mariadb.database") ?? "").trim(),
      "mariadb.user": String(form.get("mariadb.user") ?? "").trim(),
      "openai.default_model": String(form.get("openai.default_model") ?? "").trim(),
      "alerts.basic_threshold": Number(form.get("alerts.basic_threshold") ?? 50),
    };

    for (const key of [
      "mariadb.password",
      "alpaca.api_key",
      "alpaca.secret_key",
      "openai.api_key",
    ]) {
      const value = String(form.get(key) ?? "").trim();
      if (value) {
        settings[key] = value;
      }
    }

    for (const key of ["alpaca.data_base_url", "openai.base_url"]) {
      const value = String(form.get(key) ?? "").trim();
      if (value) {
        settings[key] = value;
      }
    }

    try {
      await onSaveSettings({ settings });
      formElement.reset();
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="settings-form" onSubmit={submit}>
      <fieldset>
        <legend>Database</legend>
        <div className="form-grid">
          <label>
            MariaDB host
            <input
              name="mariadb.host"
              required
              defaultValue={settingValue("mariadb.host", "host.docker.internal")}
            />
          </label>
          <label>
            MariaDB port
            <input
              name="mariadb.port"
              type="number"
              min="1"
              max="65535"
              required
              defaultValue={settingValue("mariadb.port", "3306")}
            />
          </label>
          <label>
            MariaDB database
            <input
              name="mariadb.database"
              required
              defaultValue={settingValue("mariadb.database", "llm_stocker_v3")}
            />
          </label>
          <label>
            MariaDB user
            <input name="mariadb.user" required defaultValue={settingValue("mariadb.user")} />
          </label>
          <label>
            MariaDB password
            <input
              name="mariadb.password"
              type="password"
              placeholder={secretStatus("mariadb.password")}
              autoComplete="new-password"
            />
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend>Alpaca</legend>
        <div className="form-grid">
          <label>
            Alpaca API key
            <input
              name="alpaca.api_key"
              type="password"
              placeholder={secretStatus("alpaca.api_key")}
              autoComplete="off"
            />
          </label>
          <label>
            Alpaca secret key
            <input
              name="alpaca.secret_key"
              type="password"
              placeholder={secretStatus("alpaca.secret_key")}
              autoComplete="off"
            />
          </label>
          <label>
            Alpaca data URL
            <input
              name="alpaca.data_base_url"
              defaultValue={settingValue("alpaca.data_base_url", "https://data.alpaca.markets")}
            />
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend>OpenAI</legend>
        <div className="form-grid">
          <label>
            OpenAI API key
            <input
              name="openai.api_key"
              type="password"
              placeholder={secretStatus("openai.api_key")}
              autoComplete="off"
            />
          </label>
          <label>
            OpenAI default model
            <input
              name="openai.default_model"
              required
              defaultValue={settingValue("openai.default_model", "gpt-4.1-mini")}
            />
          </label>
          <label>
            OpenAI base URL
            <input name="openai.base_url" defaultValue={settingValue("openai.base_url")} />
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend>Alerts</legend>
        <div className="form-grid">
          <label>
            Basic alert threshold
            <input
              name="alerts.basic_threshold"
              type="number"
              min="0"
              max="100"
              defaultValue={settingValue("alerts.basic_threshold", "50")}
            />
          </label>
        </div>
      </fieldset>

      <button type="submit" disabled={submitting}>
        {submitting ? "Saving settings..." : "Save admin settings"}
      </button>
    </form>
  );
}

function Dashboard({
  user,
  settings,
  jobs,
  watchlist,
  freshness,
  articles,
  recommendations,
  alerts,
  healthDashboard,
  onLogout,
  onValidate,
  onSaveSettings,
  onStartSampleJob,
  onAddSymbol,
  onRemoveSymbol,
  onImportCsv,
  onStartPriceImport,
  onIngestArticles,
  onAnalyzeArticle,
  onGenerateRecommendations,
  onRecommendationDecision,
  onAcknowledgeAlert,
}: {
  user: UserResponse;
  settings: SettingItem[];
  jobs: JobSummary[];
  watchlist: WatchlistItem[];
  freshness: PriceFreshnessItem[];
  articles: ArticleSummary[];
  recommendations: RecommendationSummary[];
  alerts: AlertSummary[];
  healthDashboard: HealthDashboardResponse | null;
  onLogout: () => Promise<void>;
  onValidate: (action: () => Promise<ValidationResponse>) => Promise<void>;
  onSaveSettings: (settingsPatch: SettingsPatchRequest) => Promise<void>;
  onStartSampleJob: () => Promise<void>;
  onAddSymbol: (symbol: string) => Promise<void>;
  onRemoveSymbol: (symbol: string) => Promise<void>;
  onImportCsv: (csvText: string) => Promise<void>;
  onStartPriceImport: () => Promise<void>;
  onIngestArticles: (sourceUrl: string) => Promise<void>;
  onAnalyzeArticle: (articleId: number) => Promise<void>;
  onGenerateRecommendations: () => Promise<void>;
  onRecommendationDecision: (
    recommendationId: number,
    decision: "accepted" | "rejected" | "ignored",
  ) => Promise<void>;
  onAcknowledgeAlert: (alertId: number) => Promise<void>;
}) {
  const [symbolInput, setSymbolInput] = useState("");
  const [csvText, setCsvText] = useState("");
  const [sourceUrl, setSourceUrl] = useState(
    "https://feeds.finance.yahoo.com/rss/2.0/headline?s=AAPL&region=US&lang=en-US",
  );
  const settingsByKey = useMemo(
    () => new Map(settings.map((setting) => [setting.key, setting])),
    [settings],
  );
  const freshnessBySymbol = useMemo(
    () => new Map(freshness.map((item) => [item.symbol, item])),
    [freshness],
  );
  const visibleSettings = useMemo(
    () =>
      settings.filter((setting) =>
        [
          "mariadb.host",
          "mariadb.port",
          "mariadb.database",
          "mariadb.user",
          "alpaca.api_key",
          "alpaca.secret_key",
          "alpaca.data_base_url",
          "openai.api_key",
          "openai.default_model",
          "openai.base_url",
          "alerts.basic_threshold",
        ].includes(setting.key),
      ),
    [settings],
  );

  async function submitSymbol(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onAddSymbol(symbolInput);
    setSymbolInput("");
  }

  async function submitCsv(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onImportCsv(csvText);
    setCsvText("");
  }

  async function submitSource(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onIngestArticles(sourceUrl);
  }

  return (
    <>
      <section className="status-grid" aria-label="MVP status">
        <article className="status-card">
          <span>Admin</span>
          <strong>{user.username}</strong>
        </article>
        <article className="status-card">
          <span>Watchlist</span>
          <strong>{watchlist.length} symbols</strong>
        </article>
        <article className="status-card">
          <span>Prices</span>
          <strong>{freshness.filter((item) => item.candle_count > 0).length} with candles</strong>
        </article>
        <article className="status-card">
          <span>Articles</span>
          <strong>{articles.length} stored</strong>
        </article>
        <article className="status-card">
          <span>Alerts</span>
          <strong>{alerts.filter((item) => item.status === "active").length} active</strong>
        </article>
      </section>

      <section className="phase-grid" aria-label="Configuration checks">
        <button className="action-card" type="button" onClick={() => onValidate(api.testMariaDb)}>
          Test MariaDB settings
        </button>
        <button className="action-card" type="button" onClick={() => onValidate(api.testAlpaca)}>
          Test Alpaca settings
        </button>
        <button className="action-card" type="button" onClick={() => onValidate(api.testOpenAI)}>
          Test OpenAI settings
        </button>
      </section>

      <section className="health-panel" aria-labelledby="health-title">
        <div className="panel-header">
          <h2 id="health-title">MVP health</h2>
          <span className={`status-pill ${healthDashboard?.status ?? "running"}`}>
            {healthDashboard?.status ?? "loading"}
          </span>
        </div>
        {healthDashboard ? (
          <div className="health-list">
            {Object.entries(healthDashboard.checks).map(([key, check]) => (
              <article className="health-row" key={key}>
                <strong>{key.replace(/_/g, " ")}</strong>
                <span className={`status-pill ${check.status}`}>{check.status}</span>
                <p>{check.message}</p>
              </article>
            ))}
          </div>
        ) : (
          <p className="empty-state">Health checks are loading.</p>
        )}
      </section>

      <section className="alerts-panel" aria-labelledby="alerts-title">
        <div className="panel-header">
          <h2 id="alerts-title">Dashboard alerts</h2>
        </div>
        {alerts.length === 0 ? (
          <p className="empty-state">No dashboard alerts.</p>
        ) : (
          <div className="alert-list">
            {alerts.map((alert) => (
              <article className="alert-row" key={alert.id}>
                <div>
                  <strong>{alert.title}</strong>
                  <span>{alert.symbol ?? "System"}</span>
                </div>
                <p>{alert.message}</p>
                <span className={`status-pill ${alert.status === "active" ? "running" : "succeeded"}`}>
                  {alert.status}
                </span>
                <button
                  type="button"
                  disabled={alert.status !== "active"}
                  onClick={() => onAcknowledgeAlert(alert.id)}
                >
                  Acknowledge
                </button>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="recommendations-panel" aria-labelledby="recommendations-title">
        <div className="panel-header">
          <h2 id="recommendations-title">Recommendations</h2>
          <button type="button" onClick={onGenerateRecommendations}>
            Generate Balanced
          </button>
        </div>
        {recommendations.length === 0 ? (
          <p className="empty-state">No recommendations generated.</p>
        ) : (
          <div className="recommendation-list">
            {recommendations.map((recommendation) => (
              <article className="recommendation-row" key={recommendation.id}>
                <div>
                  <strong>
                    {recommendation.symbol} {recommendation.category}
                  </strong>
                  <span>
                    Score {recommendation.score} · Confidence {recommendation.confidence}%
                  </span>
                </div>
                <p>{recommendation.explanation}</p>
                <div className="decision-actions">
                  <button
                    type="button"
                    onClick={() => onRecommendationDecision(recommendation.id, "accepted")}
                  >
                    Accept
                  </button>
                  <button
                    type="button"
                    onClick={() => onRecommendationDecision(recommendation.id, "rejected")}
                  >
                    Reject
                  </button>
                  <button
                    type="button"
                    onClick={() => onRecommendationDecision(recommendation.id, "ignored")}
                  >
                    Ignore
                  </button>
                </div>
                <span className="decision-label">
                  {recommendation.latest_decision?.decision ?? "undecided"}
                </span>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="articles-panel" aria-labelledby="articles-title">
        <div className="panel-header">
          <h2 id="articles-title">Articles</h2>
        </div>
        <form className="inline-form" onSubmit={submitSource}>
          <label>
            RSS source URL
            <input
              name="source_url"
              value={sourceUrl}
              onChange={(event) => setSourceUrl(event.target.value)}
              required
            />
          </label>
          <button type="submit">Ingest RSS</button>
        </form>
        {articles.length === 0 ? (
          <p className="empty-state">No articles stored.</p>
        ) : (
          <div className="article-list">
            {articles.map((article) => (
              <article className="article-row" key={article.id}>
                <div>
                  <strong>{article.title}</strong>
                  <span>{article.source.name}</span>
                </div>
                <p>{article.summary ?? "Pending analysis"}</p>
                <span className={`status-pill ${article.analysis_status === "analyzed" ? "succeeded" : "running"}`}>
                  {article.analysis_status}
                </span>
                <button
                  type="button"
                  disabled={article.analysis_status === "analyzed"}
                  onClick={() => onAnalyzeArticle(article.id)}
                >
                  Analyze
                </button>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="watchlist-panel" aria-labelledby="watchlist-title">
        <div className="panel-header">
          <h2 id="watchlist-title">Watchlist</h2>
        </div>
        <form className="inline-form" onSubmit={submitSymbol}>
          <label>
            Symbol
            <input
              name="symbol"
              value={symbolInput}
              onChange={(event) => setSymbolInput(event.target.value)}
              placeholder="AAPL"
              required
            />
          </label>
          <button type="submit">Add symbol</button>
        </form>

        <form className="csv-form" onSubmit={submitCsv}>
          <label>
            CSV import
            <textarea
              name="csv_text"
              value={csvText}
              onChange={(event) => setCsvText(event.target.value)}
              placeholder="symbol&#10;MSFT&#10;NVDA"
              required
            />
          </label>
          <button type="submit">Import CSV</button>
        </form>

        {watchlist.length === 0 ? (
          <p className="empty-state">No watchlist symbols yet.</p>
        ) : (
          <div className="watchlist-list">
            {watchlist.map((item) => {
              const freshnessItem = freshnessBySymbol.get(item.stock.symbol);
              return (
                <article className="watchlist-row" key={item.id}>
                  <div>
                    <strong>{item.stock.symbol}</strong>
                    <span>{freshnessItem?.latest_price_date ?? "No prices imported"}</span>
                  </div>
                  <div>
                    <span>{freshnessItem?.candle_count ?? item.candle_count} candles</span>
                    <span>{freshnessItem?.is_stale ? "Stale" : "Fresh"}</span>
                  </div>
                  <button type="button" onClick={() => onRemoveSymbol(item.stock.symbol)}>
                    Remove
                  </button>
                </article>
              );
            })}
          </div>
        )}
      </section>

      <section className="prices-panel" aria-labelledby="prices-title">
        <div className="panel-header">
          <h2 id="prices-title">Price data</h2>
          <button type="button" onClick={onStartPriceImport}>
            Import daily prices
          </button>
        </div>
        {freshness.length === 0 ? (
          <p className="empty-state">No price freshness rows yet.</p>
        ) : (
          <div className="freshness-list">
            {freshness.map((item) => (
              <article className="freshness-row" key={item.symbol}>
                <strong>{item.symbol}</strong>
                <span>{item.latest_price_date ?? "No prices"}</span>
                <span>{item.candle_count} candles</span>
                <span className={`status-pill ${item.is_stale ? "failed" : "succeeded"}`}>
                  {item.is_stale ? "stale" : "fresh"}
                </span>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="jobs-panel" aria-labelledby="jobs-title">
        <div className="panel-header">
          <h2 id="jobs-title">Jobs</h2>
          <button type="button" onClick={onStartSampleJob}>
            Run sample job
          </button>
        </div>
        {jobs.length === 0 ? (
          <p className="empty-state">No jobs have run yet.</p>
        ) : (
          <div className="job-list">
            {jobs.map((job) => (
              <article className="job-row" key={job.id}>
                <div>
                  <strong>{job.type}</strong>
                  <span>#{job.id}</span>
                </div>
                <div>
                  <span className={`status-pill ${job.status}`}>{job.status}</span>
                  <progress value={job.progress_percent} max="100" />
                </div>
                <p>{job.message}</p>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="settings-panel" aria-labelledby="settings-title">
        <div className="panel-header">
          <h2 id="settings-title">Admin settings</h2>
          <button type="button" onClick={onLogout}>
            Log out
          </button>
        </div>
        <AdminSettingsForm settingsByKey={settingsByKey} onSaveSettings={onSaveSettings} />
        <dl className="settings-list">
          {visibleSettings.map((setting) => (
            <div key={setting.key}>
              <dt>{setting.key}</dt>
              <dd>{setting.is_secret ? setting.display_value : String(setting.value ?? "")}</dd>
            </div>
          ))}
        </dl>
      </section>
    </>
  );
}
