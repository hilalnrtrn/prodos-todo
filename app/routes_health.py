"""Sağlık kontrolü: uygulama ayakta mı, veritabanına ulaşılıyor mu?"""

import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import get_app_version
from app.db import DbSession
from app.logging_mw import log_json

router = APIRouter(tags=["health"])
logger = logging.getLogger("app.health")


@router.get("/health")
def health(db: DbSession) -> JSONResponse:
    version = get_app_version()
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - her türlü DB hatası "db: error" demek
        # Hata mesajı adres/kullanıcı adı içerebilir; sadece türünü yazıyoruz.
        log_json(logger, logging.WARNING, event="health_db_error", error_type=type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={"status": "error", "version": version, "db": "error"},
        )
    return JSONResponse(content={"status": "ok", "version": version, "db": "ok"})
