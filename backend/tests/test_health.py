from __future__ import annotations

def test_health_endpoint_returns_ok(client) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "LLM Stocker V3 API"


def test_readiness_endpoint_reports_configured_services(client) -> None:
    response = client.get("/api/health/readiness")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"]["app"] == "ok"
    assert body["checks"]["database_configured"] is True
    assert body["checks"]["redis_configured"] is True
