"""Sağlık ucu (/health) testleri."""

import pytest
from sqlalchemy.exc import OperationalError

from app.db import get_db
from app.main import app


class BrokenSession:
    """execute çağrıldığında veritabanı hatası fırlatan sahte oturum."""

    def execute(self, *args, **kwargs):
        raise OperationalError(
            "SELECT 1",
            {},
            Exception('connection to server at "db.example" failed for user "postgres"'),
        )

    def close(self):
        pass


@pytest.fixture
def broken_db():
    def _override():
        yield BrokenSession()

    app.dependency_overrides[get_db] = _override
    try:
        yield
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_health_ok_with_default_version(client, monkeypatch):
    monkeypatch.delenv("APP_VERSION", raising=False)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "dev", "db": "ok"}


def test_health_reports_app_version(client, monkeypatch):
    monkeypatch.setenv("APP_VERSION", "1.2.3")

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "1.2.3", "db": "ok"}


def test_health_returns_503_when_db_fails(client, monkeypatch, broken_db):
    monkeypatch.setenv("APP_VERSION", "1.2.3")

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "version": "1.2.3", "db": "error"}
    assert "postgres" not in response.text.lower()
    assert "db.example" not in response.text


def test_override_is_cleaned_up(client):
    assert get_db not in app.dependency_overrides
    assert client.get("/health").status_code == 200
