"""Veritabanı bağlantısı. Adres yalnızca config.get_database_url() üzerinden gelir."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DB_CONNECT_TIMEOUT, get_database_url


class Base(DeclarativeBase):
    """Tüm tablo modellerinin ortak atası."""


engine = create_engine(
    get_database_url(),
    pool_pre_ping=True,  # kopmuş bağlantıları kullanmadan önce yokla
    connect_args={"connect_timeout": DB_CONNECT_TIMEOUT},  # DB yoksa /health uzun beklemesin
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Her istek için bir oturum açar, istek bitince kapatır (FastAPI dependency)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Uç fonksiyonlarında "db: DbSession" yazmak yeterli.
DbSession = Annotated[Session, Depends(get_db)]
