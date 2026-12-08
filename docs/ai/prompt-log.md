# Yapay zekâ kullanım günlüğü

Önemli promptlar, Claude'un önerip benim kabul ettiğim veya reddettiğim şeyler ve nedenleri.

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-06 | CI güvenliği | Action'ları commit SHA ile sabitle (trivy-action saldırısı) | Kabul. Etiketler değiştirilebilir, SHA değişmez |
| 2026-12-07 | Faz 2: FastAPI to-do API, /health, Alembic, JSON log, HTML arayüz | Plan: dosya yapısı, uçlar, commit sırası; TEST_DATABASE_URL yoksa testler atlansın (skip) | Değiştirdim: skip yerine açık hatayla başarısız olsun, çünkü CI'da testlerin sessizce atlanmasını istemiyorum |
| 2026-12-07 | Bağımlılıklar | pytest, httpx, ruff requirements.txt içinde | Reddettim: requirements-dev.txt'ye taşındı (`-r requirements.txt`), çalışma imajı test araçlarını taşımasın |
| 2026-12-07 | Log güvenliği | Uvicorn'un kendi erişim logunu kapat (IP ve sorgu dizgisi yazıyor), /health hatasında sadece hata türünü logla | Kabul. Sorgu dizgisinde token, hata mesajında veritabanı adresi olabilir |
| 2026-12-07 | Faz 3: çok aşamalı Dockerfile, root olmayan kullanıcı, python ile HEALTHCHECK, compose (app + postgres:16-alpine), kısa connect_timeout, imaj < 200 MB | Plan: devops-engineer ajanı Dockerfile/compose yazsın, ben uygulama kodundaki zaman aşımını düzelteyim, sonunda security-reviewer denetlesin | Kabul |
| 2026-12-07 | `.env.example` okunamıyordu (`Read(./.env.*)` engeli) | Deny kuralını daralt | Kabul, şartla: `.env` ve `.env.local`, `.env.production` gibi gerçek dosyalar yasak kalsın, ayrı chore commit'i |
| 2026-12-07 | İmaj 224 MB çıktı (hedef < 200 MB) | İki ölçülmüş seçenek: `uvicorn[standard]` → `uvicorn` + `httptools` (189 MB) ya da venv'deki `.pyc`'leri sil (191 MB); ikisinde de pip imajdan çıkıyor | uvicorn sadeleştirmeyi seçtim: daha az paket = daha az açık yüzeyi; uvloop'suz yavaşlık bu uygulama için önemsiz |
| 2026-12-07 | DB yokken /health süresi | `connect_timeout` 5 → 2 sn, Alembic'e de eklendi. Ölçüm: ulaşılamayan IP'de 2,0 sn. Compose'da `db` durdurulunca ~4 sn sürüyor, çünkü süre Docker DNS'inin adı çözememesinden geliyor; connect_timeout bunu kapsamıyor | Kabul. Eski 10 sn'nin nedeni (IPv6+IPv4 tahmini) doğrulanmadı |

## Güvenlik denetimi: Faz 3 (security-reviewer, 2026-12-07)

Kapsam: Dockerfile, docker/entrypoint.sh, .dockerignore, .gitattributes, docker-compose.yml, .env.example, requirements.txt, `main..feat/docker` commitleri.

Temiz çıkanlar: git geçmişinde gerçek sır yok; imajın ENV ve katman geçmişinde parola yok; imaja yalnızca `app/`, `alembic/`, `alembic.ini`, `entrypoint.sh` giriyor; konteyner uid 10001 ile çalışıyor; entrypoint ve HEALTHCHECK'te enjeksiyon yolu bulunmadı; loglarda gövde, sorgu dizgisi, IP, adres yok. Bağımlılıklarda bilinen açık var mı: bilinmiyor (pip-audit çalıştırılmadı).

