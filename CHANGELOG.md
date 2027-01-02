# Değişiklik günlüğü

## 02.01.2027 · Herkese açık istatistik sayfası

- Yeni sayfa: **İstatistikler** (`/istatistikler`). Sayfanın altındaki bağlantıdan, giriş yapmadan da açılır.
- Aktif, bugüne kadar yayınlanan ve karşılanan çağrı sayısı ile kayıtlı üye sayısı; kan grubuna ve şehre göre üye ve yayınlanan ilan sayıları.
- **Gizlilik:** yalnızca toplam sayılar vardır. Kan grubu ve şehir tablolarında 5'ten az olanlar "5'ten az" yazılır, diğerleri 5'in katına aşağı yuvarlanır ("10+"). Böylece yeni katılan birinin kan grubu sayıların değişmesinden anlaşılamaz. Kan grubu ve şehir birlikte verilmez.
- KVKK metnine bu kullanım eklendi. Sayfada betik yoktur.
- Veritabanı değişikliği yok. Testler: SQLite 356 geçti · PostgreSQL 16: 355 geçti, 1 atlandı.

## 01.01.2027 (akşam) · Onay kuyruğunda süzgeç ve süre uyarısı

- Yönetici, İlan moderasyonu sayfasında ilanları **şehre ve kan grubuna göre süzebilir**; süzgeç bütün durum sekmelerinde çalışır ve onay / red sonrasında korunur.
- Onay bekleyen ilanın süresinin dolmasına **3 saatten az** kaldıysa sayfanın üstünde uyarı, ilanın yanında "Süresi az kaldı" yazısı çıkar. Uyarı, başka bir şehir seçiliyken de görünür. Her bekleyen ilanda kalan süre yazar.
- **"Süresi en yakın olan önce"** düğmesi eklendi. Varsayılan sıralama (ilk gelen önce) değişmedi.
- Listenin altında toplam ilan sayısı yazar; 100'den fazla ilan varsa yalnızca ilk 100'ün gösterildiği belirtilir.
- Veritabanı değişikliği yok. Testler: SQLite 339 geçti · PostgreSQL 16: 338 geçti, 1 atlandı.

## 01.01.2027 · "Yardımcı olabilirim" bildirimi

- Yayındaki ilanla **eşleşen** gönüllü, ilan sayfasında **"Yardımcı olabilirim"** diyebilir ve bunu **"Bildirimimi geri çek"** ile geri alabilir.
- İlan sahibi, İlanlarım ve ilan detayında **yalnızca kaç kişi olduğunu** görür; ad, telefon ve e-posta paylaşılmaz. Sayı başka üyelere ve yöneticiye gösterilmez.
- Eşleşmeyen üye, ilan sahibi ve yayında olmayan ilan için bildirim yapılamaz. Hesap silinince bildirim de silinir.
- KVKK metni ve veri dökümü ("Verilerimi indir") bu yeni kaydı içerir.
- Yeni sütun `bildirimler.yardim_tarihi` (migration `e74f3b0c9a56`; yalnızca ekler, mevcut kayıtlar değişmez). Testler: SQLite 328 geçti · PostgreSQL 16: 327 geçti, 1 atlandı.

## 31.12.2026 (akşam) · "Bana uygun" süzgeci ve süreye göre sıralama

- Aktif çağrılarda **"Bana uygun"** düğmesi: tek dokunuşla yalnızca profildeki şehir ve kan grubuyla aynı ilanlar listelenir; yeniden dokununca kapanır. Düğme kan grubunu adres satırına yazmaz. Bu bir tıbbi uygunluk değerlendirmesi değildir.
- **"Süresi en yakın olan önce"** düğmesi: en az süresi kalan ilan başa gelir. Varsayılan sıralama (en yeni önce) değişmedi.
- İki seçenek birlikte kullanılabilir; şehir / kan grubu filtresi ve sayfalar arasında geçişte korunur.
- Veritabanı değişikliği yok. Testler: SQLite 315 geçti · PostgreSQL 16: 314 geçti, 1 atlandı.

