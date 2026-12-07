# prodos-todo

Küçük bir görev listesi (to-do) uygulaması; asıl amaç onu repodan canlıya taşıyan CI/CD hattıdır.

## Komutlar

- Testler: `pytest -q`
- Lint: `ruff check .`
- Format kontrolü: `ruff format --check .`
- Her şeyi ayağa kaldır: `docker compose up --build`

## Deploy akışı

1. `main`'e merge edilir.
2. CI çalışır: lint, test, güvenlik taramaları; sonunda GHCR'a `v1.0.<CI koşu no>` etiketli imaj gönderilir.
3. CD otomatik başlar ve imajı staging'e deploy eder.
4. Staging `/health` kontrol edilir: `version` etiketle aynı ve `db` = `ok` olmalı. 15 saniye arayla en fazla 3 dakika denenir.
5. Production onayı beklenir (GitHub `production` environment).
6. Onaydan sonra production'a deploy edilir.
7. Production `/health` aynı şekilde kontrol edilir.

Render'ın ücretsiz katmanı boşta kalınca uyur; ilk istek yaklaşık 1 dakika sürebilir. Sağlık kontrolünün 3 dakika beklemesinin nedeni budur.

### Elle kurulacaklar (GitHub repo ayarları)

- Secrets: `RENDER_STAGING_DEPLOY_HOOK`, `RENDER_PROD_DEPLOY_HOOK`
- Variables: `STAGING_URL`, `PROD_URL`
- Environment: `production`, en az bir required reviewer ile

### Notlar

- `workflow_run` yalnızca varsayılan daldaki (`main`) `cd.yml` ile çalışır. PR'da tetiklenmez; ilk gerçek deneme merge sonrası olur.
- Geri alma: Render panelinden önceki deploy'a dönülür ya da deploy hook'u önceki etiketle (`imgURL=ghcr.io/hilalnrtrn/prodos-todo:v1.0.<eski no>`) elle çağrılır.
