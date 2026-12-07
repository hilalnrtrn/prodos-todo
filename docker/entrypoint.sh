#!/bin/sh
# Konteyner başlangıç betiği.
# set -e: bir komut hata verirse dur. set -u: tanımsız değişken kullanılırsa dur.
set -eu

# Veritabanı şemasını en güncel sürüme getir (DATABASE_URL ortamdan okunur, ekrana yazılmaz).
alembic upgrade head

# exec: uvicorn ana süreç (PID 1) olur, durdurma sinyallerini doğrudan alır.
# PORT verilmezse 8000. Erişim logu kapalı (istek ayrıntıları loga düşmesin).
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --no-access-log
