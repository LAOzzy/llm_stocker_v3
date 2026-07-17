from __future__ import annotations

import json
from dataclasses import dataclass
from statistics import mean

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.time import utc_now
from app.models.market_data import DailyPrice, Stock
from app.models.research import (
    Alert,
    Article,
    ArticleStockLink,
    OpenAIAuditLog,
    Recommendation,
    RecommendationDecision,
    RecommendationInput,
)
from app.schemas.research import (
    AlertResponse,
    RecommendationDecisionResponse,
    RecommendationInputResponse,
    RecommendationResponse,
)
from app.services.market_data import get_or_create_stock, normalize_symbol
from app.services.openai_analysis import (
    MockOpenAIAnalysisClient,
    OpenAIAnalysisClient,
    OpenAIAnalysisError,
    create_openai_audit,
    parse_recommendation_explanation,
)
from app.services.settings import get_setting_value

RECOMMENDATION_CATEGORIES = {
    "strong_buy": "Strong Buy",
    "buy": "Buy",
    "watch": "Watch",
    "hold": "Hold",
    "sell_risk": "Sell-Risk",
    "strong_sell": "Strong Sell",
}


@dataclass(frozen=True)
class BalancedScore:
    score: int
    confidence: int
    category: str
    evidence_summary: str
    evidence_inputs: list[tuple[str, str, int]]


def serialize_recommendation(recommendation: Recommendation) -> RecommendationResponse:
    latest_decision = (
        sorted(recommendation.decisions, key=lambda item: item.created_at, reverse=True)[0]
        if recommendation.decisions
        else None
    )
    return RecommendationResponse(
        id=recommendation.id,
        symbol=recommendation.symbol,
        profile=recommendation.profile,
        category=recommendation.category,
        score=recommendation.score,
        confidence=recommendation.confidence,
        explanation=recommendation.explanation,
        generated_at=recommendation.generated_at,
        openai_audit_id=recommendation.openai_audit_id,
        data_classification=recommendation.data_classification,
        inputs=[
            RecommendationInputResponse(
                entity_type=item.entity_type,
                entity_id=item.entity_id,
                weight=item.weight,
            )
            for item in recommendation.inputs
        ],
        latest_decision=serialize_decision(latest_decision) if latest_decision else None,
    )


def serialize_decision(decision: RecommendationDecision) -> RecommendationDecisionResponse:
    return RecommendationDecisionResponse(
        id=decision.id,
        recommendation_id=decision.recommendation_id,
        decision=decision.decision,
        notes=decision.notes,
        created_at=decision.created_at,
    )


def serialize_alert(alert: Alert) -> AlertResponse:
    return AlertResponse(
        id=alert.id,
        severity=alert.severity,
        title=alert.title,
        message=alert.message,
        symbol=alert.symbol,
        related_entity_type=alert.related_entity_type,
        related_entity_id=alert.related_entity_id,
        status=alert.status,
        created_at=alert.created_at,
        acknowledged_at=alert.acknowledged_at,
        data_classification=alert.data_classification,
    )


def list_recommendations(
    db: Session,
    *,
    include_test: bool = False,
    limit: int = 50,
) -> list[Recommendation]:
    statement = (
        select(Recommendation)
        .order_by(Recommendation.generated_at.desc(), Recommendation.id.desc())
        .limit(limit)
    )
    if not include_test:
        statement = statement.where(Recommendation.data_classification == "PRODUCTION")
    return list(db.scalars(statement))


def list_alerts(db: Session, *, include_test: bool = False, limit: int = 100) -> list[Alert]:
    statement = select(Alert).order_by(Alert.created_at.desc(), Alert.id.desc()).limit(limit)
    if not include_test:
        statement = statement.where(Alert.data_classification == "PRODUCTION")
    return list(db.scalars(statement))