| # | Seviye | Yer | Bulgu | Öneri | Karar |
| --- | --- | --- | --- | --- | --- |
| 1 | Orta | docker-compose.yml:28 | `8000:8000` tüm arayüzlere açık, uygulamada kimlik doğrulama yok | `127.0.0.1:8000:8000` | Düzeltildi (0b57ead) |
| 2 | Orta | Dockerfile:5,17; compose:5 | Taban imajlar etiketle çekiliyor | `@sha256` digest ile sabitle, Dependabot ile güncelle | Düzeltildi (0b57ead): çoklu mimari index digest'i `docker buildx imagetools inspect` ile doğrulandı. Dependabot CI fazında |
| 3 | Orta | .claude/settings.json | Deny listesi tek tek adlara indi; `.env.prod`, `.env.backup` gibi adlar okunabilir | Daha geniş bir desen ile `.env.example` dışını kapat | Düzeltildi (c363f0f): deny listesi genişletildi + `.claude/hooks/block_env_read.py` PreToolUse kancası `.env.example` dışındaki her `.env*` adını engelliyor. Yan etkisi: komut metninde `.env` geçen her şey (ör. commit mesajı) de engellenir; kabul ettim |
| 4 | Orta | requirements.txt | Dolaylı bağımlılıklar sabit değil, hash yok | Kilit dosyası + `--require-hashes`, CI'a pip-audit | CI fazı |
| 5 | Düşük | docker-compose.yml (app) | Sıkılaştırma yok | `read_only`, `tmpfs: /tmp`, `cap_drop: ALL`, `no-new-privileges` | Sonra |
| 6 | Düşük | docker-compose.yml:9,31 | Parola ortam değişkeninde, `docker inspect` ile görünür | Yerelde kabul; production'da Render sır paneli | Kabul (yerel) |
| 7 | Düşük | docker-compose.yml:31 | Parolada `@ / : # %` olursa URL bozulur (sızıntı yok) | `.env.example`'a not | Sonra |
| 8 | Düşük | Dockerfile:1 | `# syntax=docker/dockerfile:1` Docker Hub'dan etiketli imaj çeker | Digest ile sabitle ya da kaldır | Sonra |
| 9 | Bilgi | docker-compose.yml | `docker compose config` parolayı açık basar | CI'da yalnız `--quiet` | Not alındı |
| 10 | Bilgi | entrypoint.sh:7 | Migration, uygulamayla aynı DB kullanıcısıyla çalışıyor (DDL yetkisi) | İleride ayrı rol / pre-deploy adımı | Sonra |
| 11 | Bilgi | Dockerfile:17 | İşletim sistemi paketleri taranmıyor | CI'a trivy/grype; trivy-action SHA ile sabitlensin | CI fazı |
| 12 | Bilgi | .dockerignore | Kara liste yaklaşımı (`*.pem`, `*.key` vb. yok) | `*` dışla, gerekenleri `!` ile aç | Sonra |

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-07 | `docker compose up` sonrası app "failed to resolve host" hatası; gerçek sır dosyası okunmadan kök neden | Parola compose'da URL'nin içine konuyordu; `@ / : # ?` gibi karakterler adresi bozuyor, parolanın bir parçası sunucu adı sanılıyor (sahte parolayla tekrarlandı). Çözüm: URL'de yalnızca `postgresql://`, bağlantı bilgisi `PGHOST/PGUSER/PGPASSWORD/PGDATABASE` ile | Kabul. Parola hiçbir karakter için kaçırma gerektirmiyor; ayrıca hata mesajlarına parola parçası sızması da önleniyor. Bu, denetimdeki 7 numaralı bulguyu kapatıyor |

## Faz 4: CI hattı (2026-12-07)

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-07 | `ci.yml`: lint, test, build, audit, trivy, gitleaks + main'de publish; action'lar verdiğim SHA'larla | 7 SHA'yı `gh api` ile etiketlere karşı doğruladı (hepsi eşleşti). Test DB'si için parola yerine `POSTGRES_HOST_AUTH_METHOD: trust` (dosyada sır yok). APP_VERSION iş akışı seviyesinde tek yerde | Kabul. Yeni dal açma önerisini reddettim: mevcut `ci/pipeline` dalında çalışılsın |
| 2026-12-07 | publish izinleri | Yalnızca `packages: write` yazılırsa checkout okuyamaz; iş seviyesi izin genel izni ezer. `contents: read` + `packages: write` | Kabul. Yeni yetki yine yalnızca packages: write |
| 2026-12-07 | "Taranan imaj = gönderilen imaj" | Üç derleme aynı Dockerfile ve build-arg ile, GHA önbelleği paylaşılıyor. Byte-byte aynılık için imajı tar olarak taşımak gerekir; listede olmayan upload/download-artifact SHA'larını uydurmadı | Şimdilik değiştirmedim: bilinen sınır (denetim #2) |

### Güvenlik denetimi: ci.yml (security-reviewer)

