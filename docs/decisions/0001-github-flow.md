# 0001: Neden GitHub Flow

- **Bağlam:** Tek geliştirici, tek uzun ömürlü dal (`main`), her merge otomatik deploy edilir.
- **Karar:** GitHub Flow. Her iş kısa ömürlü bir `feat/`, `fix/`, `ci/` veya `docs/` dalında yapılır, PR ile `main`'e girer.
- **Neden:** Basit. `develop` veya `release` dalı gibi ek dallara gerek yok; `main` her zaman deploy edilebilir.
- **Koruma:** PR zorunlu, altı CI kontrolü yeşil olmalı, force-push yasak.
- **Bedeli:** Onay sayısı 0 (tek kişiyim); kontrolü insan değil CI yapar.
