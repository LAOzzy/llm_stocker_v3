from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_dashboard_reports_mvp_checks(
    client: TestClient,
    csrf_headers: dict[str, str],
) -> None:
    response = client.get("/api/health/dashboard")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "warning"
    assert body["checks"]["database"]["status"] == "ok"
    assert body["checks"]["settings"]["status"] == "ok"
    assert body["checks"]["test_data_isolation"]["status"] == "ok"
    assert body["checks"]["trading_boundary"]["status"] == "ok"
    assert body["counts"]["watchlist_symbols"] == 0
    assert body["counts"]["test_articles"] == 0
