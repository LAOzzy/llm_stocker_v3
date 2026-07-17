# LLM Stocker V3 - Project Documentation First Draft

**Project name:** LLM Stocker V3  
**Document status:** First draft  
**Target platform:** Raspberry Pi 5, 16 GB RAM  
**Primary purpose:** Local-only stock research, recommendation, alerting, backtesting, and simulation system using Alpaca, OpenAI/ChatGPT, MariaDB, and free/public data sources.

---

## 1. Executive Summary

LLM Stocker V3 is a local web-based application that uses OpenAI/ChatGPT, Alpaca stock data, free financial/news/blog/SEC/fundamental data, historical price data, and persistent MariaDB storage to help identify promising U.S. domestic common stocks and alert when existing positions may need to be sold or reviewed.

Version 1 is strictly a **decision-support and alerting system**. It does not place real trades. However, the architecture must be organized so future Alpaca trading support can be added cleanly without rewriting the core recommendation, scoring, portfolio, and audit systems.

The system should:

- Discover new stock opportunities.
- Monitor watchlisted and manually entered portfolio holdings.
- Generate recommendations across multiple scoring profiles.
- Issue alerts through dashboard, email, and email-to-SMS.
- Use ChatGPT to analyze articles, blogs, SEC filings, and final recommendation explanations.
- Store all major inputs, outputs, prompts, responses, scores, and decisions for auditability.
- Backtest strategies against historical price data, historical fundamentals, and historical article/filing sentiment when available.
- Run locally on a Raspberry Pi using Docker Compose for app services, while connecting to a locally installed MariaDB server.

---

## 2. Version 1 Scope

### 2.1 In Scope

Version 1 must support:

- U.S. domestic common stocks only.
- Manual watchlist management.
- CSV watchlist import.
- Discovery of new stock opportunities outside the watchlist.
- Manual portfolio position entry.
- Alpaca as the primary stock price provider.
- Optional future free fallback price provider if one is identified.
- 8 years of daily historical price data stored in MariaDB.
- Streaming/current price monitoring for watchlist stocks.
- Free/public news, blog, RSS, web-search, SEC, and fundamental data.
- Article and SEC filing ingestion, compression, storage, and analysis.
- Source and author reliability scoring.
- Article-to-stock linking using ChatGPT.
- Per-stock sentiment and impact scoring.
- Recommendation categories:
  - Strong Buy
  - Buy
  - Watch
  - Hold
  - Sell-Risk
  - Strong Sell
- Multiple scoring profiles:
  - Conservative
  - Balanced
  - Aggressive
  - Custom
- Balanced as the default scoring profile.
- Recommendations generated and stored per scoring profile.
- Backtesting in Version 1.
- Simulated portfolios in Version 1.
- Risk-based simulated position sizing.
- Configurable starting cash for simulated portfolios.
- Default simulated portfolio risk per trade of 2%.
- Volatility/trend-based stop-loss suggestions.
- Alerts through dashboard, email, and email-to-SMS.
- Admin settings page.
- First-run setup wizard.
- System health dashboard.
- Maintenance mode.
- Scheduled backups and restore wizard.
- On-demand CSV and PDF exports.
- Persistent searchable chat history.
- LLM agent capable of safe operational jobs and proposal/confirmation configuration changes.
- Docker Compose deployment on Raspberry Pi.
- Local MariaDB server outside Docker.
- Redis inside Docker Compose.
- Celery background workers.
- FastAPI backend.
- React frontend.
- Pytest backend tests.
- Vitest frontend tests.

### 2.2 Out of Scope for Version 1

Version 1 will not include:

- Real trade placement.
- Automated trading.
- Multi-user support.
- Paid data feeds.
- Mobile-first design.
- Twilio or real SMS provider.
- GitHub Actions CI/CD.
- Tax/regulatory tracking implementation.
- Financial-advice disclaimer requirement.
- Manual UI weight editor for scoring profiles.
- Broker integrations other than future-ready Alpaca organization.

---

## 3. Future Version 2 Scope

Version 2 candidates include:

- Alpaca trading integration.
- Manual trade ticket generation.
- Manual approval before placing Alpaca orders.
- Alpaca paper-trading automation.
- Fully automated trading after enough testing.
- Multi-user support.
- Paid data sources.
- Improved mobile support.
- Advanced broker/data integrations.
- Regulatory/tax awareness features.

Future automated trading must include safeguards:

- Max daily loss.
- Max position size.
- Allowed symbols.
- Blocked symbols.
- Market-hours-only setting.
- Emergency stop / kill switch.
- Paper-trading validation before live trading.
- Manual approval mode before full automation.
- Full audit logging for generated and placed trades.

Future regulatory/tax awareness should include:

- Wash-sale tracking.
- Short-term vs long-term gain visibility.
- Exportable trade history.
- Clear distinction that the app tracks data but does not replace tax/accounting software.

---

## 4. Target Architecture

### 4.1 High-Level Components

```text
React Frontend
    |
    | REST API / WebSocket / Server-Sent Events where useful
    v
FastAPI Backend
    |
    | SQLAlchemy / MariaDB client
    v
Local MariaDB Server

FastAPI Backend
    |
    | Celery tasks
    v
Redis Broker / Celery Workers

External Services:
- Alpaca Market Data
- OpenAI API
- RSS feeds
- Free/public web/news sources
- SEC EDGAR
- Free fundamentals sources
- SMTP / Office 365 SMTP
```

