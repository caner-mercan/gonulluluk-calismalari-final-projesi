# KanDostum

Yerel acil kan bağışı duyuru ve hatırlatma ağı (Bartın Üniversitesi, Gönüllülük Çalışmaları dersi projesi).
**Canlı site:** https://kandostum.onrender.com (ücretsiz sunucu; uyuyorsa ilk açılış ~1 dk sürebilir)
**Proje ekibi:** Soykan Gülelçin, Caner Mercan

Flask + SQLAlchemy + Bootstrap 5. Veritabanı **her ortamda çalışır**: geliştirmede SQLite, yayında PostgreSQL;
hangisinin kullanılacağını `DATABASE_URL` belirler, kod ve migration'lar aynıdır.

> KanDostum tıbbi karar vermez. Bağışa uygunluğu yalnızca yetkili sağlık kuruluşu belirler.

## Depo haritası

```
.
├── app/ · tests/ · migrations/ · scripts/ · db/ · docker/   → uygulama (Faz 1–6, çalışan kod)
├── Dockerfile · docker-compose.yml · .github/workflows/     → çalıştırma ve CI
├── CHANGELOG.md                                            → fazlarda neler yapıldı
└── docs/
    ├── yol-haritasi/1-yedi-faz-plan/       ilk 7 fazlık plan (md + pdf)
    ├── yol-haritasi/2-sekiz-faz-plan/      güncel 8 fazlık plan
    ├── teslim/                             Sprint 1 teslim dosyaları, şema
    └── TEST_RAPORU.md · ekran/             Faz 6 sonuçları
```

Uygulama kökte durur çünkü GitHub Actions yalnızca kökteki `.github/` klasörünü çalıştırır. Dokümanların haritası: `docs/README.md`.

## 1. Hızlı başlangıç (SQLite, Docker gerekmez)

Python 3.11+ gerekir.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp .env.example .env               # Windows: copy .env.example .env
export FLASK_APP=wsgi.py           # Windows PowerShell: $env:FLASK_APP = "wsgi.py"
flask db upgrade                   # tabloları oluşturur (instance/kandostum.db)
flask seed                         # örnek veri: 1 yönetici, 3 gönüllü, 1 talep sahibi, 5 ilan
flask run                          # http://127.0.0.1:5000
```

Örnek hesaplar (yalnızca geliştirme, parola hepsi `Deneme1234`):
`yonetici@kandostum.test`, `ahmet@kandostum.test` (Bartın, A+), `ayse@kandostum.test`, `mehmet@kandostum.test`, `elif@kandostum.test` (talep sahibi).

### Kim ne yapabilir?

| İşlem | Gönüllü | Hasta yakını | Yönetici |
|---|---|---|---|
| İstatistik sayfasını görme (giriş yapmadan da açılır) | ✓ | ✓ | ✓ |
| Aktif çağrıları ve bildirimleri görme | ✓ | ✓ | ✓ |
| İlan açma, onay bekleyen kendi ilanını düzenleme, kendi ilanını kapatma | ✓ | ✓ | ✓ |
| Eşleştiği ilanda "Yardımcı olabilirim" deme ve geri çekme | ✓ | ✓ | ✓ |
| Bağış kaydı tutma | ✓ | ✓ | — |
| İlan onaylama / reddetme, onay kuyruğunu süzme, işlem günlüğü | — | — | ✓ |

Her ilan **yönetici onayından sonra** yayınlanır. İlan açabilen hesap türleri `app/sabitler.py` içindeki `ILAN_ACABILEN_ROLLER` ile belirlenir.

## 2. Docker Compose (uygulama + PostgreSQL + kalıcı birim)

```bash
cp .env.example .env
# .env içinde doldur:  SECRET_KEY=...   POSTGRES_PASSWORD=...  (yalnızca harf/rakam)
#   anahtar üretmek için: python -c "import secrets; print(secrets.token_hex(32))"
docker compose up -d --build        # http://localhost:8000
docker compose exec app flask create-admin     # yönetici hesabı (parola ekranda görünmez)
docker compose down                 # kapatır; veri "pgdata" biriminde kalır
docker compose up -d                # veri yerinde
```

Başlangıçta uygulama `flask db upgrade` çalıştırır. Yayında `flask seed` çalışmaz (yalnızca `--zorla` ile).
Verileri tamamen silmek için bilerek: `docker compose down -v`.

## 3. Başka bir PostgreSQL'e bağlanmak (Render, Railway, Neon, Supabase, kendi sunucun…)

`DATABASE_URL` ortam değişkenini barındırıcının verdiği adrese ayarla (`postgres://` ve `postgresql://` biçimleri otomatik düzeltilir), ayrıca `APP_ENV=production` ve `SECRET_KEY` ver. Sonra `flask db upgrade`. Yayında `SECRET_KEY` ve `DATABASE_URL` yoksa uygulama bilerek açılmaz.

