from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.models.research import OpenAIAuditLog
from app.services.settings import get_setting_value

OPENAI_API_BASE_URL = "https://api.openai.com"


@dataclass(frozen=True)
class ArticleLinkResult:
    symbol: str
    relationship_type: str = "mentioned"
    sentiment_score: int = 0
    impact_score: int = 0
    confidence_score: int = 0
    reasoning_summary: str = ""


@dataclass(frozen=True)
class ArticleAnalysisResult:
    summary: str
    links: list[ArticleLinkResult] = field(default_factory=list)


@dataclass(frozen=True)
class RecommendationExplanationResult:
    explanation: str


@dataclass(frozen=True)
class OpenAICompletion:
    model: str
    parsed_result: dict[str, Any]
    prompt_text: str
    response_text: str
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost: Decimal | None = None


class OpenAIAnalysisError(RuntimeError):
    pass


def _hash_ref(prefix: str, text: str) -> str:
    return f"{prefix}:sha256:{hashlib.sha256(text.encode('utf-8')).hexdigest()}"


def _clamp_score(value: Any, *, low: int, high: int) -> int:
    try:
        score = int(value)
    except (TypeError, ValueError):
        score = 0
    return max(low, min(high, score))


def article_analysis_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "summary": {"type": "string"},
            "links": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "symbol": {"type": "string"},
                        "relationship_type": {"type": "string"},
                        "sentiment_score": {"type": "integer"},
                        "impact_score": {"type": "integer"},
                        "confidence_score": {"type": "integer"},
                        "reasoning_summary": {"type": "string"},
                    },
                    "required": [
                        "symbol",
                        "relationship_type",
                        "sentiment_score",
                        "impact_score",
                        "confidence_score",
                        "reasoning_summary",
                    ],
                },
            },
        },
        "required": ["summary", "links"],
    }


def recommendation_explanation_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "explanation": {"type": "string"},
        },
        "required": ["explanation"],
    }


def parse_article_analysis(payload: dict[str, Any]) -> ArticleAnalysisResult:
    raw_links = payload.get("links")
    if not isinstance(raw_links, list):
        raw_links = []

    links: list[ArticleLinkResult] = []
    for raw_link in raw_links:
        if not isinstance(raw_link, dict):
            continue
        symbol = str(raw_link.get("symbol") or "").strip().upper()
        if not symbol:
            continue
        links.append(
            ArticleLinkResult(
                symbol=symbol,
                relationship_type=str(raw_link.get("relationship_type") or "mentioned"),
                sentiment_score=_clamp_score(raw_link.get("sentiment_score"), low=-100, high=100),
                impact_score=_clamp_score(raw_link.get("impact_score"), low=-100, high=100),
                confidence_score=_clamp_score(raw_link.get("confidence_score"), low=0, high=100),
                reasoning_summary=str(raw_link.get("reasoning_summary") or ""),
            )
        )

    return ArticleAnalysisResult(summary=str(payload.get("summary") or ""), links=links)


def parse_recommendation_explanation(payload: dict[str, Any]) -> RecommendationExplanationResult:
    return RecommendationExplanationResult(explanation=str(payload.get("explanation") or ""))


def create_openai_audit(
    db: Session,
    *,
    task_type: str,
    completion: OpenAICompletion,
    related_entity_type: str | None = None,
    related_entity_id: str | None = None,
    data_classification: str = "PRODUCTION",
) -> OpenAIAuditLog:
    audit = OpenAIAuditLog(
        task_type=task_type,
        model=completion.model,
        prompt_ref=_hash_ref("prompt", completion.prompt_text),
        response_ref=_hash_ref("response", completion.response_text),
        parsed_result_json=json.dumps(completion.parsed_result),
        input_tokens=completion.input_tokens,
        output_tokens=completion.output_tokens,
        estimated_cost=completion.estimated_cost,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        data_classification=data_classification,
    )
    db.add(audit)
    db.flush()
    return audit


