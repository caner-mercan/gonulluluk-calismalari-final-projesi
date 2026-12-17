# Faz 1 · Temel Kurulum ve Veri Katmanı

> **Süre:** Gün 1–3 · **Kapı:** Gate 1 (Gün 3): iki ortamda çalışan, kalıcı iskelet

## Hedef

Çalışan, **kalıcı veri tutan** proje iskeleti: SQLAlchemy modelleri, migration, seed, test altyapısı ve Docker Compose. Sonraki tüm fazlar bunun üstüne kurulur.

## Bu oturuma neyle başlarsın

- `kandostum_schema.sql` (doğrulanmış şema), Sprint 1 Teslim Dosyası, bu roadmap

**Hazır başlangıç promptu** (yeni sohbette yapıştır, dosyaları ekle):

> KanDostum projesi Faz 1. Ekteki `kandostum_schema.sql` ve Sprint 1 Teslim Dosyası'na göre projeyi sıfırdan kur. Yığın: Flask, SQLAlchemy, Flask-Migrate, Bootstrap 5, pytest; veritabanı geliştirmede SQLite, yayında PostgreSQL (DATABASE_URL ile seçilir); Docker Compose. Faz 1 dosyasındaki B1 görevlerini sırayla yap, her görevin 'bitti tanımını' testle kanıtla. Sonunda tüm projeyi zip olarak ver ve çalıştırma komutlarını yaz.

## Görevler (haftalara ve günlere göre)

Sorumlu: **Claude** kodu ve belgeyi üretir ve test eder; **Soykan** ve **Caner** gerçek dünyada yapılması gereken işleri üstlenir. Kutuları bitirdikçe işaretle.

### Hafta 1 (Gün 1–7)

- [ ] **B1-01** · Gün 1 · **Soykan** · ~20 dk — Ortamı hazırla: Python 3.11+, Git, Docker Desktop, GitHub deposuna yazma erişimi
  - **Bitti tanımı:** `python --version`, `git --version`, `docker --version` çıktıları çalışıyor
  - Depo erişimi sorunu bu sohbette çözülmedi: Claude depoya yazamaz; push'u sen yapacaksın
- [ ] **B1-02** · Gün 1 · **Claude** — Proje iskeleti: app factory, config (`DATABASE_URL`, `SECRET_KEY`), blueprint klasörleri, `requirements.txt`, `.gitignore`, `.env.example`
  - **Bitti tanımı:** `flask run` ile boş ana sayfa açılıyor; gizli değerler repoda yok
  - Klasörler: `app/` (auth, ilan, admin, profil, bagis), `migrations/`, `tests/`, `docker/`
- [ ] **B1-03** · Gün 1–2 · **Claude** — 5 SQLAlchemy modeli, `kandostum_schema.sql` ile birebir (CHECK, UNIQUE, indeks, FK silme davranışları)
  - **Bitti tanımı:** Modellerden oluşan şema, SQL şemasıyla aynı tablo, sütun ve kısıtlara sahip (otomatik karşılaştırma testi)
- [ ] **B1-04** · Gün 2 · **Claude** — Flask-Migrate ilk migration ve `flask seed` komutu (hash'li parolalı örnek veri)
  - **Bitti tanımı:** Boş veritabanında `flask db upgrade && flask seed` çalışıyor: 1 yönetici, 3 gönüllü, 1 talep sahibi, 2 ilan
  - Seed parolaları yalnızca geliştirme içindir; yayında `create-admin` kullanılır
- [ ] **B1-05** · Gün 2 · **Claude** — Veritabanından bağımsız sorgular: eşleştirme ve süre sonu SQLAlchemy ile; `yonetici_log` salt-ekleme koruması
  - **Bitti tanımı:** Aynı testler SQLite'ta geçiyor; log güncelle/sil denemesi hata veriyor
  - SQLite'ta trigger, PostgreSQL'de ayrı migration ile trigger; ikisi de testli
  - `INSERT OR IGNORE` yerine her iki veritabanında çalışan yöntem
- [ ] **B1-06** · Gün 3 · **Claude** — pytest altyapısı (geçici veritabanı fixture'ı), ilk 10 test ve GitHub Actions iş akışı (SQLite + PostgreSQL servisi)
  - **Bitti tanımı:** Yerelde testler yeşil; iş akışı dosyası hazır
  - Claude bu ortamda PostgreSQL kurulabiliyorsa PostgreSQL'i yerelde de dener; kurulamazsa PostgreSQL testi Actions'ta çalışır
- [ ] **B1-07** · Gün 3 · **Claude** — Dockerfile ve `docker-compose.yml` (uygulama + PostgreSQL + kalıcı volume)
  - **Bitti tanımı:** `docker compose up` ile uygulama açılıyor; `down` ve tekrar `up` sonrası veri duruyor
- [ ] **B1-08** · Gün 3 · **Soykan** · ~30–45 dk — Zip'i indir, kendi bilgisayarında çalıştır, GitHub'a push et, Actions sonucunu izle
  - **Bitti tanımı:** **Gate 1:** iki ortamda (SQLite, Docker+PostgreSQL) uygulama açılıyor ve veri kalıcı

## Bu fazın çıktısı

Proje zip'i (iskelet, modeller, migration, seed, testler, Docker dosyaları), `CHANGELOG.md`, çalıştırma komutları

## Senin doğrulaman (kendi bilgisayarında)

- [ ] `python -m venv .venv` → `pip install -r requirements.txt` → `flask db upgrade` → `flask seed` → `flask run`
- [ ] `docker compose up -d` → tarayıcıda aç → `docker compose down` → `docker compose up -d` → verinin durduğunu kontrol et
- [ ] `pytest` yeşil

## Faz çıkış kriterleri

- [ ] 5 tablo hem SQLite'ta hem PostgreSQL'de aynı şemayla kuruluyor
- [ ] Docker volume ile veri yeniden başlatmada kalıyor
- [ ] ≥ 10 test yeşil

## Risk ve önlem

SQLite ile PostgreSQL arasında davranış farkı çıkabilir (tarih fonksiyonları, trigger). Bu yüzden testler baştan iki veritabanında koşuyor; fark bulunursa bu fazda düzeltilir.

## Rapora yansıması

§10 ve §11 güncellenir: SQLAlchemy, geliştirmede SQLite, yayında PostgreSQL, Docker.

## Oturum sonu

Claude'dan şunları iste: projenin **güncel zip'i**, `CHANGELOG.md`'ye bu fazın eklenmesi ve açık kalan maddelerin listesi. Zip'i indirip GitHub'a push et.

---
Roadmap özeti: 00-README · Sonraki: Faz 2