### 4.2 Deployment Model

Application services run in Docker Compose:

- Backend API container.
- Frontend container.
- Celery worker container.
- Celery scheduler/beat container if needed.
- Redis container.

MariaDB is installed locally on the Raspberry Pi and is not managed by Docker Compose.

### 4.3 Design Principles

- Local-first and single-user for Version 1.
- Clean boundaries between market data, analysis, recommendation, notification, and future trading modules.
- Store raw inputs and generated outputs for auditability.
- Use background jobs for expensive work.
- Keep UI clean with progressive disclosure.
- Make all editable configuration available through the admin UI where practical.
- Preserve test/demo data isolation from production data.
- Use proposal-and-confirmation workflow for risky LLM-managed changes.

---

## 5. Recommended Repository Structure

```text
/
├── AGENTS.md
├── README.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── alpaca/
│   │   │   ├── openai/
│   │   │   ├── ingestion/
│   │   │   ├── scoring/
│   │   │   ├── recommendations/
│   │   │   ├── notifications/
│   │   │   ├── backtesting/
│   │   │   ├── portfolios/
│   │   │   ├── backups/
│   │   │   └── health/
│   │   ├── workers/
│   │   └── main.py
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── routes/
│   │   ├── state/
│   │   ├── styles/
│   │   └── main.tsx
│   ├── tests/
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── database/
│   ├── migrations/
│   ├── seed/
│   └── schema-notes.md
├── docs/
│   ├── architecture.md
│   ├── requirements.md
│   ├── database-schema.md
│   ├── api-design.md
│   ├── local-development.md
│   ├── raspberry-pi-deployment.md
│   ├── testing.md
│   ├── backup-restore.md
│   ├── ui-wireframes.md
│   ├── user-stories.md
│   ├── roadmap.md
│   └── branch-promotion.md
├── scripts/
│   ├── dev/
│   ├── backup/
│   ├── restore/
│   └── maintenance/
└── exports/
```

---

## 6. Branching and Promotion Workflow

The repository already has:

- `dev`: active development and unit testing.
- `qual`: qualification testing.
- `master`: stable production branch.

Promotion path:

```text
dev -> qual -> master
```

### 6.1 Version 1 CI/CD Position

Version 1 uses manual testing and manual promotion. GitHub Actions may be added later.

### 6.2 Dev to Qual Checklist

Before promoting from `dev` to `qual`:

- Backend unit tests pass with pytest.
- Frontend unit tests pass with Vitest.
- Database migrations apply cleanly to a fresh development database.
- Seed data loads successfully.
- Test/demo data remains marked and isolated.
- Docker Compose stack starts successfully.
- First-run wizard works in a fresh environment.
- No real API keys, secrets, or local-only settings are committed.
- Major feature documentation is updated.
- Manual smoke tests pass for affected features.

### 6.3 Qual to Master Checklist

Before promoting from `qual` to `master`:

- Full manual qualification checklist passes.
- Backup and restore test passes.
- Alert notification test passes.
- Alpaca fetch test passes using configured credentials.
- OpenAI model list and test call pass using configured credentials.
- Article ingestion test passes.
- Recommendation generation test passes.
- Backtest test passes.
- System health dashboard shows expected status.
- No test/demo data appears in production scans unless explicitly enabled.
- User-facing documentation is current.

---

## 7. Codex / AGENTS.md Guidance

Create an `AGENTS.md` file with instructions for Codex.

Codex should:

- Prefer larger, coherent feature chunks.
- Update documentation as part of each feature chunk.
- Run relevant tests before summarizing changes.
- Keep secrets out of the repository.
- Respect the `dev -> qual -> master` flow.
- Keep test/demo data marked and isolated.
- Avoid touching production settings or real API keys.
- Add or update tests for new features.
- Use fake/demo symbols in seed data.
- Clearly summarize files changed, tests run, and any known issues.

Codex should not:

- Add real trading execution to Version 1.
- Hard-code credentials.
- Mix test data with production data.
- Remove audit logging.
- Implement destructive admin operations without confirmation safeguards.

---

## 8. First-Run Setup Wizard

The app should block normal use until required setup is complete.

### 8.1 Required Setup

- Create local admin login.
- Configure MariaDB connection.
- Configure Alpaca API settings.
- Configure OpenAI API key.
- Select OpenAI model from model list retrieved from OpenAI.
- Configure basic alert thresholds.

### 8.2 Optional Setup

Optional steps may be skipped and completed later from the admin page:

- SMTP / Office 365 SMTP settings.
- Email-to-SMS gateway.
- Initial watchlist.
- Backup target.
- Advanced alert thresholds.
- Source reliability settings.

---

## 9. Authentication and Security

Version 1 is local-only and single-admin.

Requirements:

- Simple local admin login.
- One user/admin account only.
- Version 2 may support multi-user.
- API keys and credentials should not be stored in plaintext if a practical local encryption method is available.
- Admin access is required for configuration, backup/restore, source management, and maintenance mode.

Security is minimal because the app is LAN/local-only, but API keys, SMTP settings, and portfolio data should still be protected from casual access.

