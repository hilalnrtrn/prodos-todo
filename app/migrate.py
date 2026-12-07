"""Konteyner açılışında güvenli migration: python -m app.migrate

`alembic upgrade head` ile aynı işi yapar, tek farkla:
veritabanındaki revizyon bu imajın bilmediği (daha yeni) bir revizyonsa migration atlanır,
uyarı loglanır ve çıkış kodu 0 olur; böylece eski bir sürüme rollback yapıldığında
uygulama yine açılır. Migration'lar geriye dönük uyumlu yazıldığı için (önce sütun ekle)
eski kod yeni şemayla çalışabilir.

Diğer her hata (bağlantı, SQL, eksik ayar) çıkış kodu 1 verir ve açılışı durdurur.
Hatada sadece hatanın TÜRÜ loglanır: veritabanı hata mesajı adres veya veri içerebilir.
"""

import logging
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, pool

from app.config import DB_CONNECT_TIMEOUT, get_database_url
from app.logging_mw import log_json, setup_logging

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"

logger = logging.getLogger("app.migrate")


def _db_revisions() -> set[str]:
    """Veritabanındaki alembic_version değerleri (tablo yoksa boş küme)."""
    engine = create_engine(
        get_database_url(),
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": DB_CONNECT_TIMEOUT},
    )
    try:
        with engine.connect() as conn:
            return set(MigrationContext.configure(conn).get_current_heads())
    finally:
        engine.dispose()


def run_migrations(cfg: Config) -> str:
    """Migration'ları uygular. "upgraded" ya da "skipped" döner; diğer hatalar fırlar."""
    script = ScriptDirectory.from_config(cfg)
    known = {rev.revision for rev in script.walk_revisions()}
    unknown = sorted(_db_revisions() - known)

    if unknown:
        # Revizyon kimlikleri (ör. "0003") sır değildir; hangi sürüme dönüldüğünü anlamaya yarar.
        log_json(
            logger,
            logging.WARNING,
            event="migration_skipped",
            reason="db_revision_unknown_to_this_image",
            db_revisions=unknown,
            image_head=script.get_current_head(),
        )
        return "skipped"

    command.upgrade(cfg, "head")
    return "upgraded"


def main() -> int:
    setup_logging()
    try:
        result = run_migrations(Config(str(ALEMBIC_INI)))
    except Exception as exc:  # noqa: BLE001 - her hata açılışı durdurmalı, mesajı loglanmaz
        log_json(logger, logging.ERROR, event="migration_failed", error_type=type(exc).__name__)
        return 1
    log_json(logger, logging.INFO, event="migration_done", result=result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
