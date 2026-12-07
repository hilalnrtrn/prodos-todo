"""İstek loglarının testleri: tek satır JSON, sadece izin verilen alanlar, sır yok."""

import json
import logging

import pytest
from sqlalchemy.exc import OperationalError

from app.db import get_db
from app.main import app

REQUEST_LOG_KEYS = {"time", "method", "path", "status", "duration_ms"}


@pytest.fixture
def captured(caplog):
    """app logger'ı propagate=False olduğu için kök logger'daki caplog onu göremeyebilir.

    caplog'un handler'ı "app" logger'ında yoksa doğrudan oraya bağlanır; varsa (pytest
    bazı sürümlerde kendisi ekliyor) ikinci kez bağlanmaz, yoksa her kayıt iki kez görünür.
    """
    app_logger = logging.getLogger("app")
    attached = caplog.handler not in app_logger.handlers
    if attached:
        app_logger.addHandler(caplog.handler)
    caplog.set_level(logging.INFO, logger="app")
    try:
        yield caplog
    finally:
        if attached:
            app_logger.removeHandler(caplog.handler)


def _request_lines(caplog) -> list[dict]:
    return [json.loads(r.getMessage()) for r in caplog.records if r.name == "app.request"]


def test_each_request_produces_one_json_line(client, captured):
    client.get("/tasks")

    lines = _request_lines(captured)
    assert len(lines) == 1
    line = lines[0]
    assert set(line) == REQUEST_LOG_KEYS
    assert line["method"] == "GET"
    assert line["path"] == "/tasks"
    assert line["status"] == 200
    assert isinstance(line["duration_ms"], int | float)
    assert "\n" not in captured.records[0].getMessage()


def test_two_requests_produce_two_lines(client, captured):
    client.get("/tasks")
    client.post("/tasks", json={"title": "iş"})

    lines = _request_lines(captured)
    assert [(line["method"], line["status"]) for line in lines] == [("GET", 200), ("POST", 201)]


def test_request_body_is_not_logged(client, captured):
    sensitive_title = "gizli-parola-123"
    response = client.post("/tasks", json={"title": sensitive_title})
    assert response.status_code == 201

    assert captured.records, "Hiç log yakalanmadı"
    for record in captured.records:
        assert sensitive_title not in record.getMessage()


def test_query_string_is_not_logged(client, captured):
    client.get("/tasks?token=abc")

    lines = _request_lines(captured)
    assert len(lines) == 1
    assert lines[0]["path"] == "/tasks"
    for record in captured.records:
        message = record.getMessage()
        assert "token" not in message
        assert "abc" not in message


def test_error_status_is_logged(client, captured):
    client.delete("/tasks/999999")

    lines = _request_lines(captured)
    assert len(lines) == 1
    assert lines[0]["status"] == 404
    assert lines[0]["path"] == "/tasks/999999"


class BrokenSession:
    def execute(self, *args, **kwargs):
        raise OperationalError(
            "SELECT 1",
            {},
            Exception('password authentication failed for user "postgres"'),
        )

    def close(self):
        pass


def test_health_db_error_log_has_only_event_and_type(client, captured):
    def _override():
        yield BrokenSession()

    app.dependency_overrides[get_db] = _override
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 503
    health_records = [r for r in captured.records if r.name == "app.health"]
    assert len(health_records) == 1
    assert health_records[0].levelno == logging.WARNING
    payload = json.loads(health_records[0].getMessage())
    assert payload == {"event": "health_db_error", "error_type": "OperationalError"}

    for record in captured.records:
        message = record.getMessage().lower()
        assert "password" not in message
        assert "postgres" not in message

    request_lines = _request_lines(captured)
    assert len(request_lines) == 1
    assert request_lines[0]["status"] == 503
