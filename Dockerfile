# syntax=docker/dockerfile:1

# Taban imaj etiketle değil digest ile sabit: etiket başka imaja kaydırılsa da aynı imaj gelir.
# Güncellemek için: docker buildx imagetools inspect python:3.12-slim -> Digest satırı.

# ---------- 1. aşama: builder ----------
# Bağımlılıkları ayrı bir sanal ortama (venv) kurar. Bu aşama son imaja girmez.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS builder

RUN python -m venv /opt/venv

# Sadece requirements.txt kopyalanır; kod değişince bağımlılık katmanı önbellekten gelir.
# Kurulumdan sonra pip venv'den silinir: çalışırken gerekmez, imajı ~13 MB küçültür.
COPY requirements.txt /tmp/requirements.txt
RUN /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt \
    && /opt/venv/bin/pip uninstall -y pip

# ---------- 2. aşama: runtime ----------
# Son imaj: sadece venv + uygulama dosyaları. Derleme artıkları yok.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime

# .pyc yazma, çıktıyı tamponlama, venv'i PATH'in başına koy.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/venv/bin:$PATH

# Sürüm bilgisi derleme sırasında verilir (--build-arg APP_VERSION=...).
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION

# Taban imajın sabitli digest'inde düzeltmesi yayımlanmış Debian güvenlik açıkları var
# (OpenSSL CVE-2026-107494, CVE-2026-124709; zstd CVE-2026-124851). Paketleri günceller.
# Yeni digest çıkınca bu satır kaldırılabilir.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Root olmayan sistem kullanıcısı (uid 10001), ev dizini yok, giriş kabuğu yok.
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app

# Hazır venv'i builder aşamasından al.
COPY --from=builder /opt/venv /opt/venv

# Uygulama dosyaları root'a ait kalır; app kullanıcısı sadece okuyabilir.
COPY app/ /app/app/
COPY alembic/ /app/alembic/
COPY alembic.ini /app/alembic.ini
COPY --chmod=755 docker/entrypoint.sh /app/docker/entrypoint.sh

USER app

EXPOSE 8000

# Sağlık kontrolü: curl yok, Python ile /health çağrılır. 2xx dışı cevap hata fırlatır -> çıkış kodu 1.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request, sys; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/health', timeout=3); sys.exit(0)"]

# Başlangıçta önce migration, sonra uvicorn çalışır.
ENTRYPOINT ["/app/docker/entrypoint.sh"]