| # | Seviye | Bulgu | Karar |
| --- | --- | --- | --- |
| 1 | Orta | SHA'lar etiketlerle eşleşiyor mu bilinmiyor | Zaten doğrulanmıştı (`gh api .../commits/<etiket>`) |
| 2 | Orta | publish imajı yeniden derliyor; hash kilidi yok, taranan ile gönderilen farklı olabilir | Şimdilik değiştirilmedi. Bilinen sınır; sonraki iyileştirme: imajı artifact olarak taşımak (build'de tar, trivy ve publish aynı tar'ı kullanır) |
| 3 | Düşük-Orta | publish GHA önbelleğine güveniyor (main'de çalışan zararlı paket önbelleği zehirleyebilir) | Düzeltildi: publish'te `cache-from` kaldırıldı, `no-cache: true`. Bedeli: yayın derlemesi her seferinde sıfırdan, birkaç dakika daha uzun |
| 4 | Düşük | checkout token'ı `.git/config`'e yazıyor | Düzeltildi: tüm checkout'larda `persist-credentials: false` |
| 5 | Düşük | pip-audit sürümsüz | Düzeltildi: `pip-audit==2.10.1` |
| 6–10 | Bilgi | trust auth (geçici runner), izinler, PR'da push yolu yok, tek sır GITHUB_TOKEN, script injection yok | Değişiklik yok |

Önceki denetimden kapananlar: #4'ün pip-audit kısmı ve #11 (trivy) bu fazla CI'a eklendi. Hash kilidi (#4'ün diğer yarısı) hâlâ açık.

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-07 | PR 3'te trivy kırmızı: 7 HIGH (OpenSSL CVE-2026-107494, CVE-2026-124709 → libssl3t64, openssl, openssl-provider-legacy; zstd CVE-2026-124851 → libzstd1). Python paketlerinde açık yok | Taban imajın güncel digest'i sabitliyle aynı, digest güncellemesi işe yaramaz. Düzeltmeler Debian `stable-security`'de var. Runtime aşamasına `apt-get upgrade` ekle; ignore yok çünkü hepsinin düzeltmesi var. Alternatif: sürümle tek tek yükseltme (Debian eski sürümü kaldırınca derleme kırılır) | `apt-get upgrade` kabul. Bedeli: derleme o günkü Debian deposuna bağlı (#2'yi biraz büyütür); yeni digest çıkınca satır kaldırılacak |
| 2026-12-07 | İmaj boyutu | Yükseltme katmanı +12,8 MB (eski kütüphaneler alt katmanda kalıyor). Katman toplamı: 201,5 → 214,3 MB; `docker images`: 265 → 282 MB. Önceki 189 MB ölçümü bu makinede tekrar elde edilemedi, yöntemi bilinmiyor | 200 MB hedefini bıraktım. Hedef: taban imaj + küçük uygulama katmanı. Açılmış boyut ~214 MB, bunun ~179 MB'ı python:3.12-slim. Güvenlik güncellemeleri +13 MB ekledi, bilinçli takas. |

## Faz 5: CD hattı (2026-12-08)

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-08 | `cd.yml`: CI main'de yeşil bitince staging → /health → onaylı production → /health; etiket `v1.0.<CI run_number>`, hook adresi logda görünmesin, `permissions: {}`, üçüncü taraf action yok | `head_branch == 'main'` kontrolüne `event == 'push'` ve "aynı repo" şartı eklensin (fork'tan "main" adlı daldan PR da `head_branch == 'main'` gösterir). Checkout bile yok, sadece curl + jq. `concurrency: cd`, iptal yok. Sağlık kontrolünde ham gövde yazılmaz, sadece version/db | Kabul. Bilinen sınır: `workflow_run` yalnızca main'deki dosyayla çalışır, ilk gerçek test merge sonrası |

### Güvenlik denetimi: cd.yml (security-reviewer, 2026-12-08)

Temiz çıkanlar: script injection yok (`run:` içinde `${{ }}` yok), `permissions: {}`, PR/fork/main dışı koşular deploy edemiyor, secret veya değişken boşsa iş kırmızı oluyor.

