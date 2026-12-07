#!/bin/sh
# Konteyner başlangıç betiği.
# set -e: bir komut hata verirse dur. set -u: tanımsız değişken kullanılırsa dur.
set -eu

# Veritabanı şemasını en güncel sürüme getir (DATABASE_URL ortamdan okunur, ekrana yazılmaz).
# Veritabanı bu imajın bilmediği daha yeni bir revizyondaysa (rollback) migration atlanır,
# uyarı loglanır ve uygulama yine başlar. Diğer migration hataları başlatmayı durdurur.
python -m app.migrate

# exec: uvicorn ana süreç (PID 1) olur, durdurma sinyallerini doğrudan alır.
# PORT verilmezse 8000. Erişim logu kapalı (istek ayrıntıları loga düşmesin).
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --no-access-log
