from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.services.openai_analysis import OpenAICompletion
from app.tasks.research import run_article_analysis_body, run_article_ingest_body


class FakeTaskResult:
    id = "research-task"


class InlineArticleIngestTask:
    def delay(self, job_id: int) -> FakeTaskResult:
        run_article_ingest_body(job_id)
        return FakeTaskResult()


class InlineArticleAnalysisTask:
    def delay(self, job_id: int, article_id: int, use_mock: bool = False) -> FakeTaskResult:
        run_article_analysis_body(job_id, article_id, use_mock=use_mock)
        return FakeTaskResult()


class FakeArticleOpenAIClient:
    @classmethod
    def from_settings(cls, db):
        return cls()

    def analyze_article(self, *, title: str, content_text: str, watchlist_symbols: list[str]):
        parsed = {
            "summary": "AAPL article summary from a mocked structured response.",
            "links": [
                {
                    "symbol": "AAPL",
                    "relationship_type": "mentioned",
                    "sentiment_score": 80,
                    "impact_score": 70,
                    "confidence_score": 90,
                    "reasoning_summary": "The article describes a positive AAPL catalyst.",
                }
            ],
        }
        return OpenAICompletion(
            model="fake-model",
            parsed_result=parsed,
            prompt_text=f"prompt:{title}:{watchlist_symbols}",
            response_text=json.dumps(parsed),
            input_tokens=100,
            output_tokens=50,
        )


RSS_FIXTURE = """<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Fixture Feed</title>
    <item>
      <title>AAPL launches a useful product update</title>
      <link>https://example.test/aapl-product-update#fragment</link>
      <author>Fixture Author</author>
      <pubDate>Thu, 02 Jul 2026 14:00:00 GMT</pubDate>
      <description>AAPL demand improved after a product update.</description>
    </item>
  </channel>
</rss>
"""


def test_article_ingest_and_openai_analysis_audit(
    client: TestClient,
    csrf_headers: dict[str, str],
    monkeypatch,
) -> None:
    from app.api import articles as articles_api
    from app.services import articles as articles_service

    monkeypatch.setattr(articles_api, "run_article_ingest", InlineArticleIngestTask())
    monkeypatch.setattr(articles_api, "run_article_analysis", InlineArticleAnalysisTask())
    monkeypatch.setattr(articles_service, "OpenAIAnalysisClient", FakeArticleOpenAIClient)

    client.post("/api/watchlist/symbols", headers=csrf_headers, json={"symbol": "AAPL"})

    ingest_response = client.post(
        "/api/articles/ingest",
        headers=csrf_headers,
        json={
            "source_name": "Fixture Feed",
            "source_url": "https://example.test/rss.xml",
            "feed_xml": RSS_FIXTURE,
        },
    )

    assert ingest_response.status_code == 202
    assert ingest_response.json()["status"] == "succeeded"
    assert ingest_response.json()["message"] == "Ingested 1 articles; skipped 0"

    articles = client.get("/api/articles")
    assert articles.status_code == 200
    article_rows = articles.json()["articles"]
    assert len(article_rows) == 1
    assert article_rows[0]["canonical_url"] == "https://example.test/aapl-product-update"
    assert article_rows[0]["analysis_status"] == "pending"

    article_id = article_rows[0]["id"]
    analysis_response = client.post(
        f"/api/articles/{article_id}/analyze",
        headers=csrf_headers,
        json={},
    )

    assert analysis_response.status_code == 202
    assert analysis_response.json()["status"] == "succeeded"

    analyzed = client.get(f"/api/articles/{article_id}")
    assert analyzed.status_code == 200
    analyzed_body = analyzed.json()
    assert analyzed_body["summary"] == "AAPL article summary from a mocked structured response."
    assert analyzed_body["analysis_status"] == "analyzed"
    assert analyzed_body["links"][0]["symbol"] == "AAPL"
    assert analyzed_body["links"][0]["sentiment_score"] == 80
    assert analyzed_body["openai_audit_id"] is not None
    assert "AAPL demand improved" in analyzed_body["content_text"]

    audit = client.get("/api/openai-audit")
    assert audit.status_code == 200
    audit_rows = audit.json()["audit_logs"]
    assert len(audit_rows) == 1
    assert audit_rows[0]["task_type"] == "article_analysis"
    assert audit_rows[0]["input_tokens"] == 100
    assert audit_rows[0]["output_tokens"] == 50
    assert audit_rows[0]["prompt_ref"].startswith("prompt:sha256:")


def test_article_list_excludes_test_data_by_default(
    client: TestClient,
    csrf_headers: dict[str, str],
    monkeypatch,
) -> None:
    from app.api import articles as articles_api

    monkeypatch.setattr(articles_api, "run_article_ingest", InlineArticleIngestTask())

    response = client.post(
        "/api/articles/ingest",
        headers=csrf_headers,
        json={
            "source_name": "Fixture Test Feed",
            "source_url": "https://example.test/test-rss.xml",
            "feed_xml": RSS_FIXTURE,
            "data_classification": "TEST",
        },
    )
    assert response.status_code == 202
    assert response.json()["status"] == "succeeded"

    default_list = client.get("/api/articles")
    assert default_list.status_code == 200
    assert default_list.json()["articles"] == []

    include_test = client.get("/api/articles?include_test=true")
    assert include_test.status_code == 200
    assert len(include_test.json()["articles"]) == 1
