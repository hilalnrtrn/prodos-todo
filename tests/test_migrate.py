"""Açılıştaki güvenli migration'ın (app.migrate) testleri.

"Eski imaj" taklidi: alembic.ini ve alembic/ klasörü geçici bir klasöre kopyalanır,
oradan migration dosyaları silinir veya bozuk bir migration eklenir. Gerçek veritabanı
kullanılır; sahte (mock) yok.
"""

import json
import shutil
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app import migrate

REPO_ROOT = Path(__file__).resolve().parent.parent

BROKEN_MIGRATION = '''"""bozuk migration (test)"""

from alembic import op

revision = "9001"
down_revision = "{head}"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("SELECT * FROM gizli_tablo_yok")


def downgrade() -> None:
    pass
'''


def _make_image(tmp_path: Path, drop: tuple[str, ...] = (), extra: str | None = None) -> Path:
    """Geçici bir "imaj" kopyası kurar ve alembic.ini yolunu döner."""
    shutil.copy(REPO_ROOT / "alembic.ini", tmp_path / "alembic.ini")
    shutil.copytree(
        REPO_ROOT / "alembic",
        tmp_path / "alembic",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    for name in drop:
        (tmp_path / "alembic" / "versions" / name).unlink()
    if extra is not None:
        (tmp_path / "alembic" / "versions" / "9001_broken.py").write_text(extra, encoding="utf-8")
    return tmp_path / "alembic.ini"


def _db_version() -> str:
    from app.db import engine

    with engine.connect() as conn:
        return conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()


def _events(caplog) -> list[dict]:
    return [json.loads(r.getMessage()) for r in caplog.records if r.name == "app.migrate"]


@pytest.fixture
def head() -> str:
    from alembic.script import ScriptDirectory

    return ScriptDirectory.from_config(Config(str(REPO_ROOT / "alembic.ini"))).get_current_head()


def test_old_image_skips_newer_db_revision_and_starts(tmp_path, monkeypatch, captured, head):
    """Rollback: DB 0002'de, imaj sadece 0001'i biliyor → atla, uyar, 0 ile çık."""
    ini = _make_image(tmp_path, drop=("0002_add_task_priority.py",))
    monkeypatch.setattr(migrate, "ALEMBIC_INI", ini)

    assert migrate.main() == 0

    assert _db_version() == head  # şemaya dokunulmadı
    events = _events(captured)
    skipped = [e for e in events if e["event"] == "migration_skipped"]
    assert len(skipped) == 1
    assert skipped[0]["db_revisions"] == [head]
    assert skipped[0]["image_head"] == "0001"
    assert events[-1] == {"event": "migration_done", "result": "skipped"}


def test_old_image_can_still_write_tasks(tmp_path, monkeypatch, captured):
    """Atlandıktan sonra eski kodun yaptığı gibi priority'siz kayıt yazılabilir."""
    monkeypatch.setattr(
        migrate, "ALEMBIC_INI", _make_image(tmp_path, drop=("0002_add_task_priority.py",))
    )
    assert migrate.main() == 0

    from app.db import engine

    with engine.begin() as conn:
        priority = conn.execute(
            text("INSERT INTO tasks (title, done) VALUES ('rollback', false) RETURNING priority")
        ).scalar_one()
    assert priority == "medium"


def test_other_migration_error_stops_startup(tmp_path, monkeypatch, captured, head):
    """Bilinen revizyondan yükseltirken çıkan hata açılışı durdurur; mesaj loglanmaz."""
    ini = _make_image(tmp_path, extra=BROKEN_MIGRATION.format(head=head))
    monkeypatch.setattr(migrate, "ALEMBIC_INI", ini)

    assert migrate.main() == 1

    assert _db_version() == head  # bozuk migration geri alındı
    events = _events(captured)
    assert events[-1]["event"] == "migration_failed"
    assert events[-1]["error_type"]
    assert "gizli_tablo_yok" not in captured.text


def test_connection_error_stops_startup(monkeypatch, captured):
    """Veritabanına ulaşılamazsa açılış durur; adres loglanmaz."""
    unreachable = "postgresql://kullanici-adi@127.0.0.1:1/gizli_db"
    monkeypatch.setenv("DATABASE_URL", unreachable)

    assert migrate.main() == 1

    assert _events(captured)[-1]["event"] == "migration_failed"
    assert "gizli_db" not in captured.text
    assert "kullanici-adi" not in captured.text


def test_missing_database_url_stops_startup(monkeypatch, captured):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    assert migrate.main() == 1
    assert _events(captured)[-1] == {"event": "migration_failed", "error_type": "ConfigError"}


def test_upgrades_empty_db_to_head(captured, head):
    from app.db import engine

    cfg = Config(str(REPO_ROOT / "alembic.ini"))
    engine.dispose()
    command.downgrade(cfg, "base")
    try:
        assert migrate.main() == 0
    finally:
        command.upgrade(cfg, "head")  # başarısız olsa da sonraki testler için şemayı geri kur

    assert _db_version() == head
    assert _events(captured)[-1] == {"event": "migration_done", "result": "upgraded"}


def test_db_at_head_is_noop_upgrade(captured, head):
    assert migrate.main() == 0
    assert _db_version() == head
    assert _events(captured)[-1] == {"event": "migration_done", "result": "upgraded"}
