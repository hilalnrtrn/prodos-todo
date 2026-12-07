# Runbook

## Deploy nasıl yapılır

Deploy için elle komut çalıştırılmaz. Her şey `main`'e merge ile başlar.

1. Dalda çalışın, PR açın.
2. PR'daki altı kontrolün yeşil olmasını bekleyin, sonra merge edin.
3. Actions sekmesinde **CI** koşusu başlar. Sonunda imaj GHCR'a gönderilir.
4. CI bitince **CD** koşusu kendiliğinden başlar ve staging'e deploy eder.
5. Staging sağlık kontrolü yeşil olunca koşu onay bekler.
6. CD koşusunu açın. Başlıktaki commit'in `main`'in son commit'i olduğuna bakın.
7. **Review deployments** → `production` → **Approve and deploy**.
8. Production sağlık kontrolü yeşilse deploy bitti.

Kontrol: tarayıcıda `/health` açın. `version` yeni etiketi, `db` `ok` göstermeli.

## Hat kırıldıysa ilk bakılacak 3 yer

1. **Actions'ta kırmızı iş ve adım.** Koşuyu açın, kırmızı işe tıklayın, kırmızı adımın logunu okuyun. Lint, test, trivy gibi adım adları sorunun türünü söyler.
2. **Secret ve variable'lar.** Log `... tanımlı değil` diyorsa Settings → Environments altında hook secret'ına, Settings → Variables altında `STAGING_URL` / `PROD_URL`'e bakın.
3. **Render paneli ve GHCR paketi.** Deploy isteği kabul edildi ama sağlık kontrolü kırmızıysa Render'da servisin **Events** ve **Logs** sekmesine bakın. İmaj etiketinin "Packages" listesinde olduğunu kontrol edin.

## Uygulama düştüyse ilk bakılacak 3 yer

1. **`/health` yanıtı.** Yanıt yoksa uygulama ayakta değil (ya da uyuyor; 1 dakika bekleyin). `503` ve `"db": "error"` dönüyorsa sorun veritabanı bağlantısında.
2. **Render Logs.** Şunları arayın: `health_db_error` (veritabanına ulaşılamıyor), `unhandled_error` (kodda hata), `migration_failed` (açılışta migration kırıldı).
3. **Neon paneli ve son deploy.** Veritabanı ayakta mı, ona bakın. Sorun son deploy'la başladıysa aşağıdaki adımlarla bir önceki sürüme geri alın.

## Geri alma

### Ne zaman kullanılır

Yeni sürüm canlıya çıktıktan sonra bir hata fark edildiyse ve düzeltme hemen hazır değilse, uygulama daha önce çalışan bir sürüme geri alınır. Geri alma `Rollback` iş akışıyla yapılır.

### Önceki etiketi bulmak

Etiketler `v1.0.N` biçimindedir. Önceki bir etiketi şu iki yerden bulabilirsiniz:

- GitHub'da repo sayfası → "Packages" → `prodos-todo` paket sayfası: gönderilmiş tüm etiketler listelenir.
- Actions sekmesinde eski CD koşuları: başlıkları `CD v1.0.N (...)` şeklindedir. Sorunsuz çalıştığını bildiğiniz son koşunun etiketini alın.

Dikkat:

- Etiketi `deploy-prod` işi yeşil olan bir CD koşusundan alın. PR'ların CI koşuları da numara harcar; o numaralar için imaj yoktur ve o CD koşularında işler atlanmış (skipped) görünür.
- Seçtiğiniz etiketin "Packages" listesinde olduğunu kontrol edin.
- `/health` çıktısında `version` alanı olmayan çok eski bir sürüme dönülürse sağlık kontrolü her zaman kırmızı biter (sürüm karşılaştırılamaz).

### Adımlar

1. GitHub'da repoyu açın, **Actions** sekmesine gidin.
2. Soldaki listeden **Rollback** iş akışını seçin.
3. Sağdaki **Run workflow** düğmesine basın.
4. Branch: **main** seçili kalsın.
5. `tag` alanına geri dönülecek etiketi yazın (ör. `v1.0.7`).
6. `environment` alanından ortamı seçin: `staging` veya `production`.
7. **Run workflow** düğmesine basın.
8. Production seçildiyse onaylayıcı koşuyu açar ve **Review deployments** ile onaylar.
9. Koşunun sonundaki **Sağlık kontrolü** adımına bakın:
   - Yeşilse geri alma bitti.
   - Kırmızıysa adımın logundaki `version` ve `db` değerlerine bakın. `version` seçtiğiniz etiket değilse yeni sürüm ayağa kalkmamıştır; `db` `ok` değilse veritabanı bağlantısında sorun vardır.
   - Kırmızıysa ayrıca Render panelinde deploy durumuna bakın. İmaj çekilemezse Render'ın eski sürümü çalıştırmaya devam edip etmediği doğrulanmadı.

