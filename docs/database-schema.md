# Database Schema

## Database Standards

- Engine: MariaDB.
- Migrations: Alembic.
- ORM: SQLAlchemy.
- Character set: `utf8mb4`.
- Timestamps: store UTC.
- Primary keys: integer or UUID, chosen consistently during implementation.
- User-data tables include `created_at`, `updated_at`, and `data_classification`.
- `data_classification` values: `PRODUCTION`, `TEST`.
- Production queries exclude test data unless explicitly requested.

## MVP Tables

### `admin_account`

Single local admin account.

Core fields:

- `id`
- `username`
- `password_hash`
- `created_at`
- `updated_at`
- `last_login_at`
- `is_active`

### `settings`

Stores non-secret configuration and encrypted secret references.

Core fields:

- `id`
- `key`
- `value_json`
- `is_secret`
- `created_at`
- `updated_at`

Secret values must not be stored directly in logs, API responses, or audit details.

### `stocks`

Eligible stock metadata.

Core fields:

- `id`
- `symbol`
- `company_name`
- `exchange`
- `sector`
- `industry`
- `is_active`
- `is_excluded`
- `exclusion_reason`
- `created_at`
- `updated_at`
- `data_classification`

### `watchlist_symbols`

MVP uses a single watchlist.

Core fields:

- `id`
- `symbol`
- `notes`
- `created_at`
- `updated_at`
- `data_classification`

### `stock_prices_daily`

Daily historical candles from Alpaca.

Core fields:

- `id`
- `symbol`
- `price_date`
- `open`
- `high`
- `low`
- `close`
- `volume`
- `source`
- `retrieved_at`
- `created_at`
- `data_classification`

Unique constraint:

- `symbol`, `price_date`, `source`, `data_classification`

### `sources`

Article/news/RSS source records.

Core fields:

- `id`
- `name`
- `source_type`
- `url`
- `is_enabled`
- `created_at`
- `updated_at`
- `data_classification`

### `articles`

Article metadata.

Core fields:

- `id`
- `source_id`
- `url`
- `canonical_url`
- `title`
- `author`
- `published_at`
- `retrieved_at`
- `summary`
- `created_at`
- `updated_at`
- `data_classification`

Unique constraint:

- `canonical_url`, `data_classification`

### `article_contents`

Article body storage.

Core fields:

- `id`
- `article_id`
- `content_text`
- `content_hash`
- `compression_method`
- `created_at`

MVP may store uncompressed text first. Compression can be added before large-scale ingestion.

### `article_stock_links`

OpenAI-derived and corrected article-to-stock relationships.

Core fields:

- `id`
- `article_id`
- `symbol`
- `relationship_type`
- `sentiment_score`
- `impact_score`
- `confidence_score`
- `reasoning_summary`
- `created_at`
- `updated_at`
- `data_classification`

Score ranges:

- `sentiment_score`: -100 to 100.
- `impact_score`: -100 to 100.
- `confidence_score`: 0 to 100.

### `recommendations`

Generated recommendation records.

Core fields:

- `id`
- `symbol`
- `profile`
- `category`
- `score`
- `confidence`
- `explanation`
- `generated_at`
- `created_at`
- `data_classification`

MVP allowed profile:

- `balanced`

Allowed categories:

- `Strong Buy`
- `Buy`
- `Watch`
- `Hold`
- `Sell-Risk`
- `Strong Sell`

### `recommendation_inputs`

Stores references to evidence used for a recommendation.

Core fields:

- `id`
- `recommendation_id`
- `entity_type`
- `entity_id`
- `weight`
- `created_at`

### `recommendation_decisions`

Manual user decisions.

Core fields:

- `id`
- `recommendation_id`
- `decision`
- `notes`
- `created_at`

Allowed decisions:

- `accepted`
- `rejected`
- `ignored`

### `alerts`

Dashboard alerts.

Core fields:

- `id`
- `severity`
- `title`
- `message`
- `symbol`
- `related_entity_type`
- `related_entity_id`
- `status`
- `created_at`
- `acknowledged_at`
- `data_classification`

### `jobs`

Durable background job summary.

Core fields:

- `id`
- `job_type`
- `status`
- `progress_percent`
- `message`
- `related_entity_type`
- `related_entity_id`
- `celery_task_id`
- `created_at`
- `started_at`
- `completed_at`
- `failed_at`
- `failure_code`
- `failure_message`

### `job_events`

Job progress history.

Core fields:

- `id`
- `job_id`
- `event_type`
- `message`
- `progress_percent`
- `created_at`

### `openai_audit_logs`

OpenAI request/response audit and cost tracking.

Core fields:

- `id`
- `task_type`
- `model`
- `prompt_ref`
- `response_ref`
- `parsed_result_json`
- `input_tokens`
- `output_tokens`
- `estimated_cost`
- `related_entity_type`
- `related_entity_id`
- `created_at`
- `data_classification`

Large prompts/responses may be stored in separate content tables or files, but references must be durable.

### `audit_logs`

General application audit trail.

Core fields:

- `id`
- `actor_type`
- `action`
- `entity_type`
- `entity_id`
- `details_json`
- `created_at`

Audit details must redact secrets.

## Post-MVP Tables

Add these only when their feature phase starts:

- `portfolio_positions`
- `notification_attempts`
- `source_reliability_scores`
- `author_reliability_scores`
- `reliability_events`
- `article_claims`
- `sec_filings`
- `sec_filing_contents`
- `sec_filing_stock_links`
- `fundamentals_history`
- `scoring_profiles`
- `scoring_weights`
- `backtests`
- `backtest_results`
- `simulated_portfolios`
- `simulated_trades`
- `chat_threads`
- `chat_messages`
- `chat_entity_links`
- `backups`
- `restore_jobs`
- `maintenance_mode_events`
- `tags`
- `entity_tags`
- `notes`

Each deferred table needs its own migration, model, tests, and acceptance criteria in the phase that introduces it.

