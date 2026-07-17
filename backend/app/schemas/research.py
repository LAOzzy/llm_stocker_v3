from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

DataClassification = Literal["PRODUCTION", "TEST"]
RecommendationDecisionValue = Literal["accepted", "rejected", "ignored"]


class SourceResponse(BaseModel):
    id: int
    name: str
    source_type: str
    url: str
    is_enabled: bool
    data_classification: str
    created_at: datetime
    updated_at: datetime


class ArticleStockLinkResponse(BaseModel):
    id: int
    symbol: str
    relationship_type: str
    sentiment_score: int
    impact_score: int
    confidence_score: int
    reasoning_summary: str
    openai_audit_id: int | None = None


class ArticleSummaryResponse(BaseModel):
    id: int
    source: SourceResponse
    url: str
    canonical_url: str
    title: str
    author: str | None = None
    published_at: datetime | None = None
    retrieved_at: datetime
    summary: str | None = None
    analysis_status: str
    openai_audit_id: int | None = None
    data_classification: str
    links: list[ArticleStockLinkResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ArticleDetailResponse(ArticleSummaryResponse):
    content_text: str | None = None


class ArticleListResponse(BaseModel):
    articles: list[ArticleSummaryResponse]


class ArticleIngestRequest(BaseModel):
    source_name: str = Field(default="Configured RSS Source", min_length=1, max_length=255)
    source_url: str = Field(default="", max_length=1024)
    feed_xml: str | None = Field(default=None, max_length=2_000_000)
    data_classification: DataClassification = "PRODUCTION"


class ArticleAnalyzeRequest(BaseModel):
    use_mock: bool = False


class OpenAIAuditResponse(BaseModel):
    id: int
    task_type: str
    model: str
    prompt_ref: str
    response_ref: str
    parsed_result: dict
    input_tokens: int
    output_tokens: int
    estimated_cost: float | None = None
    related_entity_type: str | None = None
    related_entity_id: str | None = None
    data_classification: str
    created_at: datetime


class OpenAIAuditListResponse(BaseModel):
    audit_logs: list[OpenAIAuditResponse]


class AuditEventResponse(BaseModel):
    id: int
    actor_type: str
    action: str
    entity_type: str | None = None
    entity_id: str | None = None
    details: dict
    created_at: datetime


class AuditEventListResponse(BaseModel):
    audit_logs: list[AuditEventResponse]


class RecommendationInputResponse(BaseModel):
    entity_type: str
    entity_id: str
    weight: int


class RecommendationDecisionRequest(BaseModel):
    decision: RecommendationDecisionValue
    notes: str | None = Field(default=None, max_length=1000)


class RecommendationDecisionResponse(BaseModel):
    id: int
    recommendation_id: int
    decision: str
    notes: str | None = None
    created_at: datetime


class RecommendationResponse(BaseModel):
    id: int
    symbol: str
    profile: str
    category: str
    score: int
    confidence: int
    explanation: str
    generated_at: datetime
    openai_audit_id: int | None = None
    data_classification: str
    inputs: list[RecommendationInputResponse] = Field(default_factory=list)
    latest_decision: RecommendationDecisionResponse | None = None


class RecommendationListResponse(BaseModel):
    recommendations: list[RecommendationResponse]


class RecommendationGenerateRequest(BaseModel):
    symbol: str | None = Field(default=None, min_length=1, max_length=20)
    profile: Literal["balanced"] = "balanced"
    use_mock: bool = False


class AlertResponse(BaseModel):
    id: int
    severity: str
    title: str
    message: str
    symbol: str | None = None
    related_entity_type: str | None = None
    related_entity_id: str | None = None
    status: str
    created_at: datetime
    acknowledged_at: datetime | None = None
    data_classification: str


class AlertListResponse(BaseModel):
    alerts: list[AlertResponse]


class HealthCheckItem(BaseModel):
    status: str
    message: str


class HealthDashboardResponse(BaseModel):
    status: str
    checks: dict[str, HealthCheckItem]
    counts: dict[str, int]
