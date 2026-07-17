from __future__ import annotations

from sqlalchemy import select

from app.core.database import get_sessionmaker
from app.models.auth import AdminAccount
from app.models.settings import AppSetting
from app.services.settings import get_setting_value


def test_setup_status_requires_setup_on_fresh_database(client) -> None:
    response = client.get("/api/setup/status")

    assert response.status_code == 200
    assert response.json() == {
        "setup_required": True,
        "admin_configured": False,
        "required_settings_configured": False,
    }


def test_setup_creates_admin_and_masks_secret_settings(client, setup_payload) -> None:
    response = client.post("/api/setup/complete", json=setup_payload)

    assert response.status_code == 201
    assert response.json()["setup_required"] is False

    db = get_sessionmaker()()
    try:
        admin = db.scalar(select(AdminAccount).where(AdminAccount.username == "admin"))
        assert admin is not None
        assert admin.password_hash != "admin-password"

        stored_secret = db.scalar(select(AppSetting).where(AppSetting.key == "openai.api_key"))
        assert stored_secret is not None
        assert stored_secret.is_secret is True
        assert "openai-secret" not in stored_secret.value_json
    finally:
        db.close()


def test_setup_cannot_run_twice(client, setup_payload) -> None:
    assert client.post("/api/setup/complete", json=setup_payload).status_code == 201

    response = client.post("/api/setup/complete", json=setup_payload)

    assert response.status_code == 409


def test_login_me_and_logout_flow(client, setup_payload) -> None:
    client.post("/api/setup/complete", json=setup_payload)

    failed = client.post("/api/auth/login", json={"username": "admin", "password": "bad"})
    assert failed.status_code == 401

    login = client.post("/api/auth/login", json={"username": "admin", "password": "admin-password"})
    assert login.status_code == 200
    csrf_token = login.json()["csrf_token"]
    assert login.json()["authenticated"] is True

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["username"] == "admin"

    missing_csrf = client.post("/api/auth/logout")
    assert missing_csrf.status_code == 403

    logout = client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert logout.status_code == 200

    after_logout = client.get("/api/auth/me")
    assert after_logout.status_code == 200
    assert after_logout.json()["authenticated"] is False


def test_settings_require_auth_and_never_return_secret_values(
    client, setup_payload, csrf_headers
) -> None:
    unauthenticated_client = client.__class__(client.app)
    assert unauthenticated_client.get("/api/settings").status_code == 401

    response = client.get("/api/settings")

    assert response.status_code == 200
    settings = {item["key"]: item for item in response.json()["settings"]}
    assert settings["openai.api_key"]["value"] is None
    assert settings["openai.api_key"]["display_value"] == "********"
    assert settings["openai.api_key"]["is_configured"] is True
    assert "openai-secret" not in response.text

    patch = client.patch(
        "/api/settings",
        json={"settings": {"openai.api_key": "new-secret", "openai.default_model": "gpt-4.1"}},
        headers=csrf_headers,
    )
    assert patch.status_code == 200
    assert "new-secret" not in patch.text
    assert "gpt-4.1" in patch.text

    blank_secret_patch = client.patch(
        "/api/settings",
        json={
            "settings": {
                "openai.api_key": "",
                "alpaca.data_base_url": "https://data.alpaca.markets",
            }
        },
        headers=csrf_headers,
    )
    assert blank_secret_patch.status_code == 200
    assert "new-secret" not in blank_secret_patch.text

    db = get_sessionmaker()()
    try:
        assert get_setting_value(db, "openai.api_key") == "new-secret"
        assert get_setting_value(db, "alpaca.data_base_url") == "https://data.alpaca.markets"
    finally:
        db.close()


def test_settings_validation_endpoints(client, setup_payload, csrf_headers) -> None:
    for path in (
        "/api/settings/test-mariadb",
        "/api/settings/test-alpaca",
        "/api/settings/test-openai",
    ):
        response = client.post(path, json={}, headers=csrf_headers)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    models = client.get("/api/settings/openai/models")
    assert models.status_code == 200
    assert "gpt-4.1-mini" in models.json()["models"]