def generate_recommendation(
    db: Session,
    *,
    symbol: str,
    use_mock: bool = False,
) -> Recommendation:
    normalized = normalize_symbol(symbol)
    stock = get_or_create_stock(db, normalized)
    score = calculate_balanced_score(db, stock)
    client = MockOpenAIAnalysisClient() if use_mock else OpenAIAnalysisClient.from_settings(db)
    completion = client.explain_recommendation(
        symbol=stock.symbol,
        category=score.category,
        score=score.score,
        confidence=score.confidence,
        evidence_summary=score.evidence_summary,
    )
    audit = create_openai_audit(
        db,
        task_type="recommendation_explanation",
        completion=completion,
        related_entity_type="stock",
        related_entity_id=stock.symbol,
    )
    parsed_explanation = parse_recommendation_explanation(completion.parsed_result)
    explanation = parsed_explanation.explanation or _fallback_explanation(stock.symbol, score)

    recommendation = Recommendation(
        stock_id=stock.id,
        symbol=stock.symbol,
        profile="balanced",
        category=score.category,
        score=score.score,
        confidence=score.confidence,
        explanation=explanation,
        generated_at=utc_now(),
        openai_audit_id=audit.id,
        data_classification="PRODUCTION",
    )
    db.add(recommendation)
    db.flush()

    for entity_type, entity_id, weight in score.evidence_inputs:
        db.add(
            RecommendationInput(
                recommendation_id=recommendation.id,
                entity_type=entity_type,
                entity_id=entity_id,
                weight=weight,
            )
        )

    alert = maybe_create_recommendation_alert(db, recommendation)
    if alert is not None:
        db.add(alert)
    return recommendation


def calculate_balanced_score(db: Session, stock: Stock) -> BalancedScore:
    article_links = list(
        db.scalars(
            select(ArticleStockLink)
            .join(Article)
            .where(
                ArticleStockLink.symbol == stock.symbol,
                ArticleStockLink.data_classification == "PRODUCTION",
                Article.data_classification == "PRODUCTION",
            )
            .order_by(ArticleStockLink.created_at.desc())
            .limit(20)
        )
    )
    prices = list(
        db.scalars(
            select(DailyPrice)
            .where(DailyPrice.stock_id == stock.id)
            .order_by(DailyPrice.trading_date.desc())
            .limit(30)
        )
    )

    article_component = 0
    confidence_values: list[int] = []
    evidence_inputs: list[tuple[str, str, int]] = []
    article_summary_lines: list[str] = []
    if article_links:
        article_component = round(
            mean(
                (link.sentiment_score * 0.65) + (link.impact_score * 0.35)
                for link in article_links
            )
        )
        confidence_values.extend(link.confidence_score for link in article_links)
        for link in article_links[:5]:
            evidence_inputs.append(("article_stock_link", str(link.id), link.confidence_score))
            article_summary_lines.append(
                f"Article link {link.id}: sentiment {link.sentiment_score}, "
                f"impact {link.impact_score}, confidence {link.confidence_score}. "
                f"{link.reasoning_summary}"
            )

    momentum_component = 0
    price_summary = "No price candles are available."
    if len(prices) >= 2:
        latest = prices[0]
        earliest = prices[-1]
        if earliest.close:
            change_percent = ((latest.close - earliest.close) / earliest.close) * 100
            momentum_component = max(-25, min(25, round(float(change_percent))))
            price_summary = (
                f"Latest close {float(latest.close):.2f}; "
                f"{len(prices)}-candle change {float(change_percent):.2f}%."
            )
            evidence_inputs.append(("daily_price", str(latest.id), abs(momentum_component)))
    elif len(prices) == 1:
        latest = prices[0]
        price_summary = f"Only one price candle is available: close {float(latest.close):.2f}."
        evidence_inputs.append(("daily_price", str(latest.id), 5))

    score = max(-100, min(100, article_component + momentum_component))
    confidence = min(
        100,
        round((mean(confidence_values) if confidence_values else 25) * 0.75)
        + min(25, len(prices)),
    )
    category = category_for_score(score)
    evidence_summary = "\n".join(
        [
            f"Symbol: {stock.symbol}",
            price_summary,
            "Article evidence:",
            *(article_summary_lines or ["No analyzed article evidence is available."]),
        ]
    )
    return BalancedScore(
        score=score,
        confidence=confidence,
        category=category,
        evidence_summary=evidence_summary,
        evidence_inputs=evidence_inputs,
    )


