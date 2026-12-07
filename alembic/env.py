"""Alembic çalışma ortamı. Bağlantı adresi yalnızca DATABASE_URL ortam değişkeninden gelir."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.config import DB_CONNECT_TIMEOUT, get_database_url
from app.db import Base
from app.models import Task  # noqa: F401  (modelin metadata'ya kaydolması için)

config = context.config

if config.config_file_name is not None:
    # disable_existing_loggers=False: uygulamanın app.* loggerlarını kapatmasın.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """SQL'i veritabanına bağlanmadan ekrana üretir (alembic upgrade head --sql)."""
    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Veritabanına bağlanıp migration'ları uygular."""
    connectable = create_engine(
        get_database_url(),
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": DB_CONNECT_TIMEOUT},
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
