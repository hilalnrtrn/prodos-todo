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
    stg --> dbstg[(Neon PostgreSQL<br/>prodos-todo-staging)]
    prod --> dbprod[(Neon PostgreSQL<br/>prodos-todo-prod)]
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
- **Neon PostgreSQL**: veritabanı. Staging ve production ayrı Neon projelerini kullanır: `prodos-todo-staging` ve `prodos-todo-prod`. Her Render servisi kendi bağlantı adresini ortam değişkeninden alır.
- **UptimeRobot**: production `/health` adresini düzenli yoklar. Uygulama veya veritabanı düşerse haber verir.

Veritabanlarının ayrı olması şu anlama gelir: staging'de yapılan denemeler ve staging'de çalışan migration'lar production verisine dokunmaz. Migration production veritabanında ilk kez production deploy'unda çalışır.

Kod tarafında akış: tarayıcı veya istemci → FastAPI (`app/`) → SQLAlchemy → PostgreSQL. Şema değişiklikleri Alembic migration'larıyla (`alembic/`) yapılır ve konteyner açılırken çalışır.
