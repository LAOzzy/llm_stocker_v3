from __future__ import annotations

import hashlib
import html
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.time import utc_now
from app.models.market_data import Stock
from app.models.research import Article, ArticleContent, ArticleStockLink, Source
from app.schemas.research import (
    ArticleDetailResponse,
    ArticleListResponse,
    ArticleStockLinkResponse,
    ArticleSummaryResponse,
    SourceResponse,
)
from app.services.market_data import get_or_create_stock, list_watchlist_entries, normalize_symbol
from app.services.openai_analysis import (
    MockOpenAIAnalysisClient,
    OpenAIAnalysisClient,
    OpenAIAnalysisError,
    create_openai_audit,
    parse_article_analysis,
)

DEFAULT_RSS_URL = "https://feeds.finance.yahoo.com/rss/2.0/headline?s=AAPL&region=US&lang=en-US"
TAG_RE = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class ParsedFeedItem:
    title: str
    url: str
    author: str | None
    published_at: datetime | None
    content_text: str


def canonicalize_url(url: str) -> str:
    split = urlsplit(url.strip())
    return urlunsplit((split.scheme.lower(), split.netloc.lower(), split.path, split.query, ""))


def serialize_source(source: Source) -> SourceResponse:
    return SourceResponse(
        id=source.id,
        name=source.name,
        source_type=source.source_type,
        url=source.url,
        is_enabled=source.is_enabled,
        data_classification=source.data_classification,
        created_at=source.created_at,
        updated_at=source.updated_at,
    )


def serialize_article_link(link: ArticleStockLink) -> ArticleStockLinkResponse:
    return ArticleStockLinkResponse(
        id=link.id,
        symbol=link.symbol,
        relationship_type=link.relationship_type,
        sentiment_score=link.sentiment_score,
        impact_score=link.impact_score,
        confidence_score=link.confidence_score,
        reasoning_summary=link.reasoning_summary,
        openai_audit_id=link.openai_audit_id,
    )


def serialize_article(article: Article) -> ArticleSummaryResponse:
    return ArticleSummaryResponse(
        id=article.id,
        source=serialize_source(article.source),
        url=article.url,
        canonical_url=article.canonical_url,
        title=article.title,
        author=article.author,
        published_at=article.published_at,
        retrieved_at=article.retrieved_at,
        summary=article.summary,
        analysis_status=article.analysis_status,
        openai_audit_id=article.openai_audit_id,
        data_classification=article.data_classification,
        links=[serialize_article_link(link) for link in article.links],
        created_at=article.created_at,
        updated_at=article.updated_at,
    )


def serialize_article_detail(article: Article) -> ArticleDetailResponse:
    summary = serialize_article(article)
    return ArticleDetailResponse(
        **summary.model_dump(),
        content_text=article.content.content_text if article.content else None,
    )


def list_articles(
    db: Session,
    *,
    include_test: bool = False,
    limit: int = 50,
) -> ArticleListResponse:
    statement = select(Article).order_by(Article.retrieved_at.desc(), Article.id.desc()).limit(limit)
    if not include_test:
        statement = statement.where(Article.data_classification == "PRODUCTION")
    return ArticleListResponse(articles=[serialize_article(article) for article in db.scalars(statement)])


def get_or_create_source(
    db: Session,
    *,
    name: str,
    url: str,
    data_classification: str = "PRODUCTION",
) -> Source:
    source_url = url.strip() or DEFAULT_RSS_URL
    source = db.scalar(select(Source).where(Source.url == source_url))
    if source is None:
        source = Source(name=name.strip() or "Configured RSS Source", url=source_url)
        source.data_classification = data_classification
        db.add(source)
        db.flush()
    else:
        source.name = name.strip() or source.name
        source.data_classification = data_classification
    return source


def ingest_feed(
    db: Session,
    *,
    source_name: str,
    source_url: str,
    feed_xml: str | None = None,
    data_classification: str = "PRODUCTION",
) -> tuple[list[Article], list[str]]:
    source = get_or_create_source(
        db,
        name=source_name,
        url=source_url,
        data_classification=data_classification,
    )
    xml_text = feed_xml if feed_xml is not None else fetch_feed(source.url)
    parsed_items = parse_feed(xml_text)

    stored: list[Article] = []
    skipped: list[str] = []
    for item in parsed_items:
        try:
            article = upsert_article(
                db,
                source=source,
                item=item,
                data_classification=data_classification,
            )
        except ValueError:
            skipped.append(item.url)
            continue
        stored.append(article)
    return stored, skipped


def fetch_feed(url: str) -> str:
    response = httpx.get(url, timeout=20.0, follow_redirects=True)
    response.raise_for_status()
    return response.text


def parse_feed(xml_text: str) -> list[ParsedFeedItem]:
    root = ET.fromstring(xml_text)
    channel_items = root.findall("./channel/item")
    atom_items = root.findall("{http://www.w3.org/2005/Atom}entry")
    if channel_items:
        return [_parse_rss_item(item) for item in channel_items]
    return [_parse_atom_entry(item) for item in atom_items]


def _parse_rss_item(item: ET.Element) -> ParsedFeedItem:
    title = _clean_text(_child_text(item, "title")) or "Untitled article"
    url = _clean_text(_child_text(item, "link"))
    if not url:
        raise ValueError("RSS item missing link")
    author = _clean_text(_child_text(item, "author") or _child_text(item, "creator"))
    published_at = _parse_datetime(_child_text(item, "pubDate"))
    content = (
        _child_text(item, "{http://purl.org/rss/1.0/modules/content/}encoded")
        or _child_text(item, "description")
        or title
    )
    return ParsedFeedItem(
        title=title,
        url=url,
        author=author or None,
        published_at=published_at,
        content_text=_clean_content(content),
    )