class OpenAIAnalysisClient:
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str = OPENAI_API_BASE_URL,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    @classmethod
    def from_settings(cls, db: Session) -> OpenAIAnalysisClient:
        api_key = get_setting_value(db, "openai.api_key")
        model = get_setting_value(db, "openai.default_model")
        base_url = get_setting_value(db, "openai.base_url") or OPENAI_API_BASE_URL
        if not api_key or not model:
            raise OpenAIAnalysisError("OpenAI API key and default model are required")
        return cls(api_key=str(api_key), model=str(model), base_url=str(base_url))

    def analyze_article(
        self,
        *,
        title: str,
        content_text: str,
        watchlist_symbols: list[str],
    ) -> OpenAICompletion:
        prompt = (
            "Analyze this stock-market article as JSON. Link only symbols from the supplied "
            "watchlist. Scores are integers: sentiment -100..100, impact -100..100, "
            "confidence 0..100.\n\n"
            f"Watchlist: {', '.join(watchlist_symbols)}\n\n"
            f"Title: {title}\n\nContent:\n{content_text[:12000]}"
        )
        return self._structured_response(
            task_name="article_analysis",
            prompt=prompt,
            schema=article_analysis_schema(),
        )

    def explain_recommendation(
        self,
        *,
        symbol: str,
        category: str,
        score: int,
        confidence: int,
        evidence_summary: str,
    ) -> OpenAICompletion:
        prompt = (
            "Write a concise decision-support explanation for a stock research signal. "
            "Do not give financial advice and do not suggest placing an order.\n\n"
            f"Symbol: {symbol}\nCategory: {category}\nScore: {score}\n"
            f"Confidence: {confidence}\nEvidence:\n{evidence_summary[:12000]}"
        )
        return self._structured_response(
            task_name="recommendation_explanation",
            prompt=prompt,
            schema=recommendation_explanation_schema(),
        )

    def _structured_response(
        self,
        *,
        task_name: str,
        prompt: str,
        schema: dict[str, Any],
    ) -> OpenAICompletion:
        payload = {
            "model": self.model,
            "store": False,
            "input": [
                {
                    "role": "system",
                    "content": (
                        "You return only structured JSON that matches the supplied schema. "
                        "This application is decision-support only and cannot place trades."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": task_name,
                    "strict": True,
                    "schema": schema,
                }
            },
        }
        try:
            response = httpx.post(
                f"{self.base_url}/v1/responses",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise OpenAIAnalysisError("OpenAI request failed") from exc

        body = response.json()
        response_text = _extract_response_text(body)
        if not response_text:
            raise OpenAIAnalysisError("OpenAI response did not contain text output")
        try:
            parsed = json.loads(response_text)
        except json.JSONDecodeError as exc:
            raise OpenAIAnalysisError("OpenAI response was not valid JSON") from exc

        usage = body.get("usage") if isinstance(body, dict) else {}
        if not isinstance(usage, dict):
            usage = {}
        return OpenAICompletion(
            model=str(body.get("model") or self.model),
            parsed_result=parsed,
            prompt_text=prompt,
            response_text=response_text,
            input_tokens=int(usage.get("input_tokens") or 0),
            output_tokens=int(usage.get("output_tokens") or 0),
        )


def _extract_response_text(body: dict[str, Any]) -> str:
    output_text = body.get("output_text")
    if isinstance(output_text, str):
        return output_text

    chunks: list[str] = []
    output = body.get("output")
    if isinstance(output, list):
        for item in output:
            if not isinstance(item, dict):
                continue
            content = item.get("content")
            if not isinstance(content, list):
                continue
            for part in content:
                if not isinstance(part, dict):
                    continue
                text = part.get("text")
                if isinstance(text, str):
                    chunks.append(text)
    return "".join(chunks)


class MockOpenAIAnalysisClient:
    model = "mock-openai"

    def analyze_article(
        self,
        *,
        title: str,
        content_text: str,
        watchlist_symbols: list[str],
    ) -> OpenAICompletion:
        detected: list[str] = []
        searchable = f"{title}\n{content_text}".upper()
        for symbol in watchlist_symbols:
            if symbol.upper() in searchable:
                detected.append(symbol.upper())
        if not detected and watchlist_symbols:
            detected.append(watchlist_symbols[0].upper())

        parsed = {
            "summary": f"Mock analysis summary for {title[:120]}",
            "links": [
                {
                    "symbol": symbol,
                    "relationship_type": "mentioned",
                    "sentiment_score": 35,
                    "impact_score": 25,
                    "confidence_score": 80,
                    "reasoning_summary": "Mock analysis linked the article to the watchlist symbol.",
                }
                for symbol in detected
            ],
        }
        response_text = json.dumps(parsed)
        return OpenAICompletion(
            model=self.model,
            parsed_result=parsed,
            prompt_text=f"mock article prompt:{title}:{watchlist_symbols}",
            response_text=response_text,
            input_tokens=0,
            output_tokens=0,
            estimated_cost=Decimal("0"),
        )

    def explain_recommendation(
        self,
        *,
        symbol: str,
        category: str,
        score: int,
        confidence: int,
        evidence_summary: str,
    ) -> OpenAICompletion:
        parsed = {
            "explanation": (
                f"{symbol} is categorized as {category} with a score of {score} and "
                f"{confidence}% confidence based on stored price and article evidence. "
                "This is a research signal only, not trading advice."
            )
        }
        response_text = json.dumps(parsed)
        return OpenAICompletion(
            model=self.model,
            parsed_result=parsed,
            prompt_text=f"mock recommendation prompt:{symbol}:{score}:{confidence}",
            response_text=response_text,
            input_tokens=0,
            output_tokens=0,
            estimated_cost=Decimal("0"),
        )
