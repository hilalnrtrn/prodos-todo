# Loglama ve izleme

## Log biçimi

Uygulama her istek için stdout'a **tek satır JSON** yazar (`app/logging_mw.py`):

```json
{"time": "2026-12-08T10:15:02.481+00:00", "method": "GET", "path": "/tasks", "status": 200, "duration_ms": 3.42}
```

| Alan | Anlamı |
| --- | --- |
| `time` | İsteğin bittiği an, UTC, milisaniyeli |
| `method` | HTTP yöntemi (`GET`, `POST`...) |
| `path` | Sadece yol. `?` sonrası (sorgu dizgisi) yazılmaz |
| `status` | HTTP durum kodu |
| `duration_ms` | İsteğin süresi, milisaniye |

İstek satırı dışında yalnızca şu olay satırları vardır. Hata olaylarında hatanın sadece **türü** yazılır, mesajı yazılmaz:

- `{"event": "health_db_error", "error_type": "OperationalError"}`: `/health` veritabanına ulaşamadı (yanıt 503).
- `{"event": "unhandled_error", "error_type": "..."}`: bir uçta beklenmeyen hata oldu. İstemci genel bir `500` alır, traceback basılmaz.

Konteyner açılışında `python -m app.migrate` (`app/migrate.py`) üç olay yazar:

- `{"event": "migration_done", "result": "upgraded"}`: migration'lar uygulandı (ya da zaten günceldi), uygulama başlar. Atlama durumunda `result` değeri `"skipped"` olur.
- `{"event": "migration_skipped", "reason": "db_revision_unknown_to_this_image", "db_revisions": [...], "image_head": "..."}`: uyarı. Veritabanı bu imajın bilmediği daha yeni bir revizyonda (rollback durumu); migration atlanır, uygulama yine başlar. Revizyon kimlikleri (ör. `0002`) sır değildir.
- `{"event": "migration_failed", "error_type": "..."}`: başka bir hata (bağlantı, SQL, eksik `DATABASE_URL`). Açılış durur.

## Asla loglanmayanlar

- Parola, token, API anahtarı
- `DATABASE_URL` veya herhangi bir bağlantı adresi
- E-posta, telefon gibi kişisel veriler
- İstek ve cevap gövdesi
- Sorgu dizgisi (`?email=...&token=...`): yalnızca `path` yazılır
- Header'lar ve IP adresi
- Hata mesajları ve traceback (veritabanı hata mesajı adres, kullanıcı adı veya kişisel veri içerebilir)

Uvicorn'un kendi erişim logu kapalıdır (`--no-access-log` ve `setup_logging`), çünkü o satır IP ve sorgu dizgisini yazar.

Bu kurallar `tests/test_logging.py` ile denetlenir. Örneğin `test_db_url_and_query_string_never_logged`, mesajında bağlantı adresi geçen bir veritabanı hatası üretip `/tasks?email=...&token=...` çağırır ve hiçbir log satırında adresin, sorgu dizgisinin veya kişisel verinin geçmediğini doğrular.

Yeni bir log satırı eklerken `log_json(...)` kullanın ve yalnızca sabit, zararsız alanlar yazın.

## Render loglarına nereden bakılır

1. Render panelinde (dashboard.render.com) ilgili servisi açın. Staging ve production ayrı servislerdir; doğru olanı seçtiğinizden emin olun.
2. Soldaki menüden **Logs** sekmesine girin. Uygulamanın stdout'u burada canlı akar.
3. Arama kutusuna metin yazarak süzün, örneğin `"status": 500` veya `unhandled_error`.
4. Açılışta çalışan `python -m app.migrate` satırları da aynı akışta görünür: `migration_done`, `migration_skipped` veya `migration_failed` arayın.

## UptimeRobot ile /health izleme

`/health` her şey yolundaysa `200` ve `{"status": "ok", ..., "db": "ok"}`, veritabanına ulaşılamıyorsa `503` döner. Bu yüzden basit bir HTTP kontrolü hem uygulamanın hem veritabanının durumunu yakalar.

Kurulu olan tek monitör **production** içindir:

- Tür: **HTTP(s)**
- URL: `https://prodos-todo-prod.onrender.com/health`
- Kontrol aralığı: 5 dakika (bkz. README'deki 4 numaralı ekran görüntüsü)

Staging için UptimeRobot monitörü yoktur. Staging'in sağlığı her deploy'da CD'deki **Staging sağlık kontrolü** adımıyla görülür.

Alarm gelince önce production servisinin Render **Logs** sekmesinde `health_db_error`, `unhandled_error` veya `migration_failed` satırlarına bakın; geri alma gerekiyorsa `docs/runbook.md`.

Not: Render ücretsiz servislerinin uyku davranışının monitörle etkileşimi burada doğrulanmadı.
