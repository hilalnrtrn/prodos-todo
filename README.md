# prodos-todo

Küçük bir görev listesi (to-do) uygulaması. Görev eklenir, listelenir, tamamlandı işaretlenir ve silinir. Her görevin bir önceliği vardır (düşük, orta, yüksek).

Asıl amaç uygulama değil, onu repodan canlıya taşıyan CI/CD hattıdır.

## Linkler

| Ortam | Adres |
| --- | --- |
| Canlı (production) | https://prodos-todo-prod.onrender.com |
| Staging | https://prodos-todo-staging.onrender.com |

Her ortamda `/health` sağlık durumunu, `/docs` API belgesini gösterir.

Render'ın ücretsiz katmanı boşta kalınca uyur. İlk istek yaklaşık 1 dakika sürebilir; sonraki istekler hızlıdır.

## Teknoloji

- Python 3.12, FastAPI, SQLAlchemy, Alembic (migration), PostgreSQL
- Test: pytest. Lint ve format: ruff
- Konteyner: çok aşamalı Dockerfile, docker-compose
- CI/CD: GitHub Actions. İmaj deposu: GHCR. Sunucu: Render. Veritabanı: Neon

## Gereksinimler

- Git
- Docker ve Docker Compose
- Testleri yerelde çalıştırmak için: Python 3.12 ve bir PostgreSQL veritabanı

## Sıfırdan kurulum

1. Repoyu klonlayın:

   ```bash
   git clone https://github.com/hilalnrtrn/prodos-todo.git
   cd prodos-todo
   ```

2. Örnek ayar dosyasından kendi `.env` dosyanızı oluşturun:

   ```bash
   cp .env.example .env
   ```

   `.env` içinde en az `POSTGRES_PASSWORD` değerini değiştirin. `.env` commit'lenmez.

3. Her şeyi ayağa kaldırın:

   ```bash
   docker compose up --build
   ```

4. Tarayıcıda açın: http://127.0.0.1:8000

Compose iki konteyner açar: uygulama ve PostgreSQL. Uygulama açılırken migration'ları kendisi çalıştırır.

## Testler ve lint

```bash
pip install -r requirements-dev.txt
pytest -q
ruff check .
ruff format --check .
```

Testler gerçek bir PostgreSQL ister. Adresini `TEST_DATABASE_URL` ortam değişkeniyle verin. Bu değişken yoksa testler bilerek hata verir, sessizce atlanmaz.

## CI/CD akışı (özet)

1. Her iş ayrı bir dalda yapılır ve PR açılır.
2. **CI** her PR'da çalışır: lint, test, imaj derleme, bağımlılık taraması (pip-audit), imaj taraması (trivy), sır taraması (gitleaks).
3. Altı kontrol de yeşil olmadan `main`'e merge edilemez.
4. Merge sonrası CI tekrar çalışır ve imajı GHCR'a `v1.0.<CI koşu no>` etiketiyle gönderir.
5. **CD** otomatik başlar: imajı staging'e deploy eder ve `/health`'i kontrol eder.
6. Production için onay beklenir. Onaydan sonra production'a deploy edilir ve `/health` tekrar kontrol edilir.

Sağlık kontrolü: `version` deploy edilen etiketle aynı ve `db` = `ok` olmalı. 15 saniye arayla en fazla 3 dakika denenir. Render uykudan uyanabilsin diye süre uzundur.

Ayrıntılar: [mimari](docs/architecture.md), [runbook](docs/runbook.md), [kararlar](docs/decisions/), [loglama](docs/logging.md).

### Tek geliştirici notu

Projede tek geliştirici benim. Bu yüzden:

- `main` için PR zorunlu, ama gereken onay sayısı **0**. Kendi PR'ımı onaylayamam; onay şartı olsaydı hiçbir PR birleşemezdi.
- Koruma, insan onayı yerine altı zorunlu CI kontrolüyle sağlanır. `main`'e doğrudan push ve force-push kapalıdır.
- Production deploy onayını da ben veririm. Bu yüzden `production` ortamında "Prevent self-review" kapalıdır.

Takım büyürse onay sayısı en az 1'e çıkarılmalı ve "Prevent self-review" açılmalı.

## Ekran görüntüleri

Görüntüler `docs/screenshots/` klasöründe tutulur.

1. [Actions koşu listesi](docs/screenshots/01-ci-yesil.png): PR'ların ve `main`'in CI koşuları ile CD koşuları yan yana.
2. [Onay bekleyen CD](docs/screenshots/02-onay-bekliyor.png): `CD v1.0.10` koşusu "Waiting" durumunda, production onayını bekliyor.
3. [Rollback koşusu](docs/screenshots/03-rollback.png): staging `v1.0.7`'ye geri alındı; `validate` ve `rollback` işleri yeşil.
4. [UptimeRobot alarmı](docs/screenshots/04-uptimerobot-down.png): production `/health` monitörü "Down" gösteriyor; kontrol 5 dakikada bir.
5. [Canlı uygulama](docs/screenshots/05-canli-oncelik.png): production'da `v1.0.18`, "Yüksek" öncelikli bir görevle.
6. [Onaylanmış CD](docs/screenshots/06-cd-onaylandi.png): `CD v1.0.18`; `deploy-staging` ve `deploy-prod` yeşil, production onayı verilmiş.
7. [main-koruma kuralı](docs/screenshots/07-ruleset-main-koruma.png): ruleset aktif, hedef `main`, bypass listesi boş.
8. [GHCR paketi](docs/screenshots/08-ghcr-paket.png): `prodos-todo` imajı, `v1.0.7` ve `sha-4452f80` etiketleriyle.

## GitHub ayarları (elle kurulanlar)

- `main-koruma` kuralı: PR zorunlu (onay 0), zorunlu kontroller lint, test, build, audit, trivy, gitleaks; silme ve force-push yasak.
- Environment `staging`: secret `RENDER_STAGING_DEPLOY_HOOK`, deployment branch yalnızca `main`.
- Environment `production`: secret `RENDER_PROD_DEPLOY_HOOK`, bir onaylayıcı, deployment branch yalnızca `main`.
- Hook'lar repo secret'ı değil environment secret'ı olmalı. Repo secret'ı olursa repoya yazabilen biri kendi dalındaki bir workflow ile okuyabilir ve onayı atlar. Kontrol: Settings → Secrets and variables → Actions → Repository secrets altında `RENDER_*_DEPLOY_HOOK` adında secret olmamalı.
- Variables: `STAGING_URL`, `PROD_URL` (`https://` ile başlamalı).
- `production` environment GitHub'da yoksa GitHub onu korumasız oluşturur ve prod deploy onay beklemez.

## Bilinen sınırlar

- `workflow_run` yalnızca `main`'deki `cd.yml` ile çalışır. PR'da tetiklenmez.
- Koşu başlığında etiket ve commit SHA'sı görünür. Onaylamadan önce bunun `main`'in son commit'i olduğuna bakın; eski bir CI koşusu tekrar çalıştırılırsa eski sürüm deploy edilir.
- Deploy etiketle (`v1.0.N`) yapılır, etiket değişebilir. CI tekrar çalışırsa aynı etikete yeni derlenmiş imaj yazılır; bu rollback için de geçerlidir. Digest (`@sha256:`) ile deploy ayrı bir iş olarak planlandı.
- Geri alma `Rollback` iş akışıyla yapılır: [docs/runbook.md](docs/runbook.md). Hook adresi elle kullanılmaz.
