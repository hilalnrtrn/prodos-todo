# 0002: Neden Render + Neon

- **Bağlam:** Uygulama bir Docker imajı olarak GHCR'da duruyor; staging ve production iki ayrı ortam gerekiyor.
- **Karar:** Uygulama Render'da, PostgreSQL veritabanı Neon'da çalışır.
- **Neden Render:** Hazır imajı çalıştırabiliyor ve deploy hook ile GitHub Actions'tan tetiklenebiliyor; ücretsiz katmanı var.
- **Neden Neon:** Yönetilen PostgreSQL; bağlantı adresini ortam değişkeni olarak vermek yetiyor.
- **Bedeli:** Ücretsiz Render servisi boşta uyur, ilk istek ~1 dk sürer. Sağlık kontrolü bu yüzden 3 dk bekler.
