# Yapay zekâ kullanım günlüğü

Önemli promptlar, Claude'un önerip benim kabul ettiğim veya reddettiğim şeyler ve nedenleri.

| Tarih | Ne istedim | Claude ne önerdi | Kararım ve nedeni |
| --- | --- | --- | --- |
| 2026-12-06 | CI güvenliği | Action'ları commit SHA ile sabitle (trivy-action saldırısı) | Kabul. Etiketler değiştirilebilir, SHA değişmez |
| 2026-12-07 | Faz 2: FastAPI to-do API, /health, Alembic, JSON log, HTML arayüz | Plan: dosya yapısı, uçlar, commit sırası; TEST_DATABASE_URL yoksa testler atlansın (skip) | Değiştirdim: skip yerine açık hatayla başarısız olsun, çünkü CI'da testlerin sessizce atlanmasını istemiyorum |
| 2026-12-07 | Bağımlılıklar | pytest, httpx, ruff requirements.txt içinde | Reddettim: requirements-dev.txt'ye taşındı (`-r requirements.txt`), çalışma imajı test araçlarını taşımasın |
| 2026-12-07 | Log güvenliği | Uvicorn'un kendi erişim logunu kapat (IP ve sorgu dizgisi yazıyor), /health hatasında sadece hata türünü logla | Kabul. Sorgu dizgisinde token, hata mesajında veritabanı adresi olabilir |
