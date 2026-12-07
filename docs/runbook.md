# Runbook

## Geri alma

### Ne zaman kullanılır

Yeni sürüm canlıya çıktıktan sonra bir hata fark edildiyse ve düzeltme hemen hazır değilse, uygulama daha önce çalışan bir sürüme geri alınır. Geri alma `Rollback` iş akışıyla yapılır.

### Önceki etiketi bulmak

Etiketler `v1.0.N` biçimindedir. Önceki bir etiketi şu iki yerden bulabilirsiniz:

- GitHub'da repo sayfası → "Packages" → `prodos-todo` paket sayfası: gönderilmiş tüm etiketler listelenir.
- Actions sekmesinde eski CD koşuları: başlıkları `CD v1.0.N (...)` şeklindedir. Sorunsuz çalıştığını bildiğiniz son koşunun etiketini alın.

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

Etiket `v1.0.N` biçiminde değilse koşu onaydan önce, ilk adımda durur.

### Önemli: migration'lar

Migration içeren bir sürüm geri alınırsa kod eski sürüme döner, ama tablo değişikliği veritabanında kalır. Geri alma veritabanını geri almaz.

Bu yüzden migration'lar geriye dönük uyumlu yazılır:

- Önce yeni sütun eklenir. Eski kod onu kullanmayı bırakınca, sonraki bir sürümde silinir.
- Sütun silme veya yeniden adlandırma tek adımda yapılmaz.

Böylece eski kod, yeni şemayla da çalışmaya devam eder.

### Notlar

- Rollback, CD ile aynı sırayı (`concurrency: cd`) kullanır; ikisi asla aynı anda çalışmaz.
- Production onayı bekleyen bir CD koşusu varsa rollback onun bitmesini bekler. Önce o CD koşusu reddedilir, sonra rollback çalışır.
- `main`'e yeni bir merge olunca CD yeni sürümü tekrar deploy eder. Yani hata düzeltilmeden `main`'e merge etmeyin; yoksa hatalı sürüm geri gelir.
- Deploy hook adresi elle kullanılmaz; shell geçmişine veya ekran paylaşımına düşebilir.
- `workflow_dispatch` ile çalışan iş akışları Actions'ta yalnızca dosya `main` dalında olunca görünür.
