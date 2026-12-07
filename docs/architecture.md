# Mimari

```mermaid
flowchart LR
    dev[Geliştirici] -->|dal + PR| pr[GitHub PR]
    pr --> ci[GitHub Actions CI<br/>lint, test, build,<br/>pip-audit, trivy, gitleaks]
    ci -->|main'e merge sonrası<br/>imaj v1.0.N| ghcr[(GHCR<br/>imaj deposu)]
    ci -->|CI yeşil| cd[GitHub Actions CD]
    ghcr -.->|imajı çeker| stg
    cd -->|deploy hook| stg[Render staging]
    stg -->|/health yeşil| ok{Onay}
    ok -->|onaylandı| prod[Render production]
    ghcr -.->|imajı çeker| prod
    stg --> db[(Neon PostgreSQL)]
    prod --> db
    up[UptimeRobot] -->|düzenli istek| health[prod /health]
    health --- prod
```

## Kutular ne yapar

- **Geliştirici**: her işi ayrı bir dalda yapar ve PR açar. `main`'e doğrudan push yoktur.
- **GitHub PR**: değişikliğin incelendiği yer. Altı kontrol yeşil olmadan merge edilemez.
- **CI**: kodu denetler, imajı derler ve tarar. Sadece `main`'de imajı GHCR'a gönderir.
- **GHCR**: GitHub'ın imaj deposu. İmajlar `v1.0.N` etiketiyle saklanır.
- **CD**: CI `main`'de yeşil bitince otomatik başlar. Render'a "bu imajı çalıştır" der.
- **Render staging**: önce buraya deploy edilir. `/health` yeşil olmazsa hat durur.
- **Onay**: production'a çıkmadan önce GitHub'da elle onay verilir.
- **Render production**: canlı uygulama.
- **Neon PostgreSQL**: veritabanı. Uygulama bağlantı adresini ortam değişkeninden alır.
- **UptimeRobot**: production `/health` adresini düzenli yoklar. Uygulama veya veritabanı düşerse haber verir.

Not: Staging ve production'ın aynı Neon veritabanını mı, ayrı veritabanlarını mı kullandığı bu repodan görünmez. Şemada ikisi tek kutu olarak çizildi.

Kod tarafında akış: tarayıcı veya istemci → FastAPI (`app/`) → SQLAlchemy → PostgreSQL. Şema değişiklikleri Alembic migration'larıyla (`alembic/`) yapılır ve konteyner açılırken çalışır.
