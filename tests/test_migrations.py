"""0002 migration'ının (priority sütunu) geriye dönük uyumluluk testleri.

Testler şemayı geçici olarak 0001'e indirir ve sonunda her durumda head'e geri getirir.
"""

from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def alembic_cfg():
    from alembic.config import Config

    return Config(str(REPO_ROOT / "alembic.ini"))


@pytest.fixture
def engine():
    from app.db import engine

    return engine


def test_upgrade_gives_existing_rows_medium(alembic_cfg, engine):
    from alembic import command

    engine.dispose()
    command.downgrade(alembic_cfg, "0001")
    try:
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO tasks (title) VALUES ('eski satır')"))
    finally:
        engine.dispose()
        command.upgrade(alembic_cfg, "head")

    with engine.connect() as conn:
        priority = conn.execute(
            text("SELECT priority FROM tasks WHERE title = 'eski satır'")
        ).scalar_one()
    assert priority == "medium"


def test_insert_without_priority_column_gets_medium(engine):
    """priority'yi bilmeyen eski kod (ör. rollback sonrası) da yazabilir."""
    with engine.begin() as conn:
        priority = conn.execute(
            text("INSERT INTO tasks (title, done) VALUES ('eski kod', false) RETURNING priority")
        ).scalar_one()
    assert priority == "medium"


def test_database_rejects_invalid_priority(engine):
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.execute(text("INSERT INTO tasks (title, priority) VALUES ('kötü', 'urgent')"))


def test_downgrade_removes_priority_column(alembic_cfg, engine):
    from alembic import command

    engine.dispose()
    command.downgrade(alembic_cfg, "0001")
    try:
        with engine.connect() as conn:
            columns = conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns WHERE table_name = 'tasks'"
                )
            ).scalars()
            assert "priority" not in set(columns)
    finally:
        engine.dispose()
        command.upgrade(alembic_cfg, "head")
