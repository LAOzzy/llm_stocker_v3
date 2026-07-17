# Requirements

## Product Summary

LLM Stocker V3 is a local, single-admin stock research and alerting application for U.S. domestic common stocks. It uses Alpaca market data, OpenAI analysis, free/public article sources, MariaDB storage, and a React dashboard to help the user review research signals.

The product is a decision-support system. It does not place trades, submit orders, connect to broker execution flows, or provide regulated financial advice.

## Release Boundaries

### MVP

MVP is the first build target and includes:

- FastAPI backend, React/Vite/TypeScript frontend, Docker Compose, Redis, and local MariaDB connectivity.
- First-run setup wizard for local admin account, MariaDB connection, Alpaca credentials, OpenAI key/model, and basic alert thresholds.
- Single-admin login with hashed password and session authentication.
- Manual watchlist management and CSV watchlist import.
- Alpaca daily historical price import for watchlisted symbols.
- Basic dashboard with data freshness, watchlist status, recommendation summary, and dashboard-only alerts.
- OpenAI configuration, model validation, usage audit logging, and cost tracking.
- Article ingestion from a small configured set of RSS/free sources.
- Basic article-to-stock linking and article summary/sentiment analysis.
- Basic Balanced-profile recommendation generation.
- Pytest and Vitest scaffolding with passing baseline tests.

### Post-MVP V1

Post-MVP V1 may add:

- Additional scoring profiles: Conservative, Aggressive, and Custom.
- Email and email-to-SMS notifications.
- Manual portfolio position entry for sell-risk and loss/take-profit alerts.
- Source and author reliability tracking.
- Claim extraction and later outcome evaluation.
- SEC EDGAR ingestion for 10-K, 10-Q, 8-K, and available insider transaction data.
- Free fundamentals ingestion and historical fundamentals storage.
- Daily pre-market and after-market reports.
- Backup/restore wizard, maintenance mode, and full health dashboard.
- Backtesting and simulated portfolios after the core research pipeline is stable.
- CSV/PDF exports after the underlying data views are implemented.

### V2

V2 is the earliest release line that may include broker/trading workflows:

- Alpaca trading integration.
- Manual trade tickets.
- Paper-trading automation.
- Fully automated trading after explicit approval and a separate safety design.
- Multi-user support.
- Paid data sources.
- Tax/regulatory awareness features.

Any V2 trading work must include max daily loss, max position size, allowed/blocked symbols, market-hours restrictions, emergency stop, paper-trading validation, manual approval mode, and full audit logging.

## Functional Requirements

### Stock Universe

- Support U.S. domestic common stocks only.
- Exclude ETFs, REITs, ADRs, preferred shares, OTC stocks, crypto, and foreign listings.
- MVP scans only manually watchlisted stocks.
- Post-MVP V1 can add S&P 500, NASDAQ 100, Dow Jones, Russell 1000/2000, market-cap, volume, dividend, growth, value, and sector filters.

### Watchlists

- Support manual add/remove.
- Support CSV import with validation.
- Support search/filter in the UI.
- Allow discovered candidates to be promoted into the watchlist after MVP.
- LLM-suggested watchlist changes require proposal and confirmation.

### Market Data

- Use Alpaca as the primary price source.
- Store daily historical candles in MariaDB.
- MVP imports daily historical prices for watchlisted symbols.
- Post-MVP V1 may add streaming/current watchlist monitoring.
- Candidate discovery can use daily data first.

### Articles and Analysis

- MVP ingests a small configured RSS/free-source set.
- Store URL, title, source, author when available, published/retrieved dates, full text or extracted text, summary, linked stocks, sentiment, impact, confidence, and OpenAI audit references.
- OpenAI analysis must produce structured output that can be validated before storage.
- Fresh web search from chat is post-MVP unless implemented as a controlled source with storage and reliability tracking.

### Recommendations

Recommendation categories:

- Strong Buy
- Buy
- Watch
- Hold
- Sell-Risk
- Strong Sell

Display these as research signals and include a visible non-advice disclaimer in the UI.

MVP supports only the Balanced scoring profile. Post-MVP V1 can add Conservative, Aggressive, and Custom profiles.

Recommendation generation must:

- Gather price, article, source, and available stock context.
- Calculate deterministic quantitative scores before calling OpenAI.
- Use OpenAI for final human-readable explanation, not as the only scoring source.
- Store inputs, outputs, prompts, responses, scores, and explanation references.

### Alerts

MVP supports dashboard-only alerts.

Post-MVP V1 can add:

- Email.
- Email-to-SMS gateway.
- Quiet hours.
- Severity-specific delivery rules.
- Cooldowns.
- Retries.
- Notification history.

### LLM Agent

Allowed immediately:

- Run a scan.
- Refresh prices.
- Reanalyze an article.
- Rerun recommendation scoring.

Allowed only with proposal and confirmation:

- Scoring weight changes.
- Alert threshold changes.
- Watchlist changes.
- Blocked symbol/sector/industry changes.
- Source enable/disable changes.
- Reliability threshold changes.

Admin-page-only:

- Backup settings.
- Restore operations.
- Dangerous data deletion.
- Credential changes.

All chat commands, proposals, confirmations, and triggered jobs must be audit logged.

## Data Safety Requirements

- Test/demo data must be marked with `data_classification = TEST`.
- Production data must use `data_classification = PRODUCTION`.
- Production scans, alerts, recommendations, and exports exclude test data by default.
- Cleanup actions may delete only data marked as test/demo.
- Real API keys, SMTP credentials, portfolio records, backups, and OpenAI prompts/responses must not leak into logs or committed files.

## MVP Acceptance Criteria

MVP is complete when:

- First-run setup can configure the admin account, database connection, Alpaca settings, OpenAI settings, and alert thresholds.
- A user can log in and manage a manual watchlist.
- A CSV watchlist import validates symbols and rejects malformed rows.
- Alpaca daily historical prices can be imported for watchlisted symbols.
- A configured RSS source can ingest articles and store article records.
- OpenAI analysis can process an article using mocked tests and a real manual test when credentials are configured.
- The Balanced profile can generate and persist a basic recommendation with explanation and audit references.
- Dashboard-only alerts can be generated and viewed.
- Baseline backend and frontend tests pass.
- No real trading action is possible through UI, API, jobs, or chat.