---

## 10. Admin Configuration

All editable configuration should be available in the admin UI where practical.

Admin settings include:

- Admin login/password.
- MariaDB connection settings.
- Alpaca API settings.
- OpenAI API key.
- OpenAI model selection.
- OpenAI available model list refresh.
- SMTP settings.
- Office 365 SMTP settings.
- Email-to-SMS settings.
- Alert thresholds.
- Alert severity delivery rules.
- Quiet hours.
- Alert cooldowns.
- Daily report schedules.
- Stock filters.
- Watchlist settings.
- Source reliability thresholds.
- Source disable/enable.
- Archive thresholds.
- Backup targets.
- Restore wizard.
- Maintenance mode.
- Scoring profile settings.
- System health thresholds.
- Disk space thresholds.

---

## 11. Market Data Requirements

### 11.1 Stock Universe

Version 1 only supports U.S. domestic common stocks.

Excluded:

- ETFs.
- REITs.
- ADRs.
- Preferred shares.
- OTC stocks.
- Crypto.
- Foreign listings.

### 11.2 Stock Universe Filters

The app should use checkbox-based filters to control which stocks are scanned.

Potential filters:

- Manual watchlist.
- S&P 500.
- NASDAQ 100.
- Dow Jones.
- Russell 1000 / Russell 2000.
- Large cap.
- Mid cap.
- Small cap.
- High-volume stocks.
- Dividend stocks.
- Growth stocks.
- Value stocks.
- Sector filters.
- All eligible U.S. common stocks later.

### 11.3 Price Data

- Alpaca is the primary price source.
- Store 8 years of daily historical candles in MariaDB.
- Watchlist stocks can use streaming/current data.
- Candidate discovery can use daily data first.
- Once a candidate becomes watchlisted, it can receive streaming/current monitoring.

---

## 12. Watchlist Requirements

The watchlist starts as manually populated.

Features:

- Manual add/remove.
- CSV import.
- Search/filter watchlist.
- LLM/correlation suggestions to add/remove stocks.
- Proposal-and-confirmation workflow for LLM-managed changes.
- Streaming/current data for watchlist stocks.
- Ability to promote discovered candidates into watchlist.

---

## 13. Portfolio Requirements

Version 1 supports manual portfolio position entry.

Position fields:

- Symbol.
- Number of shares.
- Trade/purchase price.
- Trade/purchase date.
- Notes.
- Tags.

Portfolio data supports:

- Sell-risk alerts.
- Strong sell alerts.
- Volatility/trend-based stop-loss suggestions.
- Take-profit alerts.
- Loss warning alerts.
- Trailing stop alerts.
- Export to CSV.
- Restore from backup.

---

## 14. News, Blog, RSS, and Web Search Ingestion

Version 1 uses free/public sources only.

Supported ingestion types:

- RSS feeds.
- Blogs.
- News sites.
- Web search for stock-specific articles.
- Fresh web search from the chat interface.
- Automatic discovery of new sources.

The app should reduce manual source curation by including a source discovery feature.

Fresh web search results used by the chat/search interface should be stored in the database and included in source reliability tracking when applicable.

---

## 15. Article Storage and Retention

Articles should store:

- URL.
- Title.
- Full text.
- Summary.
- Source.
- Author.
- Published date.
- Retrieved date.
- Linked stocks.
- Per-stock sentiment scores.
- Per-stock impact scores.
- Per-stock confidence.
- Per-stock reasoning summary.
- Extracted claims/predictions.
- Claim evaluation timeframe.
- Source reliability at time of processing.
- Author reliability at time of processing.
- Raw OpenAI prompt/response references.

Retention:

- Active retention default: 3 years.
- Archive older full text in compressed format.
- Keep metadata and summaries searchable.
- Allow full archived content retrieval when needed.
- Retention settings configurable from admin page.
- Admin can archive more aggressively if disk space is low.

---

## 16. Article-to-Stock Linking

Articles should have a many-to-many relationship with stocks.

ChatGPT should automatically identify:

- Explicit ticker mentions.
- Company names without tickers.
- Competitors.
- Suppliers.
- Customers.
- Sector peers.
- Related stocks affected by the article.

Generated links are saved automatically but can be corrected later.

For each article-stock link, store:

- Symbol.
- Relationship type.
- Sentiment score from -100 to +100.
- Impact score from -100 to +100.
- Confidence score.
- Reasoning summary.
- Expected impact timeframe.
- Extracted claim/prediction if present.

---

## 17. SEC Filing Requirements

Version 1 should integrate with free SEC EDGAR sources.

Supported filings:

- 10-K.
- 10-Q.
- 8-K.
- Insider transactions where available.

Requirements:

- Download filings.
- Store original filing content locally in compressed form.
- Store filing metadata.
- Link filings to stock symbols.
- Queue filing analysis through Celery.
- Use ChatGPT to summarize filings.
- Extract risk/opportunity signals.
- Store prompt/response audit data.

---

## 18. Fundamentals Requirements

Use free fundamentals data where available.

Store history over time for:

- Market cap.
- P/E ratio.
- Earnings.
- Revenue.
- Debt.
- Dividend yield.
- Sector.
- Industry.
- Other available useful metrics.

Historical fundamentals support:

- Trend analysis.
- Recommendation scoring.
- Backtesting.
- Correlation with news and filings.

---

## 19. Source and Author Reliability

Reliability score scale:

```text
0 to 100
```

Defaults:

- New/unrated source: 50/100.
- Auto-approval threshold: 70/100.

Reliability levels:

- Overall source reliability.
- Overall author reliability.
- Source reliability by sector.
- Author reliability by sector.
- Source reliability by article/event type.
- Author reliability by article/event type.

The source-level score can be influenced by the average accuracy of authors on that source.

Reliability categories include:

- Stock sector.
- Earnings.
- Product news.
- Macroeconomics.
- Analyst opinion.
- SEC filings.
- Management changes.
- Legal/regulatory.
- Mergers/acquisitions.
- Dividends.
- General market commentary.

Reliability should be a weighting factor in recommendation scoring.

Low-reliability sources should still be stored, searchable, and visible, but they may have reduced or zero influence depending on settings.

---

## 20. Claim Extraction and Reliability Evaluation

ChatGPT should extract claims/predictions from articles and filings when possible.

A claim should include:

- Related stock.
- Direction: bullish, bearish, neutral, risk, opportunity.
- Expected timeframe if stated.
- Default timeframe of 3 months if missing.
- Confidence.
- Outcome to check later.
- Source.
- Author.

Evaluation:

- If timeframe is stated, evaluate using that timeframe.
- If not stated, evaluate after 3 months.
- Store actual outcome and whether claim was accurate.
- Adjust source and author reliability automatically.

Reliability history should show:

- Original claim.
- Timeframe.
- Actual stock movement/outcome.
- Score adjustment.
- Source/author impact.
- Linked article and stock.

---

## 21. Recommendation and Scoring Engine

### 21.1 Recommendation Categories

```text
Strong Buy
Buy
Watch
Hold
Sell-Risk
Strong Sell
```

### 21.2 Score Scales

Sentiment and impact:

```text
-100 to +100
```

Final recommendation confidence:

```text
-100 to +100
```

### 21.3 Decision Pipeline

1. Gather price, fundamentals, news, filings, reliability, and portfolio context.
2. Calculate quantitative scores.
3. Apply source/author reliability weighting.
4. Apply scoring profile weights.
5. Generate recommendation candidate.
6. Use ChatGPT to create human-readable final recommendation and reasoning.
7. Store all inputs, outputs, prompts, responses, scores, and explanations.

### 21.4 Scoring Profiles

Profiles:

- Conservative.
- Balanced.
- Aggressive.
- Custom.

Default:

- Balanced.

Each profile has:

- Its own weights.
- Its own alert thresholds.
- Its own recommendations.
- Its own backtesting results.
- Its own performance history.

A stock may have different recommendations under different profiles.

Dashboard should show scoring profiles side-by-side in a compact/filterable way.

### 21.5 Profile Weights

Profile weights include:

- Technical trends.
- Fundamentals.
- News/article sentiment.
- SEC filing signals.
- Source/author reliability.
- Backtest performance.
- Portfolio risk factors.

Weights are managed by LLM chat agent through proposal-and-confirmation, not by a cluttered manual editor.

The admin page must allow:

- Reset weights to defaults.
- View current weights.
- View weight change history.
- Preserve prior weight profiles when practical.

---

## 22. Feedback and Automatic Tuning

Manual recommendation decisions should be stored separately from generated recommendations.

Manual decision statuses:

- Accepted.
- Rejected.
- Ignored.

Manual decisions should include optional notes.

The system should use accepted/rejected decisions as feedback to improve scoring weights over time.

Automatic scoring-weight changes must have guardrails:

- Maximum adjustment per week/month.
- Audit history.
- Before/after values.
- Reset-to-default option.

LLM-requested scoring changes require proposal and confirmation before applying.

---

## 23. Alerting Requirements

Alert channels:

- Dashboard.
- Email.
- Email-to-SMS gateway.

Alert severities:

- Info.
- Watch.
- Buy Candidate.
- Strong Buy.
- Sell-Risk.
- Strong Sell.
- System Warning.

Alerts should support:

- Configurable delivery channels per severity.
- Configurable quiet hours per channel.
- Urgent bypass of quiet hours.
- Configurable cooldowns to avoid duplicates.
- Configurable retry count and retry delay.
- Notification inbox/history.
- Delivery status.
- Retry attempts.
- Linked stock/recommendation/condition.

Configurable portfolio thresholds:

- Loss warning percentage.
- Take-profit percentage.
- Trailing stop percentage.
- Profile-specific thresholds.
- Per-stock overrides.
- Volatility/trend-based stop-loss suggestions.

---

## 24. Daily Reports

Reports:

- Pre-market report.
- After-market report.

Default schedules:

- 8:00 AM Eastern.
- 5:00 PM Eastern.

Schedule must be configurable from the admin page.

Reports should include:

- Top buy candidates.
- Strong buy candidates.
- Sell-risk alerts.
- Strong sell alerts.
- Major news/blog/filing impacts.
- Portfolio changes.
- Simulated portfolio changes.
- System health.
- Data freshness.

Reports should appear in dashboard and be sent by email.

Scheduled reports are not automatically saved as PDFs. PDF export is on demand only.