| # | Seviye | Bulgu | Karar |
| --- | --- | --- | --- |
| 1 | Orta | `production` environment yoksa GitHub korumasız oluşturur, onay beklenmez | GitHub ayarı (benim işim): reviewer, self-review engeli, yalnız `main`. README'ye yazıldı |
| 2 | Orta | Hook'lar repo secret'ı olursa herhangi bir daldaki workflow okuyabilir, onay atlanır | Düzeltildi: `deploy-staging`'e `environment: staging`; hook'lar environment secret'ı olacak (README) |
| 3 | Orta | `workflows: ["CI"]` sadece ada bakar | Düzeltildi: `workflow_run.path == '.github/workflows/ci.yml'` şartı |
| 4 | Orta | Etiketle deploy; CI tekrar çalışırsa aynı etikete farklı imaj yazılır | Sonra: digest ile deploy ayrı PR (ci.yml da değişmeli). README'de bilinen sınır |
| 5 | Düşük | Eski CI koşusu tekrar çalışırsa eski sürüm deploy edilir; concurrency yorumu yanlıştı | Düzeltildi: `run-name`'de etiket + commit SHA, loga commit yazılıyor, yorum düzeltildi |
| 6 | Düşük | curl hata metni maskelenmemiş bir hook parçası taşıyabilir; adres komut satırında | Düzeltildi: stderr loga gitmez, sadece HTTP kodu; adres stdin ile `--config -` |
| 7 | Düşük | Deploy isteğinde zaman aşımı yok | Düzeltildi: `--max-time 30`, `--retry` bilerek yok (çift deploy) |
| 8 | Düşük | `/health`'ten gelen değerler loga workflow komutu sokabilir | Düzeltildi: `tr -cd 'A-Za-z0-9._-'` ve 40 karakter sınırı |
| 9 | Bilgi | Sağlık adresi http olabilir | Düzeltildi: `https://` şartı ve `--proto '=https'` |
| 12 | Bilgi | README hook'u elle çağırmayı öneriyordu | Düzeltildi: geri alma Render panelinden |

## Faz 6: Geri alma (2026-12-08)

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-08 | `rollback.yml`: `workflow_dispatch`, girdiler tag + environment, etiket `^v1\.0\.[0-9]+$` ile doğrulansın, production onaylı, hook adresi loga düşmesin, /health 3 dk kontrol | Ayrı `validate` işi onaydan önce etiketi doğrulasın (onaylayıcı geçersiz etiket görmez). Tek iş + `environment: ${{ inputs.environment }}`: her environment kendi hook'unu okur. CD ile aynı concurrency grubu (`cd`). Deploy ve sağlık adımları cd.yml'den kopya. README'deki "Render panelinden" notu `docs/runbook.md`'ye yönlendirilsin | Kabul. Bilinen sınır: GHCR'da olmayan bir etiket verilirse Render'ın ne yaptığı doğrulanmadı |

### Güvenlik denetimi: rollback.yml (security-reviewer, 2026-12-08)

Temiz çıkanlar: script injection yok (`run:` içinde `${{ }}` yok), `validate` işi atlatılamıyor (`needs` + deploy işinde aynı kontrol), staging koşusu prod hook'unu okuyamıyor (her environment kendi secret'ı), hook adresi loga düşmüyor, `permissions: {}`.

