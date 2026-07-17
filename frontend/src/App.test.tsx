import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function stock(symbol: string, id = 1) {
  return {
    id,
    symbol,
    name: null,
    exchange: null,
    asset_class: "us_equity",
    is_active: true,
    created_at: "2026-07-02T12:00:00",
    updated_at: "2026-07-02T12:00:00",
  };
}

function watchlistResponse(symbols: string[] = []) {
  return {
    symbols: symbols.map((symbol, index) => ({
      id: index + 1,
      stock: stock(symbol, index + 1),
      notes: null,
      created_at: "2026-07-02T12:00:00",
      latest_price_date: null,
      candle_count: 0,
    })),
  };
}

function freshnessResponse(symbols: string[] = []) {
  return {
    symbols: symbols.map((symbol) => ({
      symbol,
      latest_price_date: null,
      candle_count: 0,
      is_stale: true,
    })),
  };
}

function articlesResponse() {
  return {
    articles: [
      {
        id: 1,
        source: {
          id: 1,
          name: "Fixture Feed",
          source_type: "rss",
          url: "https://example.test/rss.xml",
          is_enabled: true,
          data_classification: "PRODUCTION",
          created_at: "2026-07-02T12:00:00",
          updated_at: "2026-07-02T12:00:00",
        },
        url: "https://example.test/aapl",
        canonical_url: "https://example.test/aapl",
        title: "AAPL demand improves",
        author: null,
        published_at: null,
        retrieved_at: "2026-07-02T12:00:00",
        summary: null,
        analysis_status: "pending",
        openai_audit_id: null,
        data_classification: "PRODUCTION",
        links: [],
        created_at: "2026-07-02T12:00:00",
        updated_at: "2026-07-02T12:00:00",
      },
    ],
  };
}

function recommendationsResponse() {
  return {
    recommendations: [
      {
        id: 2,
        symbol: "AAPL",
        profile: "balanced",
        category: "Strong Buy",
        score: 76,
        confidence: 68,
        explanation: "AAPL has a positive research signal. This is not trading advice.",
        generated_at: "2026-07-02T12:00:00",
        openai_audit_id: 3,
        data_classification: "PRODUCTION",
        inputs: [{ entity_type: "article_stock_link", entity_id: "1", weight: 90 }],
        latest_decision: null,
      },
    ],
  };
}

function alertsResponse() {
  return {
    alerts: [
      {
        id: 4,
        severity: "high",
        title: "AAPL Strong Buy signal",
        message: "Positive research signal generated.",
        symbol: "AAPL",
        related_entity_type: "recommendation",
        related_entity_id: "2",
        status: "active",
        created_at: "2026-07-02T12:00:00",
        acknowledged_at: null,
        data_classification: "PRODUCTION",
      },
    ],
  };
}

function healthResponse() {
  return {
    status: "warning",
    checks: {
      database: { status: "ok", message: "Database query succeeded." },
      price_freshness: { status: "warning", message: "No daily prices have been imported." },
      trading_boundary: {
        status: "ok",
        message: "No broker order, trade execution, or automated trading route is registered.",
      },
    },
    counts: { watchlist_symbols: 1, test_articles: 0 },
  };
}

const baseSettings = [
  {
    key: "mariadb.host",
    value: "localhost",
    is_secret: false,
    is_configured: true,
    display_value: "localhost",
  },
  {
    key: "mariadb.port",
    value: 3306,
    is_secret: false,
    is_configured: true,
    display_value: "3306",
  },
  {
    key: "mariadb.database",
    value: "llm_stocker_v3",
    is_secret: false,
    is_configured: true,
    display_value: "llm_stocker_v3",
  },
  {
    key: "mariadb.user",
    value: "llm_stocker",
    is_secret: false,
    is_configured: true,
    display_value: "llm_stocker",
  },
  {
    key: "mariadb.password",
    value: null,
    is_secret: true,
    is_configured: true,
    display_value: "********",
  },
  {
    key: "alpaca.api_key",
    value: null,
    is_secret: true,
    is_configured: true,
    display_value: "********",
  },
  {
    key: "alpaca.secret_key",
    value: null,
    is_secret: true,
    is_configured: true,
    display_value: "********",
  },
  {
    key: "alpaca.data_base_url",
    value: "https://data.alpaca.markets",
    is_secret: false,
    is_configured: true,
    display_value: "https://data.alpaca.markets",
  },
  {
    key: "openai.api_key",
    value: null,
    is_secret: true,
    is_configured: true,
    display_value: "********",
  },
  {
    key: "openai.default_model",
    value: "gpt-4.1-mini",
    is_secret: false,
    is_configured: true,
    display_value: "gpt-4.1-mini",
  },
  {
    key: "alerts.basic_threshold",
    value: 50,
    is_secret: false,
    is_configured: true,
    display_value: "50",
  },
];

const queuedJob = {
  id: 12,
  type: "sample",
  status: "queued",
  progress_percent: 0,
  message: "Sample job queued",
  related_entity_type: null,
  related_entity_id: null,
  celery_task_id: "celery-test-task",
  failure_details: null,
  created_at: "2026-07-02T12:00:00",
  started_at: null,
  completed_at: null,
  updated_at: "2026-07-02T12:00:00",
};