---

## 25. Backtesting Requirements

Backtesting is required in Version 1.

Backtests should use:

- Historical daily prices.
- Historical scoring rules.
- Historical fundamentals when available.
- Historical article/news sentiment when available.
- Historical SEC signals when available.

When historical article/filing coverage is incomplete, the UI must clearly label the limitation.

Benchmarks:

- S&P 500.
- NASDAQ 100.
- Relevant sector ETF when applicable.
- Buy-and-hold comparison for the same stock when applicable.

Metrics:

- Total return.
- Win rate.
- Average gain/loss.
- Max drawdown.
- Benchmark comparison.
- Sharpe ratio.
- Volatility.

Backtest results should be:

- Stored.
- Searchable/filterable.
- Exportable to CSV.
- Exportable to PDF on demand.
- Linked to scoring profiles.

---

## 26. Simulated Portfolio Requirements

Simulated portfolios are required in Version 1.

Features:

- Configurable starting cash.
- Risk-based position sizing.
- Default risk per trade: 2%.
- Suggested stop-loss based on volatility/trend data.
- Simulated buys/sells based on recommendations.
- Performance tracking over time.
- Comparison across scoring profiles.
- Export to CSV.
- Export to PDF on demand.

---

## 27. Chat / LLM Agent Requirements

The app should include a built-in chat/search interface.

The chat should use:

- Stored local data first.
- Fresh web search when needed for current stock/news questions.
- Clear labeling of whether answers use stored data, fresh results, or both.

Chat examples:

- Why is this stock recommended?
- What news affected this stock this week?
- Run a scan now.
- Reanalyze this article.
- Refresh Alpaca prices.
- Run this backtest.
- Adjust the Balanced profile to care more about fundamentals.
- Suggest stocks to remove from my watchlist.

### 27.1 Chat Threads

Requirements:

- Multiple named chat threads.
- Automatic topic-based thread name suggestions.
- Manual rename support.
- Searchable chat history.
- Linked compact cards for related entities:
  - Stocks.
  - Articles.
  - Recommendations.
  - Backtests.
  - Jobs.
  - Alerts.
  - Settings changes.

### 27.2 LLM Agent Permissions

Allowed with proposal-and-confirmation:

- Scoring profile weight changes.
- Alert threshold changes.
- Watchlist changes.
- Blocked symbols/sectors/industries.
- Data source changes.
- Reliability threshold changes.

Allowed to execute immediately when safe:

- Run scan now.
- Refresh prices.
- Reanalyze article.
- Rerun recommendation scoring.
- Run selected backtest.

Admin-page-only:

- Backup settings.
- Restore operations.
- Dangerous data deletion.
- Backup/restore configuration.

Long-running chat-triggered jobs should show progress directly in chat and also provide an optional link to job detail page.

All chat commands and triggered jobs must be audit logged.

---

## 28. Background Job Requirements

Use Celery with Redis.

Redis runs inside Docker Compose.

MariaDB stores durable job results and audit history.

Job types:

- Alpaca price fetch.
- Streaming data handling.
- Historical price import.
- RSS ingestion.
- Web search ingestion.
- Article processing.
- SEC filing download.
- SEC filing processing.
- Fundamentals import.
- OpenAI analysis.
- Claim evaluation.
- Source/author reliability update.
- Recommendation scoring.
- Backtesting.
- Simulated portfolio updates.
- Alert generation.
- Notification delivery.
- Backup.
- Archive/compression.
- System health checks.

Jobs should support:

- Priority.
- Status tracking.
- Progress updates.
- Retry handling.
- Failure details.
- Links to related entities.

---

## 29. System Health Dashboard

The app should include a dedicated health dashboard.

Show:

- Alpaca API status.
- OpenAI API status.
- SMTP status.
- Redis status.
- Celery worker status.
- Queue backlog.
- Failed jobs.
- MariaDB connectivity.
- MariaDB database size.
- Archive storage usage.
- Disk space usage.
- Free disk space.
- Last successful data fetch.
- Last successful OpenAI call.
- Last successful backup.
- Last successful recommendation scan.
- System warnings.

System warnings use the normal notification system with `System Warning` severity.

---

## 30. Maintenance Mode

The app should include maintenance mode.

When enabled, it can pause:

- Scans.
- Alerts.
- Background jobs.
- Notifications.
- Scheduled backups.

Maintenance mode should:

- Still allow admin access.
- Show a visible dashboard warning.
- Support optional automatic expiration, such as enabling for 1 hour.
- Allow scheduled backups to continue only if explicitly configured.

---

## 31. Backup and Restore

### 31.1 Backup Targets

Supported backup targets:

- Local disk.
- External USB drive.
- Network share/NAS.

The app should support moving existing backups to newly selected backup media.

### 31.2 Backup Contents

Backups should include:

- MariaDB database dump.
- Compressed article archives.
- Compressed SEC filing archives.
- Configuration/settings.
- Relevant logs.
- Docker volumes where applicable.

### 31.3 Backup Features

- Automatic scheduled backups.
- Configurable schedule.
- Admin page showing last successful backup.
- Admin page showing available restore points.
- System warning on backup failure.

### 31.4 Restore Wizard

Version 1 should include an admin restore wizard.

Supported restore types:

- Full application restore.
- Selective restore.

Selective restore categories:

- Settings.
- Portfolio data.
- Articles/archives.
- SEC filings.
- Recommendations.
- Backtests.
- Logs.

Restore wizard should include:

- Restore point selection.
- Pre-restore validation.
- Confirmation steps.
- Rollback guidance.

---

## 32. Import and Export Requirements

### 32.1 CSV Import

- Watchlist CSV import.
- Validate symbols.
- Avoid importing test/demo symbols into production scans accidentally.

### 32.2 CSV Export

Export supported for:

- Watchlists.
- Portfolio holdings.
- Recommendations.
- Alerts.
- Backtest results.

Export options:

- Export current filtered results.
- Export all records.
- Exclude test/demo data by default.
- Include test/demo data only when explicitly selected.

### 32.3 PDF Export

PDF export is on demand only.

Supported PDF reports:

- Daily summary reports.
- Recommendation detail reports.
- Backtest results.
- Simulated portfolio performance.
- System health snapshots.

PDF library choice is left to Codex.

---

## 33. Test/Demo Data Requirements

Seed data should use fake/demo symbols, not real symbols.

All test/demo data must be clearly marked, for example:

```text
is_test_data = true
```

or:

```text
data_classification = TEST
```

Rules:

- Exclude test/demo data from production scans by default.
- Exclude test/demo data from production alerts by default.
- Exclude test/demo data from production recommendations by default.
- Exclude test/demo data from production exports by default.
- Include explicit export option to include test data.
- Provide admin/developer cleanup action to delete all test data.
- Cleanup action must only remove records marked as test/demo.

---

## 34. Blocked / Excluded Items

The app should support blocked:

- Symbols.
- Sectors.
- Industries.

Each blocked item should support a reason field:

- Too volatile.
- Not interested.
- Bad data.
- Manual exclusion.
- Custom note.

Behavior:

- Blocked items are excluded from new buy/discovery recommendations.
- Blocked items remain stored and historically searchable.
- If a blocked stock is already owned or manually tracked, it can still generate sell-risk/divest alerts.

---

## 35. Notes and Tags

Manual notes and tags are supported for:

- Stocks.
- Articles.
- Recommendations.
- Portfolio positions.

Notes/tags should be:

- Searchable.
- Filterable.

Example tags:

- Watch closely.
- Avoid.
- Dividend candidate.
- Needs research.

---

## 36. UI Requirements

### 36.1 General UI

- Modern React UI.
- Desktop/tablet-first.
- Future mobile usability considered.
- Light mode and dark mode.
- Strong contrast.
- Readable charts.
- Color coding with numeric labels for accessibility.
- Progressive disclosure to avoid clutter.

### 36.2 Dashboard

At-a-glance command center showing:

- Top buy candidates.
- Strong buy candidates.
- Sell-risk alerts.
- Strong sell alerts.
- Portfolio risk.
- Simulated portfolio changes.
- System health warnings.
- Data freshness.

Dashboard cards/widgets should be customizable:

- Show/hide.
- Reorder.
- Configure size/counts.

### 36.3 Recommendation Detail Page

Use both tabs and expandable panels.

Suggested tabs:

- Summary.
- Price/technical.
- News/articles.
- Fundamentals.
- SEC filings.
- Backtesting.
- Source/author reliability.
- Scoring profile comparison.
- Audit trail.

### 36.4 Charts

Charts should be used for:

- Stock price trends.
- Watchlist streaming price movement.
- Historical daily candles.
- Backtest performance.
- Simulated portfolio performance.
- Recommendation score history.
- Sentiment/impact over time.
- Source/author reliability over time.

Codex may choose the charting library. Apache ECharts should be evaluated first because it handles dense dashboards, time-series data, tooltips, zooming, and multiple chart types well.

---

## 37. Proposed REST API Areas

The FastAPI backend should expose REST endpoints for these resource areas.

Example endpoint groups:

```text
/api/auth
/api/setup
/api/settings
/api/stocks
/api/watchlists
/api/portfolio
/api/prices
/api/fundamentals
/api/articles
/api/sources
/api/authors
/api/sec-filings
/api/recommendations
/api/scoring-profiles
/api/alerts
/api/notifications
/api/backtests
/api/simulated-portfolios
/api/chat
/api/jobs
/api/health
/api/backups
/api/restores
/api/imports
/api/exports
/api/maintenance
/api/audit
```

### 37.1 Example Endpoint Sketches

```text
GET    /api/stocks
GET    /api/stocks/{symbol}
POST   /api/watchlists/{id}/symbols
DELETE /api/watchlists/{id}/symbols/{symbol}
POST   /api/watchlists/import-csv
GET    /api/recommendations
GET    /api/recommendations/{id}
POST   /api/recommendations/{id}/decision
POST   /api/backtests
GET    /api/backtests/{id}
POST   /api/chat/threads
POST   /api/chat/threads/{id}/messages
GET    /api/jobs/{id}
POST   /api/jobs/run-scan
GET    /api/health
POST   /api/backups/run
POST   /api/restores/validate
POST   /api/restores/execute
```

Detailed payloads should be developed in `docs/api-design.md`.

---

## 38. Proposed Database Schema Areas

A detailed schema should be created in `docs/database-schema.md`.