def category_for_score(score: int) -> str:
    if score >= 70:
        return RECOMMENDATION_CATEGORIES["strong_buy"]
    if score >= 35:
        return RECOMMENDATION_CATEGORIES["buy"]
    if score >= 10:
        return RECOMMENDATION_CATEGORIES["watch"]
    if score >= -10:
        return RECOMMENDATION_CATEGORIES["hold"]
    if score >= -35:
        return RECOMMENDATION_CATEGORIES["sell_risk"]
    return RECOMMENDATION_CATEGORIES["strong_sell"]


def _fallback_explanation(symbol: str, score: BalancedScore) -> str:
    return (
        f"{symbol} is categorized as {score.category} with a score of {score.score}. "
        "This is a decision-support research signal only and cannot place trades."
    )


def maybe_create_recommendation_alert(db: Session, recommendation: Recommendation) -> Alert | None:
    threshold = int(get_setting_value(db, "alerts.basic_threshold") or 50)
    if abs(recommendation.score) < threshold:
        return None
    severity = "high" if abs(recommendation.score) >= 70 else "medium"
    direction = "positive" if recommendation.score >= 0 else "negative"
    return Alert(
        severity=severity,
        title=f"{recommendation.symbol} {recommendation.category} signal",
        message=(
            f"{direction.capitalize()} research signal generated with score "
            f"{recommendation.score} and {recommendation.confidence}% confidence."
        ),
        symbol=recommendation.symbol,
        related_entity_type="recommendation",
        related_entity_id=str(recommendation.id),
        status="active",
        data_classification=recommendation.data_classification,
    )


def record_recommendation_decision(
    db: Session,
    *,
    recommendation: Recommendation,
    decision: str,
    notes: str | None = None,
) -> RecommendationDecision:
    if decision not in {"accepted", "rejected", "ignored"}:
        raise ValueError("Unsupported recommendation decision")
    record = RecommendationDecision(
        recommendation_id=recommendation.id,
        decision=decision,
        notes=notes,
    )
    db.add(record)
    db.flush()
    return record


def acknowledge_alert(db: Session, *, alert: Alert) -> Alert:
    alert.status = "acknowledged"
    alert.acknowledged_at = utc_now()
    return alert


def openai_audit_rows(db: Session, *, limit: int = 50) -> list[OpenAIAuditLog]:
    return list(
        db.scalars(
            select(OpenAIAuditLog)
            .order_by(OpenAIAuditLog.created_at.desc(), OpenAIAuditLog.id.desc())
            .limit(limit)
        )
    )


def production_test_counts(db: Session) -> dict[str, int]:
    return {
        "test_articles": int(
            db.scalar(select(func.count(Article.id)).where(Article.data_classification == "TEST"))
            or 0
        ),
        "production_articles": int(
            db.scalar(
                select(func.count(Article.id)).where(Article.data_classification == "PRODUCTION")
            )
            or 0
        ),
        "test_recommendations": int(
            db.scalar(
                select(func.count(Recommendation.id)).where(
                    Recommendation.data_classification == "TEST"
                )
            )
            or 0
        ),
        "production_recommendations": int(
            db.scalar(
                select(func.count(Recommendation.id)).where(
                    Recommendation.data_classification == "PRODUCTION"
                )
            )
            or 0
        ),
    }


def parsed_audit_result(audit_log: OpenAIAuditLog) -> dict:
    try:
        loaded = json.loads(audit_log.parsed_result_json or "{}")
    except json.JSONDecodeError:
        return {}
    return loaded if isinstance(loaded, dict) else {"value": loaded}