function installApiMock({
  setupRequired = false,
  authenticated = true,
  symbols = [],
}: {
  setupRequired?: boolean;
  authenticated?: boolean;
  symbols?: string[];
} = {}) {
  vi.mocked(fetch).mockImplementation(async (input, init) => {
    const url = new URL(String(input));
    const method = init?.method ?? "GET";

    if (url.pathname === "/api/setup/status") {
      return jsonResponse({
        setup_required: setupRequired,
        admin_configured: !setupRequired,
        required_settings_configured: !setupRequired,
      });
    }
    if (url.pathname === "/api/auth/me") {
      return jsonResponse({ authenticated, username: authenticated ? "admin" : "" });
    }
    if (url.pathname === "/api/settings" && method === "PATCH") {
      const body = JSON.parse(String(init?.body ?? "{}")) as {
        settings?: Record<string, unknown>;
      };
      const patched = baseSettings.map((setting) => {
        const value = body.settings?.[setting.key];
        if (value === undefined) {
          return setting;
        }
        if (setting.is_secret) {
          return { ...setting, value: null, is_configured: Boolean(value), display_value: "********" };
        }
        return { ...setting, value, is_configured: value !== "", display_value: String(value) };
      });
      return jsonResponse({ settings: patched });
    }
    if (url.pathname === "/api/settings") {
      return jsonResponse({ settings: baseSettings });
    }
    if (url.pathname === "/api/jobs") {
      return jsonResponse({ jobs: [] });
    }
    if (url.pathname === "/api/watchlist") {
      return jsonResponse(watchlistResponse(symbols));
    }
    if (url.pathname === "/api/prices/freshness") {
      return jsonResponse(freshnessResponse(symbols));
    }
    if (url.pathname === "/api/articles") {
      return jsonResponse(articlesResponse());
    }
    if (url.pathname === "/api/recommendations") {
      return jsonResponse(recommendationsResponse());
    }
    if (url.pathname === "/api/alerts") {
      return jsonResponse(alertsResponse());
    }
    if (url.pathname === "/api/health/dashboard") {
      return jsonResponse(healthResponse());
    }
    if (url.pathname === "/api/settings/test-openai" && method === "POST") {
      return jsonResponse({
        status: "ok",
        message: "OpenAI settings are configured. Live API call is deferred.",
        connection_checked: false,
      });
    }
    if (method === "POST" && url.pathname === "/api/jobs/sample") {
      return jsonResponse(queuedJob, 202);
    }
    if (method === "POST" && url.pathname === "/api/watchlist/symbols") {
      return jsonResponse(watchlistResponse(["AAPL"]), 201);
    }
    if (method === "POST" && url.pathname === "/api/prices/import") {
      return jsonResponse({ ...queuedJob, id: 22, type: "price_import" }, 202);
    }
    if (method === "POST" && url.pathname === "/api/articles/ingest") {
      return jsonResponse({ ...queuedJob, id: 23, type: "article_ingest" }, 202);
    }
    if (method === "POST" && url.pathname === "/api/articles/1/analyze") {
      return jsonResponse({ ...queuedJob, id: 24, type: "article_analysis" }, 202);
    }
    if (method === "POST" && url.pathname === "/api/recommendations/generate") {
      return jsonResponse({ ...queuedJob, id: 25, type: "recommendation_generation" }, 202);
    }
    if (method === "POST" && url.pathname === "/api/recommendations/2/decision") {
      return jsonResponse(
        {
          id: 9,
          recommendation_id: 2,
          decision: "accepted",
          notes: null,
          created_at: "2026-07-02T12:00:00",
        },
        201,
      );
    }
    if (method === "POST" && url.pathname === "/api/alerts/4/acknowledge") {
      return jsonResponse({ ...alertsResponse().alerts[0], status: "acknowledged" });
    }
    return jsonResponse({}, 404);
  });
}

