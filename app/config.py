"""Ortam değişkenlerinden ayar okuma. Sırlar burada sadece okunur, asla yazdırılmaz."""

import os

# Veritabanına bağlanırken en fazla kaç saniye beklenir (adres başına).
# Kısa tutuyoruz: DB yokken /health ve Docker sağlık kontrolü hızlı cevap versin.
DB_CONNECT_TIMEOUT = 2


class ConfigError(RuntimeError):
    """Zorunlu bir ayar eksik olduğunda fırlatılır."""


def get_database_url() -> str:
    """DATABASE_URL'i okur ve SQLAlchemy'nin psycopg (v3) sürücüsüne uygun hale getirir."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        # Mesajda adres ya da parola yok; sadece değişkenin adı var.
        raise ConfigError("DATABASE_URL ortam değişkeni tanımlı değil.")

    # Neon/Render gibi servisler "postgres://" veya "postgresql://" verir.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


def get_app_version() -> str:
    """Uygulama sürümü; APP_VERSION yoksa veya boşsa "dev"."""
    return os.environ.get("APP_VERSION", "").strip() or "dev"
