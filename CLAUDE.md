# prodos-todo

Küçük bir görev listesi (to-do) uygulaması. Asıl amaç uygulama değil, onu repodan canlıya taşıyan CI/CD hattıdır.

## Teknoloji
- Python 3.12, FastAPI, SQLAlchemy, Alembic (migration), PostgreSQL
- Test: pytest. Lint ve format: ruff
- Konteyner: çok aşamalı Dockerfile, docker-compose
- CI/CD: GitHub Actions. İmaj deposu: GHCR. Sunucu: Render (staging + production). Veritabanı: Neon

## Komutlar
- Testler: `pytest -q`
- Lint: `ruff check .` ve `ruff format --check .`
- Her şeyi ayağa kaldır: `docker compose up --build`

## Çalışma kuralları
- `main`'e doğrudan push yok. Her iş `feat/`, `fix/`, `ci/`, `docs/` dalında yapılır ve PR ile birleşir (GitHub Flow).
- Commit mesajları Conventional Commits: `feat:`, `fix:`, `ci:`, `docs:`, `test:`, `chore:`.
- Her faz ayrı dal ve ayrı PR. Tek seferde büyük kod yığını yazma.
- Kod yazmadan önce kısa plan sun, onay bekle.
- Kullanıcıya her zaman Türkçe ve sade yaz.
- Yazdığın her dosyayı sonunda sade Türkçe ile açıkla (kullanıcı canlı görüşmede yapay zekâsız anlatacak).

## Güvenlik kuralları
- Parola, token, bağlantı adresi koda, loga, commit'e veya mesaja yazılmaz. Sırlar ortam değişkeninde ya da GitHub Secrets'ta durur.
- `.env` dosyasını okuma ve commit'leme. Sadece `.env.example` repoda olur.
- GitHub Actions'taki tüm üçüncü taraf action'lar etiketle (`@v1`) değil, tam commit SHA ile sabitlenir; yanına yorumla sürüm yazılır. Neden: trivy-action etiketleri Mart 2026'da ele geçirildi (CVE-2026-33634).
- Loglara şunlar yazılmaz: parola, token, veritabanı adresi, kişisel veri, istek gövdesinin tamamı.
- Bilmediğin veya doğrulayamadığın bilgiyi uydurma; "bilmiyorum" de.

## Roller (.claude/agents)
devops-engineer (Docker, CI/CD), test-writer (sadece test), security-reviewer ve code-reviewer (sadece okur ve rapor verir).

## Kayıt
Önemli promptlar ve reddedilen öneriler `docs/ai/prompt-log.md` dosyasına yazılır.
