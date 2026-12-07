# 0003: Neden FastAPI

- **Bağlam:** Projenin asıl konusu CI/CD hattı; uygulama küçük bir JSON API ve basit bir HTML sayfası.
- **Karar:** Python 3.12 ile FastAPI, SQLAlchemy ve Alembic.
- **Neden:** Az kodla API yazılıyor. Pydantic şemaları gelen veriyi doğruluyor (ör. geçersiz öncelik → 422).
- **Ek kazanç:** `/docs` adresinde API belgesi kendiliğinden oluşuyor; testler `TestClient` ile kolay yazılıyor.
- **Bedeli:** Hazır yönetim paneli veya kullanıcı sistemi yok; bu uygulamada gerekmiyor.