## 4. Testler

```bash
pip install -r requirements-dev.txt
pytest                                                   # SQLite
TEST_DATABASE_URL=postgresql://kullanici:parola@localhost:5432/test_db pytest   # PostgreSQL
pytest --cov=app --cov-report=term-missing               # kapsam (pytest-cov gerekir)
```

GitHub Actions (`.github/workflows/ci.yml`) her push'ta SQLite ve PostgreSQL'i birlikte çalıştırır.

| Dosya | Kapsam |
|---|---|
| `test_veritabani.py` | kısıtlar, FK davranışları, salt-ekleme günlüğü, migration zinciri, referans şema uyumu, seed, yük verisi |
| `test_kimlik.py` | kayıt, giriş/çıkış, CSRF, roller, profil |
| `test_ilan.py` | ilan akışı, durum makinesi, moderasyon, süre sonu, yönetici günlüğü |
| `test_ilan_duzenleme.py` | onay bekleyen ilanı düzenleme, görülmeyen değişikliğin onaylanamaması, durum açıklamaları |
| `test_ilan_suzgec.py` | "Bana uygun" süzgeci, süresi en yakın olanı öne alma, sayfalamayla birlikte çalışma |
| `test_kuyruk_suzgec.py` | onay kuyruğunda şehir / kan grubu süzgeci, süresi az kalan ilan uyarısı, karardan sonra süzgecin korunması |
| `test_yardim.py` | "Yardımcı olabilirim" bildirimi: yetki, yalnızca sayı gösterme, geri çekme, migration'da veri kaybı olmaması |
| `test_istatistik.py` | herkese açık istatistik sayfası: doğru toplamlar, 5'ten az kişilik grupların ve kesin sayıların gizlenmesi |
| `test_esleme_bildirim.py` | eşleştirme, aktif çağrı listesi, bildirimler, iletişim gizliliği, e-posta |
| `test_bagis_hesap.py` | bağış kaydı ve sayaç, hesap/veri silme, veri indirme |
| `test_parola.py` | parola değiştirme, deneme sınırı, `reset-password` komutu |
| `test_sifirlama.py` | e-posta ile parola yenileme: tek kullanım, süre, gizlilik, istek sınırı |
| `test_guvenlik.py` | giriş deneme sınırı, rol × sayfa yetki matrisi, XSS, SQL enjeksiyonu, CSRF, başlıklar |

Ölçüm betikleri: `scripts/performans.py` (sayfa süreleri) ve `scripts/erisilebilirlik.py` (axe-core). Sonuçlar: `docs/TEST_RAPORU.md`.

## 5. Komutlar