def _parse_atom_entry(entry: ET.Element) -> ParsedFeedItem:
    title = _clean_text(_child_text(entry, "{http://www.w3.org/2005/Atom}title")) or "Untitled article"
    url = ""
    for link in entry.findall("{http://www.w3.org/2005/Atom}link"):
        href = link.attrib.get("href")
        if href:
            url = href
            break
    if not url:
        raise ValueError("Atom entry missing link")
    author = _clean_text(_child_text(entry, "{http://www.w3.org/2005/Atom}author"))
    published_at = _parse_datetime(
        _child_text(entry, "{http://www.w3.org/2005/Atom}published")
        or _child_text(entry, "{http://www.w3.org/2005/Atom}updated")
    )
    content = (
        _child_text(entry, "{http://www.w3.org/2005/Atom}content")
        or _child_text(entry, "{http://www.w3.org/2005/Atom}summary")
        or title
    )
    return ParsedFeedItem(
        title=title,
        url=url,
        author=author or None,
        published_at=published_at,
        content_text=_clean_content(content),
    )


def _child_text(parent: ET.Element, tag_name: str) -> str:
    child = parent.find(tag_name)
    return child.text if child is not None and child.text is not None else ""


def _clean_text(value: str) -> str:
    return html.unescape(value or "").strip()


def _clean_content(value: str) -> str:
    return _clean_text(TAG_RE.sub(" ", value)).strip()


def _parse_datetime(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def upsert_article(
    db: Session,
    *,
    source: Source,
    item: ParsedFeedItem,
    data_classification: str,
) -> Article:
    canonical_url = canonicalize_url(item.url)
    if not canonical_url:
        raise ValueError("Article URL is required")
    article = db.scalar(
        select(Article).where(
            Article.canonical_url == canonical_url,
            Article.data_classification == data_classification,
        )
    )
    now = utc_now()
    if article is None:
        article = Article(
            source_id=source.id,
            url=item.url,
            canonical_url=canonical_url,
            title=item.title,
            author=item.author,
            published_at=item.published_at,
            retrieved_at=now,
            data_classification=data_classification,
        )
        db.add(article)
        db.flush()
    else:
        article.source_id = source.id
        article.url = item.url
        article.title = item.title
        article.author = item.author
        article.published_at = item.published_at
        article.retrieved_at = now

    content_hash = hashlib.sha256(item.content_text.encode("utf-8")).hexdigest()
    if article.content is None:
        article.content = ArticleContent(
            article_id=article.id,
            content_text=item.content_text,
            content_hash=content_hash,
        )
    else:
        article.content.content_text = item.content_text
        article.content.content_hash = content_hash
    return article


def analyze_article(
    db: Session,
    *,
    article: Article,
    use_mock: bool = False,
) -> Article:
    if use_mock and article.data_classification != "TEST":
        raise OpenAIAnalysisError("Mock analysis is allowed only for TEST articles")

    watchlist_symbols = [entry.stock.symbol for entry in list_watchlist_entries(db)]
    client = MockOpenAIAnalysisClient() if use_mock else OpenAIAnalysisClient.from_settings(db)
    completion = client.analyze_article(
        title=article.title,
        content_text=article.content.content_text if article.content else article.title,
        watchlist_symbols=watchlist_symbols,
    )
    audit = create_openai_audit(
        db,
        task_type="article_analysis",
        completion=completion,
        related_entity_type="article",
        related_entity_id=str(article.id),
        data_classification=article.data_classification,
    )

    parsed = parse_article_analysis(completion.parsed_result)
    article.summary = parsed.summary
    article.analysis_status = "analyzed"
    article.openai_audit_id = audit.id

    for existing in list(article.links):
        db.delete(existing)
    db.flush()

    for result in parsed.links:
        try:
            symbol = normalize_symbol(result.symbol)
        except ValueError:
            continue
        stock = get_or_create_stock(db, symbol)
        link = ArticleStockLink(
            article_id=article.id,
            stock_id=stock.id,
            symbol=stock.symbol,
            relationship_type=result.relationship_type,
            sentiment_score=result.sentiment_score,
            impact_score=result.impact_score,
            confidence_score=result.confidence_score,
            reasoning_summary=result.reasoning_summary,
            openai_audit_id=audit.id,
            data_classification=article.data_classification,
        )
        db.add(link)
    return article


def openai_audit_to_dict(audit_log: Any) -> dict[str, Any]:
    try:
        parsed_result = json.loads(audit_log.parsed_result_json or "{}")
    except json.JSONDecodeError:
        parsed_result = {}
    return {
        "id": audit_log.id,
        "task_type": audit_log.task_type,
        "model": audit_log.model,
        "prompt_ref": audit_log.prompt_ref,
        "response_ref": audit_log.response_ref,
        "parsed_result": parsed_result,
        "input_tokens": audit_log.input_tokens,
        "output_tokens": audit_log.output_tokens,
        "estimated_cost": float(audit_log.estimated_cost)
        if audit_log.estimated_cost is not None
        else None,
        "related_entity_type": audit_log.related_entity_type,
        "related_entity_id": audit_log.related_entity_id,
        "data_classification": audit_log.data_classification,
        "created_at": audit_log.created_at,
    }
