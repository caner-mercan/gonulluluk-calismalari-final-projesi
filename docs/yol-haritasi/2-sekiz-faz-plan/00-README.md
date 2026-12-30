# KanDostum · Geliştirme Roadmap'i

Projeyi geliştirmek için hazırlanmış, **8 fazlı**, 28 günlük plan. Her faz bir çalışma oturumudur. Plan, rapor v4.0'ın §12 takvimine bağlıdır ve **kalıcı veri + her ortamda çalışma** şartını baştan içerir.

**Proje ekibi:** Soykan Gülelçin, Caner Mercan

**Başlangıç tarihi (Gün 1):** `____ / ____ / 2026` ← doldur.

## 1. Teknik hedef: kalıcı ve her ortamda çalışan sistem

| Konu | Karar |
|---|---|
| Uygulama | Flask + Bootstrap 5, gunicorn ile yayında |
| Veritabanı | SQLAlchemy; geliştirmede **SQLite**, yayında **PostgreSQL** (`DATABASE_URL` ile seçilir). Şema Flask-Migrate ile sürümlenir |
| Çalıştırma | `docker compose up` ile her bilgisayarda aynı ortam (uygulama + PostgreSQL + kalıcı volume) |
| Kalıcılık | Yayında yönetilen PostgreSQL; yeniden başlatmada veri kaybı yok; yedek (`pg_dump`) ve geri yükleme betiği |
| Test | pytest; her test iki veritabanında koşar (GitHub Actions) |

## 2. Nasıl çalışacağız (oturum döngüsü)

1. **Her faz yeni bir sohbet açarak** başlar. İlk mesajda ilgili faz dosyasındaki *hazır başlangıç promptu*, son zip ve (varsa) hata listesi eklenir. Uzun sohbetlerde bağlam dolar, bu yüzden önceki sohbetin hatırlanmasına güvenme.
2. Önce `pytest` çalıştırılıp durum raporlanır, sonra görevler yapılır ve her görevin bitti tanımı testle kanıtlanır.
3. **Her oturum sonunda** güncel zip ve `CHANGELOG.md` alınır. Sen zip'i indirirsin ve GitHub'a push edersin.
4. Bu oturumda GitHub deposuna yazma erişimi yok. Push'u sen yapmalısın; yapılandırma sorununu ayrıca çözebilirsin.
5. Oturum ortamındaki dosyalar kalıcı değildir (en fazla yaklaşık 30 gün, garanti yok). **Zip tek gerçek yedektir.**
6. Hesap açma, parola, anahtar ve ödeme bilgisi **sana aittir**; sohbete yazılmaz.
7. Oturum ortamının ağ erişimi sınırlıdır: canlı yayın, deploy ve GitHub işlemleri senin ortamında yapılır.

## 3. Faz özeti

| Faz | Konu | Gün | Hafta | Kapı |
|---|---|---|---|---|
| 1 | Temel Kurulum ve Veri Katmanı | 1–3 | 1 | Gate 1 (Gün 3): iki ortamda çalışan, kalıcı iskelet |
| 2 | Kimlik, Roller ve Arayüz İskeleti | 4–7 | 1 | Gate 2 (Gün 7): Hafta 1 demosu |
| 3 | İlan Yaşam Döngüsü ve Moderasyon | 8–11 | 2 | Gate 3 (Gün 11): onay akışı çalışıyor mu? |
| 4 | Eşleştirme ve Bildirimler | 11–14 | 2 | Gate 4 (Gün 14): Hafta 2 demosu |
| 5 | Bağış Takibi, Veri Hakları ve Arayüz Cilası | 15–18 | 3 | Gate 5 (Gün 18): tüm işlevler tamam mı? |
| 6 | Güvenlik, Performans ve Otomatik Test | 18–21 | 3 | Gate 6 (Gün 21): ölçütler karşılandı mı? |
| 7 | Yayına Alma, Kalıcılık ve Kullanıcı Testi | 22–24 | 4 | Gate 7 (Gün 24): canlıda çalışıyor ve kalıcı mı? |
| 8 | Rapor, Sunum ve Teslim | 24–28 | 4 | Teslim (Gün 28) |

> Fazlar Gün 11, 18 ve 24'te kısmen örtüşür; bu günlerde ilk fazın son görevi ile sonrakinin ilk görevi aynı gün yapılır.

