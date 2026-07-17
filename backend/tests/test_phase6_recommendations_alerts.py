from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.services.openai_analysis import OpenAICompletion
from app.tasks.research import (
    run_article_analysis_body,
    run_article_ingest_body,
    run_recommendation_generation_body,
)


class FakeTaskResult:
    id = "phase6-task"


class InlineArticleIngestTask:
    def delay(self, job_id: int) -> FakeTaskResult:
        run_article_ingest_body(job_id)
        return FakeTaskResult()


class InlineArticleAnalysisTask:
    def delay(self, job_id: int, article_id: int, use_mock: bool = False) -> FakeTaskResult:
        run_article_analysis_body(job_id, article_id, use_mock=use_mock)
        return FakeTaskResult()


class InlineRecommendationTask:
    def delay(
        self,
        job_id: int,
        symbol: str | None = None,
        use_mock: bool = False,
    ) -> FakeTaskResult:
        run_recommendation_generation_body(job_id, symbol=symbol, use_mock=use_mock)
        return FakeTaskResult()


class FakeArticleOpenAIClient:
    @classmethod
    def from_settings(cls, db):
        return cls()

    def analyze_article(self, *, title: str, content_text: str, watchlist_symbols: list[str]):
        parsed = {
            "summary": "AAPL has a positive demand catalyst.",
            "links": [
                {
                    "symbol": "AAPL",
                    "relationship_type": "mentioned",
                    "sentiment_score": 80,
                    "impact_score": 70,
                    "confidence_score": 90,
                    "reasoning_summary": "Demand and margin language is positive.",
                }
            ],
        }
        return OpenAICompletion(
            model="fake-article-model",
            parsed_result=parsed,
            prompt_text="article-prompt",
            response_text=json.dumps(parsed),
            input_tokens=120,
            output_tokens=55,
        )


class FakeRecommendationOpenAIClient:
    @classmethod
    def from_settings(cls, db):
        return cls()

    def explain_recommendation(
        self,
        *,
        symbol: str,
        category: str,
        score: int,
        confidence: int,
        evidence_summary: str,
    ):
        parsed = {
            "explanation": (
                f"{symbol} is a {category} research signal with score {score}. "
                "Stored article evidence is positive. This is not trading advice."
            )
        }
        return OpenAICompletion(
            model="fake-recommendation-model",
            parsed_result=parsed,
            prompt_text=f"recommendation-prompt:{symbol}:{score}",
            response_text=json.dumps(parsed),
            input_tokens=80,
            output_tokens=40,
        )


RSS_FIXTURE = """<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Fixture Feed</title>
    <item>
      <title>AAPL demand improves</title>
      <link>https://example.test/aapl-demand</link>
      <description>AAPL demand and margins improved.</description>
    </item>
  </channel>
</rss>
"""


def test_balanced_recommendation_alert_and_manual_decisions(
    client: TestClient,
    csrf_headers: dict[str, str],
    monkeypatch,
) -> None:
    from app.api import articles as articles_api
    from app.api import recommendations as recommendations_api
    from app.services import articles as articles_service
    from app.services import recommendations as recommendations_service

    monkeypatch.setattr(articles_api, "run_article_ingest", InlineArticleIngestTask())
    monkeypatch.setattr(articles_api, "run_article_analysis", InlineArticleAnalysisTask())
    monkeypatch.setattr(
        recommendations_api,
        "run_recommendation_generation",
        InlineRecommendationTask(),
    )
    monkeypatch.setattr(articles_service, "OpenAIAnalysisClient", FakeArticleOpenAIClient)
    monkeypatch.setattr(
        recommendations_service,
        "OpenAIAnalysisClient",
        FakeRecommendationOpenAIClient,
    )

    client.post("/api/watchlist/symbols", headers=csrf_headers, json={"symbol": "AAPL"})
    ingest = client.post(
        "/api/articles/ingest",
        headers=csrf_headers,
        json={
            "source_name": "Fixture Feed",
            "source_url": "https://example.test/rss.xml",
            "feed_xml": RSS_FIXTURE,
        },
    )
    assert ingest.status_code == 202
    article_id = client.get("/api/articles").json()["articles"][0]["id"]
    analysis = client.post(f"/api/articles/{article_id}/analyze", headers=csrf_headers, json={})
    assert analysis.status_code == 202
    assert analysis.json()["status"] == "succeeded"

    recommendation_job = client.post(
        "/api/recommendations/generate",
        headers=csrf_headers,
        json={"symbol": "AAPL"},
    )

    assert recommendation_job.status_code == 202
    assert recommendation_job.json()["status"] == "succeeded"
    assert recommendation_job.json()["message"] == "Generated 1 recommendations"

    recommendations = client.get("/api/recommendations")
    assert recommendations.status_code == 200
    recommendation_rows = recommendations.json()["recommendations"]
    assert len(recommendation_rows) == 1
    recommendation = recommendation_rows[0]
    assert recommendation["symbol"] == "AAPL"
    assert recommendation["profile"] == "balanced"
    assert recommendation["category"] == "Strong Buy"
    assert recommendation["score"] == 76
    assert recommendation["openai_audit_id"] is not None
    assert "not trading advice" in recommendation["explanation"]
    assert recommendation["inputs"][0]["entity_type"] == "article_stock_link"

    alerts = client.get("/api/alerts")
    assert alerts.status_code == 200
    alert_rows = alerts.json()["alerts"]
    assert len(alert_rows) == 1
    alert = alert_rows[0]
    assert alert["symbol"] == "AAPL"
    assert alert["status"] == "active"
    assert alert["related_entity_type"] == "recommendation"

    decision = client.post(
        f"/api/recommendations/{recommendation['id']}/decision",
        headers=csrf_headers,
        json={"decision": "accepted", "notes": "Reviewed during MVP qualification."},
    )
    assert decision.status_code == 201
    assert decision.json()["decision"] == "accepted"

    acknowledged = client.post(f"/api/alerts/{alert['id']}/acknowledge", headers=csrf_headers)
    assert acknowledged.status_code == 200
    assert acknowledged.json()["status"] == "acknowledged"
    assert acknowledged.json()["acknowledged_at"] is not None

    audit = client.get("/api/openai-audit")
    assert audit.status_code == 200
    assert [row["task_type"] for row in audit.json()["audit_logs"]] == [
        "recommendation_explanation",
        "article_analysis",
    ]