Etiket `v1.0.N` biçiminde değilse koşu onaydan önce, ilk adımda durur.

### Önemli: migration'lar

Migration içeren bir sürüm geri alınırsa kod eski sürüme döner, ama tablo değişikliği veritabanında kalır. Geri alma veritabanını geri almaz.

Bu yüzden migration'lar geriye dönük uyumlu yazılır:

- Önce yeni sütun eklenir. Eski kod onu kullanmayı bırakınca, sonraki bir sürümde silinir.
- Sütun silme veya yeniden adlandırma tek adımda yapılmaz.

Böylece eski kod, yeni şemayla da çalışmaya devam eder.

### Açılışta migration ve rollback

Konteyner her açılışta `python -m app.migrate` çalıştırır:

- Veritabanı bu imajın bildiği bir revizyondaysa (veya boşsa) şema `head`'e yükseltilir.
- Veritabanı bu imajın **bilmediği, daha yeni** bir revizyondaysa (rollback durumu) migration atlanır, logda `migration_skipped` uyarısı (veritabanının ve imajın revizyonu) görünür ve uygulama yine başlar. Migration'lar geriye dönük uyumlu olduğu için eski kod yeni şemayla çalışır.
- Diğer her hata (bağlantı, SQL, eksik `DATABASE_URL`) açılışı durdurur; logda yalnızca `migration_failed` ve hatanın türü görünür.

### ⚠️ En eski güvenli geri dönüş noktası

**v1.0.15 ve öncesindeki imajlara, `0002` (görev önceliği) migration'ı uygulandıktan sonra geri dönülemez.** O imajlar açılışta düz `alembic upgrade head` çalıştırır, `0002`'yi tanımaz ve `Can't locate revision identified by '0002'` hatasıyla açılmaz (yerelde eski kodla denenerek doğrulandı). Zaten yayınlanmış imajlar değiştirilemez.

**En eski güvenli geri dönüş noktası, görev önceliğini ve bu düzeltmeyi getiren PR'ın sürümüdür:** bu PR `main`'e birleştikten sonra `deploy-prod` işi yeşil biten ilk CD koşusunun etiketi (v1.0.16'dan büyük bir `v1.0.N`). Rollback'te bundan daha eski bir etiket seçmeyin.

### Notlar

- Rollback, CD ile aynı sırayı (`concurrency: cd`) kullanır; ikisi asla aynı anda çalışmaz.
- GitHub aynı sırada en fazla bir bekleyen koşu tutar. Bekleyen bir CD varken rollback başlatılırsa bekleyen CD iptal olur; tersi de olur (bekleyen rollback varken yeni CD gelirse rollback iptal olur). Bir koşu "Cancelled" görünürse durumu kontrol edip gerekiyorsa yeniden başlatın.
- Production onayı bekleyen bir CD koşusu varsa rollback onun bitmesini bekler. Önce o CD koşusu reddedilir, sonra rollback çalışır.
- Şu an production'da tek onaylayıcı var (ben) ve "Prevent self-review" kapalı; rollback'i başlatan kişi kendi koşusunu onaylayabilir. Bu ayar açılırsa tek onaylayıcı kendi koşusunu onaylayamaz; o zaman ikinci bir onaylayıcı gerekir.
- Staging rollback'i onay istemez. Bu bilinçli bir tercih: staging'de hız öncelikli.
- `main`'e yeni bir merge olunca CD yeni sürümü tekrar deploy eder. Yani hata düzeltilmeden `main`'e merge etmeyin; yoksa hatalı sürüm geri gelir.
- Deploy hook adresi elle kullanılmaz; shell geçmişine veya ekran paylaşımına düşebilir.
- `workflow_dispatch` ile çalışan iş akışları Actions'ta yalnızca dosya `main` dalında olunca görünür.