## 31.12.2026 · Bekleyen ilanı düzenleme ve durum açıklamaları

- **İlan düzenleme:** ilan sahibi, "incelemede" olan ilanını İlanlarım veya ilan detayından düzeltebilir. Yayındaki veya kapanmış ilan düzenlenemez; başkası ve yönetici ilanı düzenleyemez.
- Geçerlilik süresi ilk gönderim anından sayılmaya devam eder; düzenleyerek 72 saat sınırı aşılamaz.
- **Onay güvenliği:** yönetici ilanı incelerken metin değişirse onay ve red işlemi durur, güncel hâlini yeniden okuması istenir. Böylece görülmemiş metin yayınlanmaz.
- İlanlarım ve ilan detayında ilan sahibine her durumun ne anlama geldiği yazılır (ör. "Yönetici onayı bekliyor"); ilan formuna "İlanı gönderince ne olur?" bölümü eklendi.
- Süresi geçmiş ama henüz işaretlenmemiş ilan, sahibine "Süresi doldu" olarak görünür.
- Veritabanı değişikliği yok. Testler: SQLite 308 geçti · PostgreSQL 16: 307 geçti, 1 atlandı.

## 30.12.2026 · İlan açma düzeltmesi ve eksikler

- **İlan açma:** giriş yapan her hesap türü ilan açabilir (önceden yalnızca hasta yakını). Onay akışı değişmedi.
- Süresi dolmuş ama henüz işaretlenmemiş ilanlar 3 ilan sınırına ve mükerrer denetimine takılmaz.
- Açıklamaya telefon yazılınca T.C. kimlik uyarısı yerine doğru yönlendirme gösterilir (açıklama herkese açık olduğu için telefon kabul edilmez).
- Parola değiştirme ekranı ve `flask reset-password` komutu.
- **E-posta bildirimi:** ayrıca izin veren üyelere, eşleşen ilan onaylanınca e-posta gider (kan grubu ve telefon yazılmaz). Yeni sütun `eposta_izni` (migration `d63e2a9b8f45`).
- Yönetici hesapları da eşleşen ilanlarda bildirim alır; yönetici menüsünde ve aktif çağrılarda onay bekleyen ilan uyarısı.
- Parola kutularına göster / gizle (göz) düğmesi.
- **Parolamı unuttum:** e-postayla 30 dakika geçerli, tek kullanımlık yenileme bağlantısı (Brevo API veya SMTP). Kayıtlı olmayan e-posta belli edilmez; istek sınırı vardır.
- Parola değişince diğer cihazlardaki oturumlar kapanır (bu sürümde açık oturumlar bir kez yeniden giriş ister).
- `scripts/yedek.py`: PostgreSQL yedek alma ve boş veritabanına geri yükleme.
- Yönetici panelinden kullanılmayan bağış kutusu kaldırıldı; menü 1200 px altında katlanır.
- Docker Compose'a e-posta ayarları eklendi; erişilebilirlik taraması ve ekran görüntüleri yenilendi.
- README, dağıtım rehberi ve yol haritası güncellendi.

## Faz 3–6 (Gün 8–21)

### Faz 3 · İlan akışı ve yönetici onayı
- İlan oluşturma (talep sahibi; onay kutusu, TC kimlik benzeri 11 haneli sayı reddi, en çok 3 açık ilan, tekrar ilan denetimi), ilanlarım, ilan detayı.
- Durum makinesi: `incelemede → aktif/reddedildi/iptal/suresi_doldu`, `aktif → karsilandi/iptal/suresi_doldu`; geçişler tek atomik `UPDATE … WHERE durum=eski` ile (aynı anda iki işlem çakışmaz).
- Yönetici: onay kuyruğu (K1–K5 kontrol listesiyle), onayla/reddet (gerekçe ≥ 5 karakter), işlem günlüğü (filtre + sayfalama). Onay, red ve yönetici iptali `yonetici_log`'a yazılır.
- `flask expire-calls` (süresi dolan aktif **ve** incelemedeki ilanlar); `sure-sonu` takma adı korunur.