| # | Seviye | Bulgu | Karar |
| --- | --- | --- | --- |
| 1 | Orta | PR CI'ları da CD koşusu başlatır; işleri atlansa da koşu `cd` grubuna girip bekleyen CD/rollback'i iptal edebilir | Düzeltildi: cd.yml'de grup koşula bağlandı, deploy etmeyen koşular `cd-skip-<run_id>` grubunda |
| 2 | Düşük | Bekleyen koşular birbirini iptal eder, runbook'ta yazmıyordu | Düzeltildi: runbook notu |
| 3 | Düşük | Ortam adı GitHub ifadesinde harf duyarsız karşılaştırılıyor, beklenmeyen değer geçebilir | Düzeltildi: iki işte birebir `case` kontrolü |
| 4 | Düşük | Runbook, PR numaralı (imajı olmayan) bir etiket seçtirebilir | Düzeltildi: etiket `deploy-prod` işi yeşil olan koşudan alınır, Packages'ta kontrol edilir |
| 5 | Düşük | Etiketle deploy, digest yok (cd.yml #4'ün devamı) | Sonra: digest PR'ı rollback.yml'yi de kapsayacak; README'deki bilinen sınır güncellendi |
| 6 | Düşük | Staging rollback'inde onay yok | Kabul: bilinçli, staging için hız öncelikli; runbook'ta yazılı |
| 7 | Bilgi | Tek onaylayıcı + self-review engeli acil rollback'i kilitleyebilir | Runbook'a not; ikinci onaylayıcı GitHub ayarı (benim işim) |
| 8 | Bilgi | Hook'lar repo secret'ı olursa korumalar işe yaramaz | README'ye kontrol adımı; GitHub ayarı (benim işim) |
| 9 | Bilgi | `version` alanı olmayan eski sürümde sağlık kontrolü hep kırmızı | Runbook notu |
| 10 | Bilgi | Render imajı çekemezse ne olduğu doğrulanmadı | Runbook: Render panelinde deploy durumuna bak |

## Faz 7: Gözlemlenebilirlik (2026-12-08)

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-08 | JSON log biçimini gözden geçir (zaman, yöntem, path, durum, süre); parola, token, DATABASE_URL, kişisel veri, gövde, sorgu dizgisi asla loglanmasın; doğrulayan test; `docs/logging.md` (Render logları, UptimeRobot ile /health) | Biçim zaten doğruydu. Eksik: yakalanmamış hatada istisna dışarı fırlıyor, uvicorn tam traceback basıyordu (DB hata mesajı adres/kişisel veri içerebilir). Düzeltme: middleware hatayı yakalar, `app.error`'a sadece `unhandled_error` + hata türü yazar, istemciye genel 500 döner. Test: mesajında gerçek ve sahte bağlantı adresi geçen DB hatası + `?email=&token=` ile hiçbir logda adres, sorgu dizgisi veya kişisel veri olmadığını doğrular (önce kırmızı, düzeltmeyle yeşil) | Kabul. UptimeRobot ücretsiz plan aralığı ve Render uyku davranışı doğrulanamadığı için dokümanda kesin yazılmadı |

## Görev önceliği (2026-12-08)

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-08 | Görevlere öncelik alanı (düşük/orta/yüksek, varsayılan orta); geriye dönük uyumlu Alembic migration (NOT NULL + varsayılan, eski satırlar orta); API, arayüz, testler; alanı göndermeyen eski istemciler çalışsın | Değer yazımı için üç seçenek: `dusuk/orta/yuksek` (önerilen, ASCII), `düşük/orta/yüksek`, `low/medium/high` | `low/medium/high` seçtim. Arayüz Türkçe etiket gösterir (Düşük / Orta / Yüksek); eski satırlar `medium` alır |
| 2026-12-08 | Şema tasarımı | PostgreSQL ENUM yerine `String(10)` + `CHECK` kısıtı (ENUM'u değiştirmek ve geri almak zor). `server_default='medium'` kalıcı kalsın: priority'yi bilmeyen eski kod da INSERT yapabilsin. API'de alan gönderilmezse `medium`, geçersizse 422 | Kabul |
| 2026-12-08 | Testler | Eski istemci (alan yok), her geçerli değer, geçersiz değerler (`urgent`, boş, null, `High`, `orta`, sayı); migration: 0001'e inip eski satır ekle → yükselt → `medium`; sütunu anmayan INSERT; DB'nin CHECK ile reddetmesi; downgrade sütunu siliyor. Geçici yerel Postgres'te 41 test yeşil | Kabul |
| 2026-12-08 | Rollback uyumu | Bulgu: entrypoint her açılışta `alembic upgrade head` çalıştırıyor; `0002`'den önceki imaja rollback yapılırsa eski kod `0002`'yi tanımıyor ve konteyner açılmıyor. Yerelde `main` koduyla denendi: `Can't locate revision identified by '0002'`. Şema uyumlu, engel yalnızca açılış komutu | Bu PR'da düzeltilmedi, runbook'a bilinen sınır olarak yazıldı. Kalıcı çözüm ayrı `fix/` dalında |
| 2026-12-08 | Rollback sorununu bu PR'da çöz: DB'deki revizyon imajın bilmediği daha yeni bir revizyonsa migration atlansın, uyarı loglansın, uygulama başlasın; diğer migration hataları başlatmayı durdursun; test edilsin; runbook'a "v1.0.15 ve öncesine 0002'den sonra dönülemez" yazılsın | `app/migrate.py`: DB revizyonu imajın migration listesinde yoksa atla (`migration_skipped`, revizyon kimlikleriyle), yoksa `alembic upgrade head`. Hata mesajını ayrıştırmak yerine revizyon listesiyle karşılaştırma (mesaj metni sürümle değişebilir). Hata olursa yalnızca hata türü loglanır, çıkış 1. `entrypoint.sh` artık `python -m app.migrate` çalıştırıyor. Testler gerçek DB ve geçici "eski imaj" kopyasıyla (mock yok): 0002'siz kopya atlıyor ve priority'siz yazabiliyor, bozuk migration ve ulaşılamayan DB açılışı durduruyor ve mesaj/adres loglanmıyor. Docker'da üç senaryo denendi: boş DB → yükseltme; DB `0003`'te → atla, /health ok; DB'ye ulaşılamıyor → çıkış 1. `captured` fixture'ı ortak kullanım için `conftest.py`'ye taşındı | Kabul. Bilinen sınır: atlama, DB'ye yanlışlıkla bambaşka bir projenin revizyonu yazılmışsa da çalışır; uyarı logu bunu görünür kılar. En eski güvenli geri dönüş noktası bu PR'ın sürümü (runbook) |

## Belgeler: README, mimari, runbook, ADR (2026-12-08)

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-08 | README (kurulum, linkler, CI/CD özeti, tek geliştirici notu, ekran görüntüleri), Mermaid mimari şeması, runbook'a deploy ve "ilk 3 yer" listeleri, 3 kısa ADR; uydurma bilgi yok | Linkler ve ayarlar GitHub'dan okundu: `STAGING_URL`/`PROD_URL` variable'ları, `main-koruma` kuralı (onay 0, 6 zorunlu kontrol), `production` ortamında 1 onaylayıcı. Bulgu: belgeler "Prevent self-review açık" diyordu, GitHub'da kapalı | Gerçeği yazdım: tek geliştirici olduğum için self-review kapalı, onayı ben veriyorum. `docs/screenshots` yok; görüntüleri ben ekleyeceğim, bağlantılar sonra. Staging ile prod'un aynı Neon veritabanını kullanıp kullanmadığı repodan görünmediği için yazılmadı |
| 2026-12-08 | Ekran görüntülerine README'den bağlantı; staging ve prod'un ayrı Neon projeleri (`prodos-todo-staging`, `prodos-todo-prod`) kullandığı düzeltmesi | Görüntüler commit'ten önce tek tek açılıp kontrol edildi: token, hook adresi, parola yok. Her biri için görüntüde gerçekten görünen bilgiyle tek satırlık açıklama. Şemada veritabanı iki ayrı kutu oldu | Kabul. Ayrı veritabanı bilgisi benden geldi, repodan doğrulanamaz |

## Arayüz yeniden tasarımı (2026-12-08)

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-08 | Arayüzü modern SaaS seviyesine çıkar (tokenlar, açık/koyu tema düğmesi, rozetler, filtre, boş durum, iskelet, hata şeridi, kısayollar, erişilebilirlik); dış kaynak yok, API/Python/testlere dokunulmasın | `style.css` / `app.js`'e ayırmak yerine tek `index.html`: `app/main.py`'de `StaticFiles` mount'u yok, yalnızca `/` servis ediliyor; ayırmak Python değişikliği gerektirirdi. Testler HTML'e bağlı değil. API'de "tamamlanmayı geri al" ucu olmadığından tamamlanmış görevin onay kutusu tıklanamaz. Filtre istemci tarafında | Kabul. Doğrulama: 1280/375/360 px, açık+koyu tema, ekle/tamamla/sil/filtre, `/` ve Esc, sunucu kapalıyken hata şeridi, konsol temiz; kontrast iki temada en düşük 4,81:1. Planlanan 4 ayrı feat commit'i tek commit oldu (tek dosyanın birbirine bağlı parçaları; PR zaten squash ile birleşiyor) |

## Denetim düzeltmeleri (2026-12-08)

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-08 | Hook kullanan her işin `environment: staging/production` taşıdığını kontrol et; `docs/logging.md`'yi `python -m app.migrate` ve `migration_done/skipped/failed` olaylarına, UptimeRobot kısmını yalnız prod monitörüne göre düzelt; runbook'ta en eski güvenli geri dönüş noktası `v1.0.18`; README'deki environment secret, yalnız-`main` ve onay 0 ifadeleri doğru kalsın | Kontrol: `cd.yml`'de `deploy-staging` → `staging`, `deploy-prod` → `production`; `rollback.yml`'de `rollback` → `${{ inputs.environment }}` (girdi yalnız staging/production, bash'te birebir doğrulanıyor); `validate` hook kullanmıyor. Workflow'larda eksik yok, değişmedi. README zaten doğruydu, değişmedi. Değişenler: `docs/logging.md` (olay listesi, Render Logs adımı, tek prod monitörü, 5 dk aralık), `docs/runbook.md` (v1.0.18) | Kabul. Hook sırlarını environment secret'a ben taşıyacağım |