## 4. Hafta hafta bakış

| Hafta | Günler | Fazlar | Haftanın çıktısı |
|---|---|---|---|
| 1 | 1–7 | Faz 1, 2 | İki ortamda çalışan kalıcı iskelet, kayıt ve giriş |
| 2 | 8–14 | Faz 3, 4 | İlan onayı ve eşleştirme: çekirdek akış çalışıyor |
| 3 | 15–21 | Faz 5, 6 | Tüm işlevler, güvenlik ve performans ölçümleri |
| 4 | 22–28 | Faz 7, 8 | Canlı ve kalıcı sistem, kullanıcı testi, final rapor ve sunum |

## 5. Soykan ve Caner'in işleri

| Görev | Kim | Ne zaman | Süre |
|---|---|---|---|
| B1-01 Ortamı hazırla: Python 3.11+, Git, Docker Desktop, GitHub deposuna yaz… | Soykan | Gün 1 | 20 dk |
| B1-08 Zip'i indir, kendi bilgisayarında çalıştır, GitHub'a push et, Actions … | Soykan | Gün 3 | 30–45 dk |
| B2-02 Mockup ekranlarını gözden geçir: renk, metin, eksik 4 ekran için istek… | Caner | Gün 4 | 60 dk |
| B2-07 Kendin dene: kayıt → giriş → profil; telefondan da aç. Caner ile birli… | Soykan | Gün 7 | 45 dk |
| B3-07 Moderasyon kontrol listesi (K1–K5) son hali; 5–6 test ilanı aç, onayla… | Soykan | Gün 11 | 30 dk |
| B4-06 Caner ile demo: iki gönüllü (biri eşleşen, biri eşleşmeyen), bir talep… | Soykan | Gün 14 | 45 dk |
| B5-05 Arayüz ve Türkçe metin gözden geçirmesi (yazım, ton, tıbbi uyarı metin… | Caner | Gün 17 | 60 dk |
| B6-06 Test raporunu oku; açık risk var mı karar ver | Soykan | Gün 21 | 30 dk |
| B7-01 Barındırma ve yönetilen PostgreSQL hesabını kendin aç (ör. Render / Ra… | Soykan | Gün 22 | 45 dk |
| B7-03 Dağıt: veritabanı adresini ortam değişkenine ekle, `flask db upgrade`,… | Soykan | Gün 22 | 60 dk |
| B7-04 Kalıcılık kanıtı: uygulamayı yeniden başlat, veriler duruyor mu; yedek… | Soykan | Gün 23 | 45 dk |
| B7-05 5 kişilik görev tabanlı kullanılabilirlik testi … | Caner | Gün 23 | 2–3 saat |
| B7-06 Test bulgularına göre düzeltme turu; §16 ölçümleri | Caner | Gün 24 | — |
| B8-01 Rapor §5, §6, §8, §10, §11 güncelleme | Soykan | Gün 24–25 | — |
| B8-02 §9 ekran görüntüleri, §12 Gantt, §16 ölçüm sonuçları | Caner | Gün 25 | — |
| B8-03 §13 maliyet, §14 risk, §15, §17–19, içindekiler | Soykan | Gün 26 | — |
| B8-04 ~10 slaytlık sunum ve 5 dakikalık demo senaryosu | Caner | Gün 26 | — |
| B8-05 Caner ile iki tur sunum provası; demo ekran kaydını al | Soykan | Gün 27 | 90 dk |
| B8-06 Son README, kılavuz, lisans, teslim paketi ve kontrol listesi | Caner | Gün 27 | — |
| B8-07 GitHub'a son push, v1.0 etiketi, rapor PDF'i ve teslim | Soykan | Gün 28 | 45 dk |

Toplam: Soykan ve Caner'in işleri kısa ve belirli, ama **kullanıcı testi (B7-05)** ve **dağıtım (B7-01…B7-04)** gerçek vakit alır; takvimde buna yer bırak.

### Faz kontrolü ve sunumda anlatım

Bu tablo kodu kimin yazdığını değil, fazı kimin kontrol edip sunumda anlatacağını gösterir.

| Faz | Konu | Kontrol ve anlatım |
|---|---|---|
| 1 | Temel kurulum ve veri katmanı | Soykan |
| 2 | Kimlik, roller ve arayüz | Caner |
| 3 | İlan ve moderasyon | Soykan |
| 4 | Eşleştirme ve bildirimler | Caner |
| 5 | Bağış takibi ve veri hakları | Caner |
| 6 | Güvenlik, performans ve test | Soykan |
| 7 | Yayın ve kullanıcı testi | Ortak: yayın Soykan, kullanıcı testi Caner |
| 8 | Rapor, sunum ve teslim | Ortak: görev dağılımı yukarıdaki tabloda |

### Durum (30.12.2026)

Kod, test veya raporla doğrulanabilen görevler faz dosyalarında işaretlendi. Kişilerin elle yaptığı işler (B1-01, B1-08, B2-02, B2-07, B3-07, B4-06, B5-05, B6-06, B7-01, B7-03…B7-06, B8-*) ve `docker compose` denemesi (B1-07) **bilerek boş bırakıldı**; yapan kişi işaretler. Site yayındadır: https://kandostum.onrender.com

> Raporda ve sunumda yalnızca bu 8 fazlı planın numaraları kullanılır; `1-yedi-faz-plan` ilk taslaktır.

## 6. Kesinti listesi (zaman yetmezse, bu sırayla)

1. E-posta bildirimi (B4-04) ve giriş deneme sınırı.
2. Otomatik erişilebilirlik denetimini elle kontrole indir (B6-04).
3. GitHub Actions'ta PostgreSQL matrisi yerine yalnızca Docker'da PostgreSQL testi.
4. Yedek geri yükleme denemesini tek seferlik yap.

**Asla kesilmeyecekler:** KVKK onayı, yönetici onayı, tıbbi uyarılar, RBAC, parola hash'i, hesap silme, veri kalıcılığı kanıtı ve yedek.

## 7. Rapor bölümü → faz eşlemesi

| Rapor bölümü | Güncellenir | Final |
|---|---|---|
| §1–4 Tanıtım, problem, gerekçe, paydaşlar | Faz 8 | Faz 8 |
| §5 Kapsam | Faz 5 | Faz 8 |
| §6 Gereksinimler | Faz 2–5 | Faz 8 |
| §7 Rol matrisi | Faz 2, 6 | Faz 8 |
| §8 Use Case | Faz 3–5 | Faz 8 |
| §9 Arayüz | Faz 2, 5 | Faz 8 (gerçek ekranlar) |
| §10 Veritabanı | Faz 1 | Faz 8 |
| §11 Teknoloji yığını | Faz 1, 7 | Faz 8 |
| §12 Plan / Gantt | Her faz notu | Faz 8 (planlanan–gerçekleşen) |
| §13 Maliyet | Faz 7 | Faz 8 |
| §14 Risk | Faz 3–7 | Faz 8 |
| §15 KVKK | Faz 2, 5 | Faz 8 |
| §16 Başarı ölçütleri | Faz 6, 7 | Faz 8 |
| §17–19 | Faz 8 | Faz 8 |

## 8. Risk → faz eşlemesi (rapor §14)

| Risk | Önlem nerede devreye girer |
|---|---|
| R-01 Asılsız ilan | Faz 3 (onay kuyruğu, K1–K5) |
| R-02 Hatalı kan grubu beyanı | Faz 2 (beyandır notu), Faz 4 (bildirim metni) |
| R-03 Güncel olmayan ilan | Faz 3 (TTL, 'karşılandı') |
| R-04 Veri ihlali | Faz 2 (hash, CSRF), Faz 5 (silme), Faz 6 (güvenlik testleri) |
| R-05 Gönüllü azlığı | Faz 7 (test gönüllüleri), Faz 8 (gelecek yol haritası) |
| Yeni: Veri kaybı / ücretsiz katman | Faz 1 (Docker volume), Faz 7 (yedek, geri yükleme) |

## 9. Girdi dosyaları

- `KanDostum_Sprint1_Teslim_Dosyasi.docx`: gereksinimler, use case, ER, mockup
- `kandostum_schema.sql`: doğrulanmış şema, eşleştirme ve süre sonu sorguları
- `KanDostum_Proje_Raporu_Akademik_v4`: rapor v4.0 (Faz 8'de güncellenir)