### Faz 4 · Eşleştirme ve bildirimler
- Onayda aynı şehir + aynı kan grubu (birebir; evrensel verici varsayımı yok) + bildirim izni açık gönüllülere uygulama içi bildirim; yinelenen bildirim yok (UNIQUE + `NOT IN`).
- Aktif çağrılar listesi (şehir/kan grubu filtresi, 20'şer sayfalama, kalan süre), okunmamış rozeti, bildirimler sayfası.
- İletişim bilgisi yalnızca ilan sahibi, yönetici ve eşleşen gönüllüye, ilan yayındayken gösterilir.
- İsteğe bağlı e-posta bildirimi (`EPOSTA_BILDIRIM`, varsayılan kapalı; telefon numarası içermez; hata uygulamayı düşürmez).

### Faz 5 · Bağış kaydı, veri hakları, demo verisi
- Bağış ekle/sil (gelecek tarih ve 1950 öncesi reddedilir; yalnızca sahibi görür/siler), son bağıştan geçen gün sayacı. **Tıbbi uygunluk ifadesi yoktur**; "kan merkezi belirler" notu vardır.
- Hesap silme: parola doğrulama → 5 dk içinde yazılı onay ("SIL"). Bağış ve bildirimler silinir; ilanlar anonimleşir (iletişim `[silindi]`, açıklama boş, sahibi boş), açık ilanlar iptal edilir. Yönetici hesabı bu ekrandan silinemez.
- `/hesap/veri-indir`: kendi verilerinin JSON dökümü (parola özeti yok).
- `flask seed`: 5 kullanıcı, 5 ilan (her durumdan örnek).

### Faz 6 · Sertleştirme ve ölçüm
- **Giriş deneme sınırı:** e-posta başına 5, IP başına 30 başarısız deneme / 15 dk → HTTP 429 + `Retry-After`; hesap silme parola ekranına da uygulanır. Yeni tablo `giris_denemeleri` (migration `b52d1f8a7c34`); e-posta SHA-256 özeti olarak tutulur. Ters vekil için `GUVENILIR_PROXY_SAYISI`.
- Yetki sıralaması düzeltmesi: yetkisiz kullanıcı ilan kapatmada artık girdi doğrulanmadan 403 alır.
- Başlıklar: Permissions-Policy, HTTPS'te HSTS.
- Erişilebilirlik: renk kontrastı düzeltmeleri, bilgi şeridi `<aside>`; axe taramasında 0 ihlal.
- `flask yuk-verisi`, `scripts/performans.py`, `scripts/erisilebilirlik.py`, `docs/TEST_RAPORU.md`.
- Test altyapısı: PostgreSQL bağlantı sızıntısı giderildi (`engine.dispose()`).

### Testler
- SQLite 248 geçti · PostgreSQL 16: 247 geçti, 1 atlandı · kapsam %98 · `pip-audit` temiz.

### Rapora not
- §6 F-03…F-10, UC-03…UC-11; §12 test planı sonuçları (`docs/TEST_RAPORU.md`); güvenlik ve KVKK bölümü.

### Açık kalanlar
- **Docker** imajı/compose bu ortamda denenemedi; Gate 1/7 için senin makinende denenmeli.
- `flask expire-calls` zamanlanmalı (Faz 7: cron / barındırıcının zamanlanmış görevi). Zamanlanana kadar süresi dolan ilanlar listelerde zaten görünmez (sorgular süreyi kontrol eder) ama durumu `aktif` kalır.
- İlan sahibinin kendi kapatmaları `yonetici_log`'a yazılmaz (`yonetici_id` zorunlu).
- E-posta bildirimi eşzamanlı; çok alıcıda arka plan kuyruğu gerekir.
- KVKK aydınlatma metni taslak; veri sorumlusu bilgisi ve hukuki gözden geçirme gerekir.
- Faz 7 (canlıya alma, kullanıcı denemesi) ve Faz 8 (rapor) senin hesaplarını ve gerçek kullanıcıları gerektirir.

## Faz 1 + Faz 2 (Gün 1–7)

### Faz 1 · Temel kurulum ve veri katmanı
- Flask uygulama fabrikası, ortam tabanlı yapılandırma (`APP_ENV`, `SECRET_KEY`, `DATABASE_URL`); yayında eksik gizli değer varsa açılmaz.
- 5 SQLAlchemy modeli, `kandostum_schema.sql` ile birebir (CHECK, UNIQUE, indeks, FK silme davranışları). SQLite'ta `PRAGMA foreign_keys=ON` her bağlantıda açılır.
- Flask-Migrate: ilk şema + `yonetici_log` salt-ekleme tetikleyicileri (SQLite ve PostgreSQL için ayrı sözdizimi).
  Tek istisna: ilan silinince FK kuralı `hedef_cagri_id`'yi boşaltabilir.
- `flask seed`, `flask create-admin`, `flask sure-sonu`.
- Veritabanından bağımsız servisler: eşleştirme (`INSERT OR IGNORE` yerine her iki veritabanında çalışan `INSERT … SELECT … NOT IN`), süre sonu, günlük yazma.
- Dockerfile, `docker-compose.yml` (uygulama + PostgreSQL + `pgdata` birimi), giriş betiği, `/saglik` ucu.
- GitHub Actions: SQLite + PostgreSQL matrisi.

### Faz 2 · Kimlik, roller ve arayüz iskeleti
- Kayıt (KVKK onayı zorunlu, e-posta normalizasyonu, parola kuralı, rol seçimi yalnızca gönüllü/talep sahibi), giriş/çıkış, `login_required`, `role_required`, CSRF, 30 dk oturum zaman aşımı.
- Profil güncelleme, gönüllü paneli (eşleşen çağrılar, son bağıştan geçen gün), yönetici paneli iskeleti, ana sayfa KPI kartları (gerçek veriden).
- Bootstrap 5 (yerel kopya) tek şablon, 403/404/500/400 sayfaları, KVKK aydınlatma metni taslağı.
- 360 px ve 1920 px'te yatay kaydırma yok (tarayıcıyla denendi).

### Testler
- 59 test SQLite'ta, 58 test + 1 atlanan (SQLite'a özgü şema karşılaştırması) PostgreSQL 16'da yeşil.

### Rapora not
- §10: 5 tablo + `yonetici_log` tetikleyicisi, SQLite → PostgreSQL taşınabilirliği, FK davranışları.
- §11: SQLAlchemy, Flask-Migrate, Docker Compose, PostgreSQL.
- §6 F-01, F-02; §7 rol uygulaması; §9 gerçek ekranlar.

### Açık kalanlar
- Docker imajı ve `docker compose up` bu ortamda çalıştırılamadı (Docker servisi yok); yapılandırma `docker compose config` ile doğrulandı. PostgreSQL + gunicorn + yeniden başlatma denemesi elle yapıldı. **Gate 1 için senin ortamında denenmeli.**
- Mockup'taki "Ort. inceleme süresi" kartı yerine "Karşılanan çağrı" kartı kondu (inceleme süresi Faz 3 verisi gerektirir).
- Mockup'taki "Aktif İlanlar" menüsü Faz 3'te eklenecek; "Yeni bağış kaydet / geçmiş" düğmeleri Faz 5'te etkinleşecek.
- Giriş deneme sınırı (Faz 6), hesap silme (Faz 5), e-posta bildirimi (Faz 4, kesinti listesinde).
- KVKK metni taslak; veri sorumlusu iletişim adresi doldurulmalı.
