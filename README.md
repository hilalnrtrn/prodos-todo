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

- Environment `staging`: secret `RENDER_STAGING_DEPLOY_HOOK`, deployment branch yalnızca `main`.
- Environment `production`: secret `RENDER_PROD_DEPLOY_HOOK`, en az bir required reviewer, "Prevent self-review" açık, deployment branch yalnızca `main`.
- Hook'lar repo secret'ı değil environment secret'ı olmalı. Repo secret'ı olursa repoya yazabilen biri kendi dalındaki bir workflow ile okuyabilir ve onayı atlar. Kontrol: Settings → Secrets and variables → Actions → Repository secrets altında `RENDER_*_DEPLOY_HOOK` adında secret olmamalı.
- Variables: `STAGING_URL`, `PROD_URL` (`https://` ile başlamalı).
- `production` environment GitHub'da yoksa GitHub onu korumasız oluşturur ve prod deploy onay beklemez. Merge sonrası ilk koşuda onay ekranının çıktığını kontrol edin.

### Notlar

- `workflow_run` yalnızca varsayılan daldaki (`main`) `cd.yml` ile çalışır. PR'da tetiklenmez; ilk gerçek deneme merge sonrası olur.
- Koşu başlığında etiket ve commit SHA'sı görünür. Onaylamadan önce bunun `main`'in son commit'i olduğuna bakın; eski bir CI koşusu tekrar çalıştırılırsa eski sürüm deploy edilir.
- Geri alma: `Rollback` iş akışıyla yapılır; adımlar [docs/runbook.md](docs/runbook.md) içinde. Hook adresi elle kullanılmaz; shell geçmişine veya ekran paylaşımına düşebilir.
- Bilinen sınır: deploy etiketle (`v1.0.N`) yapılır, etiket değişebilir. CI tekrar çalışırsa aynı etikete yeni derlenmiş imaj yazılır. Bu, geri alma (rollback) için de geçerlidir: aynı etikete sonradan yeni imaj yazıldıysa rollback beklenen kodu getirmeyebilir. Digest (`@sha256:`) ile deploy ayrı bir iş olarak planlandı.
