from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.models.settings import AuditLog

REDACTED = "[REDACTED]"


def redact_details(details: dict[str, Any]) -> dict[str, Any]:
    redacted: dict[str, Any] = {}
    for key, value in details.items():
        if any(part in key.lower() for part in ("password", "secret", "api_key", "token")):
            redacted[key] = REDACTED
        elif isinstance(value, dict):
            redacted[key] = redact_details(value)
        else:
            redacted[key] = value
    return redacted


def audit(
    db: Session,
    *,
    actor_type: str,
    action: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_type=actor_type,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details_json=json.dumps(redact_details(details or {})),
    )
    db.add(entry)
    return entry

