---
description: Testleri çalıştırıp PR aç
---
Şu adımları sırayla yap:
1. `ruff check .` ve `pytest -q` çalıştır. Biri başarısızsa dur ve hatayı raporla.
2. `git status` ve `git diff` ile değişiklikleri incele.
3. Değişikliği Conventional Commits standardına uygun bir mesajla commit'le.
4. Dalı push'la (main'e asla doğrudan push yok).
5. `.github/pull_request_template.md` şablonunu doldurarak PR aç: ne değişti, neden, nasıl test edildi.
6. PR bağlantısını bana ver ve değişikliği sade Türkçe ile özetle.
