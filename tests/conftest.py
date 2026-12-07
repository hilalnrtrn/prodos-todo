"""Ortak test ayarları.

- Testler gerçek bir PostgreSQL ister; adresi TEST_DATABASE_URL ortam değişkeninden alır.
  Değişken yoksa test oturumu atlanmaz, açık bir mesajla HATA verir.
- Adresin kendisi hiçbir zaman ekrana yazdırılmaz.
- app.db motoru import anında kurduğu için DATABASE_URL, app'ten bir şey import
  edilmeden ÖNCE ayarlanır.
"""

import logging
import os
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
MISSING_URL_MESSAGE = (
    "TEST_DATABASE_URL tanımlı değil. Testler bir PostgreSQL veritabanı ister; "
    "ortam değişkenini ayarlayıp tekrar çalıştırın."
)

_test_db_url = os.environ.get("TEST_DATABASE_URL", "").strip()
if _test_db_url:
    # Uygulama ve Alembic adresi sadece DATABASE_URL'den okur.
    os.environ["DATABASE_URL"] = _test_db_url


def pytest_configure(config: pytest.Config) -> None:
    if not _test_db_url:
        pytest.exit(MISSING_URL_MESSAGE, returncode=1)


@pytest.fixture(scope="session", autouse=True)
def migrated_db():
    """Oturum başında Alembic ile tabloyu kurar, sonunda geri alır."""
    from alembic import command
    from alembic.config import Config

    alembic_cfg = Config(str(REPO_ROOT / "alembic.ini"))
    command.upgrade(alembic_cfg, "head")
    yield
    from app.db import engine

    engine.dispose()
    command.downgrade(alembic_cfg, "base")


@pytest.fixture(autouse=True)
def clean_tasks(migrated_db):
    """Her testten sonra tasks tablosunu boşaltır; testler birbirini etkilemez."""
    yield
    from sqlalchemy import text

    from app.db import engine

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE tasks RESTART IDENTITY"))


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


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