| Komut | Ne yapar |
|---|---|
| `flask db upgrade` | Şemayı güncel sürüme getirir (idempotent) |
| `flask db migrate -m "açıklama"` | Model değişikliğinden yeni migration üretir (elle gözden geçir) |
| `flask seed` | Örnek veri: 5 kullanıcı, 5 ilan (yalnızca boş veritabanı, yayında kapalı) |
| `flask yuk-verisi` | Performans testi için 100 kullanıcı / ~1000 kayıt (yayında kapalı) |
| `flask create-admin` | Yönetici hesabı oluşturur |
| `flask reset-password` | Parolasını unutan kullanıcıya yeni parola belirler (önce hesap sahibi olduğunu doğrula) |
| `python scripts/yedek.py al` / `yukle <dosya>` | PostgreSQL yedeği alır / boş bir veritabanına geri yükler |
| `flask expire-calls` | Süresi dolan aktif ve incelemedeki ilanları kapatır — GitHub Actions ile 15 dakikada bir; önce `docs/DEPLOY.md` 4. adımdaki ayar yapılmalı |

## 6. Klasörler

```
app/            uygulama: auth, profil, ilan, admin, bildirim, bagis, hesap blueprint'leri; models.py; zaman.py; eposta.py
migrations/     Flask-Migrate / Alembic sürümleri (tablolar, yonetici_log tetikleyicileri, giris_denemeleri)
db/             referans SQL şeması (testler modellerle ve migration'la karşılaştırır)
tests/          pytest (356 test)
scripts/        performans.py, erisilebilirlik.py, yedek.py
docs/           TEST_RAPORU.md, ekran görüntüleri
docker/         giriş betiği
```

## 7. Güvenlik özeti

Parola PBKDF2-SHA256 özeti olarak saklanır · tüm POST formlarında CSRF · oturum çerezi HttpOnly + SameSite=Lax (+ HTTPS'te Secure, HSTS) ·
30 dk hareketsizlikte oturum biter · girişte hesap varlığı sızdırılmaz · **başarısız girişlerde sınır: e-posta başına 5, IP başına 30 deneme / 15 dk (HTTP 429)** ·
açık yönlendirme engelli · rol kontrolü sunucu tarafında · CSP (satır içi betik yok) ve temel güvenlik başlıkları · dış CDN yok ·
iletişim bilgisi yalnızca ilan sahibine, yöneticiye ve eşleşen gönüllüye (ilan yayındayken) gösterilir · "Yardımcı olabilirim" diyenlerin yalnızca sayısı, yalnızca ilan sahibine gösterilir · istatistiklerde 5'ten küçük gruplar gösterilmez, kırılımlar 5'in katına yuvarlanır · hesap silmede kişisel veriler silinir, ilanlar anonimleşir.

## 8. Bilinen sınırlar

- "Parolamı unuttum" için Brevo ayarları gerekir (`docs/DEPLOY.md`, 5. adım); ayar yoksa ekran yöneticiye yönlendirir, yönetici `flask reset-password` çalıştırabilir.
- Gönderen kendi alan adınız değilse yenileme e-postaları spam klasörüne düşebilir.
- Yönetici kendi açtığı ilanı da onaylayabilir; bu işlem günlüğe yazılır.
- KVKK aydınlatma metni **taslaktır**; veri sorumlusu bilgisi hukuki danışmanlıkla doldurulmalı.
- Reverse proxy arkasında IP sınırının doğru çalışması için `GUVENILIR_PROXY_SAYISI=1` (vekil sayısı) ayarla; uygulama doğrudan internete açıksa 0 bırak, yoksa X-Forwarded-For ile sınır atlatılabilir.
- Ilan sahibinin kendi kapatma işlemleri `yonetici_log`'a yazılmaz (tablo yalnızca yönetici işlemleri içindir); yönetici işlemleri yazılır.
- E-posta bildirimi yalnızca ayrıca izin veren üyelere, arka planda gönderilir; yeniden deneme kuyruğu yoktur. SMS bildirimi yoktur (ücretli hizmet gerektirir).
- Kayıtta e-posta adresinin sahibi doğrulanmaz.
- Docker imajı bu ortamda çalıştırılamadı; `docker compose up` senin makinende denenmeli.