Primary tables should include:

- `users` or `admin_account`
- `settings`
- `stocks`
- `stock_prices_daily`
- `stock_prices_current`
- `watchlists`
- `watchlist_symbols`
- `portfolio_positions`
- `fundamentals_history`
- `articles`
- `article_contents`
- `article_archives`
- `article_stock_links`
- `article_claims`
- `sources`
- `authors`
- `source_reliability_scores`
- `author_reliability_scores`
- `reliability_events`
- `sec_filings`
- `sec_filing_archives`
- `sec_filing_stock_links`
- `scoring_profiles`
- `scoring_weights`
- `recommendations`
- `recommendation_scores`
- `recommendation_decisions`
- `alerts`
- `notifications`
- `notification_attempts`
- `backtests`
- `backtest_results`
- `simulated_portfolios`
- `simulated_trades`
- `chat_threads`
- `chat_messages`
- `chat_entity_links`
- `jobs`
- `job_events`
- `openai_audit_logs`
- `api_usage_costs`
- `blocked_symbols`
- `blocked_sectors`
- `blocked_industries`
- `notes`
- `tags`
- `entity_tags`
- `backups`
- `restore_points`
- `restore_jobs`
- `audit_logs`
- `maintenance_mode_events`

Most user-data tables should include:

- `id`
- `created_at`
- `updated_at`
- `is_test_data` or `data_classification`
- audit fields where appropriate

---

## 39. OpenAI Audit and Cost Tracking

The app should store full OpenAI usage details:

- Task type.
- Model.
- Prompt.
- Response.
- Parsed result.
- Token usage.
- Estimated cost.
- Related stock/article/filing/recommendation.
- Timestamp.

Task types include:

- Article analysis.
- SEC filing summary.
- Article-to-stock linking.
- Claim extraction.
- Final recommendation generation.
- Chat answer.
- Source discovery.
- Backtest explanation.
- Scoring profile adjustment proposal.

---

## 40. Testing Requirements

### 40.1 Backend Tests

Use Pytest.

Test areas:

- Unit tests.
- API tests.
- Database migration tests.
- Celery worker tests.
- Alpaca integration mocks.
- OpenAI integration mocks.
- RSS/source ingestion tests.
- SEC ingestion tests.
- Article-to-stock linking tests.
- Recommendation scoring tests.
- Backtesting tests.
- Notification tests.
- Backup/restore tests.
- Test/demo data isolation tests.

### 40.2 Frontend Tests

Use Vitest.

Test areas:

- Component tests.
- Form validation tests.
- Dashboard rendering tests.
- Admin settings tests.
- Recommendation detail UI tests.
- Chat UI tests.
- Import/export UI tests.
- Restore wizard UI tests.

### 40.3 Manual Tests

Manual testing checklists should cover:

- First-run setup wizard.
- Docker Compose startup.
- Alpaca fetch.
- OpenAI model list retrieval.
- SMTP test.
- Email-to-SMS test.
- Watchlist import.
- Article ingestion.
- SEC filing ingestion.
- Recommendation generation.
- Backtest run.
- Simulated portfolio update.
- Backup creation.
- Restore validation.
- Maintenance mode.
- Test data cleanup.

---

## 41. User Stories

### 41.1 Discover New Buy Candidate

As the user, I want the app to scan selected stock universes and recommend promising stocks, so I can find new investment opportunities.

Acceptance criteria:

- User selects filters.
- Scan runs.
- Recommendations appear by scoring profile.
- Recommendation includes explanation and supporting evidence.
- User can accept, reject, ignore, or add to watchlist.

### 41.2 Review Sell-Risk Alert

As the user, I want alerts when a manually entered holding appears risky, so I can decide whether to divest.

Acceptance criteria:

- Portfolio position is manually entered.
- Price and news/filing signals are monitored.
- Sell-risk or strong sell alert is generated.
- Alert links to recommendation explanation.
- Alert is delivered based on severity rules.

### 41.3 Run Backtest

As the user, I want to run backtests for a scoring profile, so I can evaluate whether the strategy would have performed well historically.

Acceptance criteria:

- User selects stock/filter/timeframe/profile.
- Backtest job runs.
- Results show metrics and benchmarks.
- Missing historical article coverage is labeled.
- Results are exportable.

### 41.4 Ask Chat Why a Stock Was Recommended

As the user, I want to ask the chat why a stock received a recommendation, so I can understand the reasoning quickly.

Acceptance criteria:

- Chat searches stored data.
- Chat may use fresh web search if needed.
- Answer links to related articles, filings, scores, and recommendations.
- Chat thread stores command and response.

### 41.5 Restore From Backup

As the user, I want to restore data from a backup using a wizard, so I can recover from mistakes or system failures.

Acceptance criteria:

- User selects restore point.
- Wizard validates restore point.
- User chooses full or selective restore.
- Confirmation is required.
- Restore job is tracked and audit logged.

---

## 42. Local Development Setup Draft

Create `.env.example` with placeholders for:

```text
APP_ENV=development
APP_BASE_URL=http://localhost:8000
FRONTEND_BASE_URL=http://localhost:5173

MARIADB_HOST=host.docker.internal
MARIADB_PORT=3306
MARIADB_DATABASE=llm_stocker_v3
MARIADB_USER=llm_stocker
MARIADB_PASSWORD=change_me

REDIS_URL=redis://redis:6379/0

ALPACA_API_KEY=
ALPACA_SECRET_KEY=
ALPACA_BASE_URL=

OPENAI_API_KEY=
OPENAI_DEFAULT_MODEL=

SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_USE_TLS=true

DEFAULT_TIMEZONE=America/New_York
```

Development commands should be finalized after implementation choices are made.

Draft commands:

```bash
# Start app services
docker compose up -d

# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# Frontend dev server
cd frontend
npm run dev
```

---

## 43. Raspberry Pi Deployment Draft

Deployment documentation should include:

- Install Docker.
- Install Docker Compose plugin.
- Install and configure MariaDB locally.
- Create database and app user.
- Clone repo.
- Checkout `master` for stable deployment.
- Configure `.env` or first-run wizard.
- Start Docker Compose stack.
- Configure services to restart on reboot.
- Confirm app health dashboard.
- Configure backup target.
- Run first backup.

---

## 44. Open Questions / Items to Finalize

These items remain to be finalized in later documentation passes:

1. Exact free fundamentals data source.
2. Exact free news/web search source implementation.
3. Exact Alpaca data plan limitations.
4. Exact charting library.
5. Exact PDF generation library.
6. Exact database migration tool.
7. Exact ORM choice.
8. Exact frontend component library.
9. Exact OpenAI model defaults.
10. Exact backup archive format.
11. Exact compression strategy for articles and filings.
12. Exact system resource limits for Raspberry Pi.
13. Exact WebSocket/SSE approach for live progress and streaming watchlist updates.
14. Exact production URL/port.
15. Exact admin password reset process.

---

## 45. Suggested Implementation Phases for Codex

### Phase 1 - Project Skeleton

- Create repo structure.
- Add FastAPI skeleton.
- Add React skeleton.
- Add Docker Compose with backend, frontend, Redis.
- Add MariaDB connection config.
- Add `.env.example`.
- Add basic health endpoint.
- Add Pytest and Vitest setup.

### Phase 2 - First-Run Wizard and Admin Settings

- Admin login.
- First-run wizard.
- Settings storage.
- MariaDB config validation.
- Alpaca config validation.
- OpenAI config validation and model list retrieval.
- SMTP config validation.

### Phase 3 - Stocks, Watchlist, and Price Data

- Stock table.
- Watchlist tables.
- Manual watchlist UI.
- CSV import.
- Alpaca daily historical fetch.
- Store 8 years of daily candles.
- Current/streaming watchlist price framework.

### Phase 4 - Background Jobs

- Celery/Redis integration.
- Job table and status tracking.
- Job progress updates.
- Job detail UI.
- Chat-triggered safe jobs.

### Phase 5 - Articles, Sources, and Reliability

- Source and author tables.
- RSS ingestion.
- Article storage.
- ChatGPT article analysis.
- Article-to-stock linking.
- Sentiment/impact scoring.
- Claim extraction.
- Source/author reliability basics.

### Phase 6 - SEC and Fundamentals

- SEC EDGAR ingestion.
- Compressed filing storage.
- Filing analysis queue.
- Free fundamentals ingestion.
- Fundamentals history.

### Phase 7 - Recommendation Engine

- Scoring profiles.
- Weighted scoring model.
- Recommendation generation.
- ChatGPT final explanation.
- Recommendation detail UI.
- Manual accepted/rejected/ignored decisions.

### Phase 8 - Alerts and Notifications

- Alert generation.
- Notification history.
- Dashboard alerts.
- SMTP email.
- Email-to-SMS.
- Retry/cooldown/quiet hours.
- Daily reports.

### Phase 9 - Backtesting and Simulated Portfolios

- Backtest engine.
- Benchmark comparisons.
- Simulated portfolios.
- Risk-based sizing.
- Stop-loss suggestion.
- Charts and exports.

### Phase 10 - Chat Agent and Operational Control

- Persistent chat threads.
- Entity-linked compact cards.
- Stored-data search.
- Fresh web search storage.
- Proposal-and-confirmation workflow.
- LLM-managed scoring/threshold/source/watchlist changes.

### Phase 11 - Backup, Restore, Maintenance, and Health

- System health dashboard.
- Disk monitoring.
- API/worker monitoring.
- Backup scheduler.
- Backup target management.
- Restore wizard.
- Maintenance mode.

### Phase 12 - Polish, Docs, and Qualification

- UI polish.
- Dark/light mode contrast.
- Test/demo cleanup.
- Documentation updates.
- Manual promotion checklists.
- Qual testing.

---

## 46. Initial MVP Recommendation

Although Version 1 is large, the first buildable MVP should focus on:

1. FastAPI + React + Docker Compose skeleton.
2. MariaDB connection and settings.
3. Admin login and first-run wizard.
4. Manual watchlist.
5. Alpaca historical daily price import.
6. Basic dashboard.
7. OpenAI configuration and audit logging.
8. Article ingestion from a small set of RSS/free sources.
9. Basic article-to-stock analysis.
10. Basic recommendation generation for the Balanced profile.
11. Dashboard alerts only.
12. Pytest/Vitest test scaffolding.

Then iterate toward full Version 1.

