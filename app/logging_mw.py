"""İstek başına tek satır JSON log.

Sadece şunlar yazılır: zaman, yöntem, yol (path), durum kodu, süre.
Yazılmayanlar: istek/cevap gövdesi, sorgu dizgisi (?a=b), header'lar, IP, hata mesajları.
"""

import json
import logging
import sys
import time
from datetime import UTC, datetime

from fastapi import Request

logger = logging.getLogger("app.request")


def setup_logging() -> None:
    """app.* loglarını stdout'a, sadece mesaj olarak (zaten JSON) yazar."""
    app_logger = logging.getLogger("app")
    if not app_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        app_logger.addHandler(handler)
    app_logger.setLevel(logging.INFO)
    app_logger.propagate = False

    # Uvicorn'un kendi erişim logu IP ve sorgu dizgisini yazar; onu kapatıyoruz.
    logging.getLogger("uvicorn.access").disabled = True


def log_json(log: logging.Logger, level: int, **fields: object) -> None:
    """Alanları tek satır JSON olarak yazar."""
    log.log(level, json.dumps(fields, ensure_ascii=False))


async def request_logging_middleware(request: Request, call_next):
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        log_json(
            logger,
            logging.INFO,
            time=datetime.now(UTC).isoformat(timespec="milliseconds"),
            method=request.method,
            path=request.url.path,
            status=status,
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
        )