describe("App", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
    document.cookie = "llm_stocker_v3_csrf=csrf-token";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    document.cookie = "llm_stocker_v3_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT";
  });

  it("renders the first-run setup wizard when setup is required", async () => {
    installApiMock({ setupRequired: true });

    render(<App />);

    expect(await screen.findByRole("heading", { name: "First-run setup" })).toBeInTheDocument();
    expect(screen.getByLabelText("Admin username")).toBeInTheDocument();
    expect(screen.getByLabelText("OpenAI API key")).toBeInTheDocument();
  });

  it("renders login when setup is complete but the user is unauthenticated", async () => {
    installApiMock({ authenticated: false });

    render(<App />);

    expect(await screen.findByRole("heading", { name: "Admin login" })).toBeInTheDocument();
    expect(screen.getByLabelText("Username")).toBeInTheDocument();
  });

  it("renders the authenticated MVP dashboard with masked secret settings", async () => {
    installApiMock({ symbols: ["AAPL"] });

    render(<App />);

    expect(await screen.findByText(/Research signals only/)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "MVP health" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Admin settings" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Articles" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Recommendations" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Dashboard alerts" })).toBeInTheDocument();
    expect(screen.getByText("openai.api_key")).toBeInTheDocument();
    expect(screen.getAllByText("********").length).toBeGreaterThan(0);
    expect(screen.queryByText("openai-secret")).not.toBeInTheDocument();
  });

  it("can save admin settings with the CSRF header without exposing secrets", async () => {
    installApiMock();

    render(<App />);

    await screen.findByRole("heading", { name: "Admin settings" });

    await userEvent.clear(screen.getByLabelText("OpenAI default model"));
    await userEvent.type(screen.getByLabelText("OpenAI default model"), "gpt-4.1");
    await userEvent.type(screen.getByLabelText("Alpaca API key"), "new-alpaca-key");
    await userEvent.type(screen.getByLabelText("Alpaca secret key"), "new-alpaca-secret");
    await userEvent.type(screen.getByLabelText("OpenAI API key"), "new-openai-key");
    await userEvent.click(screen.getByRole("button", { name: "Save admin settings" }));

    expect(
      await screen.findByText("Admin settings saved. Secret values remain masked."),
    ).toBeInTheDocument();
    const patchCall = vi.mocked(fetch).mock.calls.find(
      (call) => String(call[0]).endsWith("/api/settings") && call[1]?.method === "PATCH",
    );
    expect(patchCall?.[1]).toMatchObject({
      method: "PATCH",
      headers: expect.objectContaining({ "X-CSRF-Token": "csrf-token" }),
    });
    const body = JSON.parse(String(patchCall?.[1]?.body));
    expect(body.settings).toMatchObject({
      "alpaca.api_key": "new-alpaca-key",
      "alpaca.secret_key": "new-alpaca-secret",
      "openai.api_key": "new-openai-key",
      "openai.default_model": "gpt-4.1",
      "alpaca.data_base_url": "https://data.alpaca.markets",
    });
    expect(screen.queryByText("new-openai-key")).not.toBeInTheDocument();
  });

  it("can invoke a settings validation action with the CSRF header", async () => {
    installApiMock();

    render(<App />);

    await userEvent.click(await screen.findByRole("button", { name: "Test OpenAI settings" }));

    expect(
      await screen.findByText("OpenAI settings are configured. Live API call is deferred."),
    ).toBeInTheDocument();
    const postCall = vi.mocked(fetch).mock.calls.find((call) =>
      String(call[0]).endsWith("/api/settings/test-openai"),
    );
    expect(postCall?.[1]).toMatchObject({
      method: "POST",
      headers: expect.objectContaining({ "X-CSRF-Token": "csrf-token" }),
    });
  });

  it("can start jobs and market data actions with the CSRF header", async () => {
    installApiMock();

    render(<App />);

    await userEvent.click(await screen.findByRole("button", { name: "Run sample job" }));
    await userEvent.click(screen.getByRole("button", { name: "Import daily prices" }));

    expect(await screen.findByText("Daily price import queued.")).toBeInTheDocument();
    for (const path of ["/api/jobs/sample", "/api/prices/import"]) {
      const postCall = vi.mocked(fetch).mock.calls.find((call) => String(call[0]).endsWith(path));
      expect(postCall?.[1]).toMatchObject({
        method: "POST",
        headers: expect.objectContaining({ "X-CSRF-Token": "csrf-token" }),
      });
    }
  });

  it("can add a watchlist symbol with the CSRF header", async () => {
    installApiMock();

    render(<App />);

    await userEvent.type(await screen.findByLabelText("Symbol"), "AAPL");
    await userEvent.click(screen.getByRole("button", { name: "Add symbol" }));

    expect(await screen.findByText("AAPL added to the watchlist.")).toBeInTheDocument();
    const postCall = vi.mocked(fetch).mock.calls.find((call) =>
      String(call[0]).endsWith("/api/watchlist/symbols"),
    );
    expect(postCall?.[1]).toMatchObject({
      method: "POST",
      headers: expect.objectContaining({ "X-CSRF-Token": "csrf-token" }),
    });
  });

  it("can invoke article, recommendation, decision, and alert actions with CSRF", async () => {
    installApiMock({ symbols: ["AAPL"] });

    render(<App />);

    await userEvent.click(await screen.findByRole("button", { name: "Ingest RSS" }));
    await userEvent.click(screen.getByRole("button", { name: "Analyze" }));
    await userEvent.click(screen.getByRole("button", { name: "Generate Balanced" }));
    await userEvent.click(screen.getByRole("button", { name: "Accept" }));
    await userEvent.click(screen.getByRole("button", { name: "Acknowledge" }));

    expect(await screen.findByText("Alert acknowledged.")).toBeInTheDocument();
    for (const path of [
      "/api/articles/ingest",
      "/api/articles/1/analyze",
      "/api/recommendations/generate",
      "/api/recommendations/2/decision",
      "/api/alerts/4/acknowledge",
    ]) {
      const postCall = vi.mocked(fetch).mock.calls.find((call) => String(call[0]).endsWith(path));
      expect(postCall?.[1]).toMatchObject({
        method: "POST",
        headers: expect.objectContaining({ "X-CSRF-Token": "csrf-token" }),
      });
    }
  });
});
