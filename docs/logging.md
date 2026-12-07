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

İstek satırı dışında yalnızca iki olay satırı vardır; ikisi de hatanın sadece **türünü** yazar:

- `{"event": "health_db_error", "error_type": "OperationalError"}`: `/health` veritabanına ulaşamadı (yanıt 503).
- `{"event": "unhandled_error", "error_type": "..."}`: bir uçta beklenmeyen hata oldu. İstemci genel bir `500` alır, traceback basılmaz.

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
4. Deploy sırasında migration çıktısı (`alembic upgrade head`) da aynı akışta görünür.

## UptimeRobot ile /health izleme

`/health` her şey yolundaysa `200` ve `{"status": "ok", ..., "db": "ok"}`, veritabanına ulaşılamıyorsa `503` döner. Bu yüzden basit bir HTTP kontrolü hem uygulamanın hem veritabanının durumunu yakalar.

1. UptimeRobot'ta **New Monitor** açın, tür olarak **HTTP(s)** seçin.
2. URL: `https://<servis-adı>.onrender.com/health` (https ile).
3. Kontrol aralığını ve uyarı kanalını (e-posta vb.) seçin.
4. Staging ve production için **ayrı** iki monitör kurun.
5. Alarm gelince önce Render **Logs** sekmesinde `health_db_error` veya `unhandled_error` satırlarına bakın; geri alma gerekiyorsa `docs/runbook.md`.

Not: Ücretsiz plan kontrol aralıkları ve Render ücretsiz servislerinin uyku davranışı burada doğrulanmadı; kurulumda UptimeRobot ve Render panelinden kontrol edin.
