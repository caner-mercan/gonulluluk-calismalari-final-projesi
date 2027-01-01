# KanDostum — Test Raporu (Faz 6)

Tarih: 17.12.2026 · Sürüm: Faz 3–6 çıktısı · Ortam: Python 3.13, Flask 3.1, SQLite ve PostgreSQL 16

## 1. Özet

| Başlık | Sonuç | Hedef |
|---|---|---|
| Otomatik test (SQLite) | **248 geçti** | ≥ 90 |
| Otomatik test (PostgreSQL 16) | **247 geçti, 1 atlandı** (SQLite'a özgü şema karşılaştırması) | ≥ 90 |
| Kod kapsamı (`pytest --cov=app`) | **%98** (1134 satırın 26'sı kapsanmadı) | — |
| Yetki matrisi | 19 sayfa × 5 rol + ilan kapat/onay/red + bağış silme: hepsi beklenen kodu verdi | hatasız |
| Performans (100 kullanıcı, ~1000 kayıt) | En yavaş sayfa ortalaması: SQLite **6,3 ms**, PostgreSQL **7,9 ms** | < 3 sn |
| Erişilebilirlik (axe-core, WCAG 2.1 A/AA + en iyi uygulamalar) | 15 sayfa × 2 görünüm (360 px, 1280 px): **0 ihlal**, yatay kaydırma yok | 0 kritik |
| Bağımlılık taraması (`pip-audit -r requirements.txt`) | **Bilinen açık yok** | 0 |

## 2. Test dosyaları

| Dosya | Test sayısı |
|---|---|
| test_veritabani.py | 27 |
| test_kimlik.py | 34 |
| test_ilan.py | 75 |
| test_esleme_bildirim.py | 25 |
| test_bagis_hesap.py | 24 |
| test_guvenlik.py | 63 |

## 3. Güvenlik denetimi

| Kontrol | Nasıl doğrulandı | Sonuç |
|---|---|---|
| Kaba kuvvet | 5 hatalı denemeden sonra doğru parola bile 429; olmayan hesapta aynı davranış; başarılı girişte sayaç sıfırlanır; 15 dk sonra kilit açılır; IP sınırı; hesap silme parola ekranı da sınırlı | Geçti |
| Sınır tablosu gizliliği | `giris_denemeleri` e-postayı/parolayı düz saklamaz (SHA-256 özeti + IP) | Geçti |
| Yetki | Her sayfa × anonim/gönüllü/talep sahibi (sahip ve başka)/yönetici; yetkisiz POST'lar 403 ve veri değişmez; yetki kontrolü girdi doğrulamasından önce | Geçti (1 sıralama düzeltmesi yapıldı) |
| XSS | İlan alanları, profil adı, bağış alanları, filtre parametreleri HTML-kaçışlı; CSP'de satır içi betik yok | Geçti |
| SQL enjeksiyonu | Giriş, filtre, URL ve form alanlarında klasik yükler; tablolar sağlam, veri düz metin olarak saklanır | Geçti |
| CSRF | 9 POST ucu belirteçsiz 400; sahte belirteç 400 | Geçti |
| Başlıklar / çerez | CSP, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy; üretimde HSTS ve Secure çerez; HttpOnly, SameSite=Lax | Geçti |
| Gizli bilgi | Parola özeti hiçbir sayfada/veri dökümünde yok; hata sayfaları iç ayrıntı sızdırmaz; yayında zayıf `SECRET_KEY` ile uygulama açılmaz | Geçti |
| Gizlilik | İletişim bilgisi yalnızca sahibine/yöneticiye/eşleşen gönüllüye (ilan yayındayken); hesap silmede ilan anonimleşir | Geçti |

## 4. Performans (Flask test istemcisi, ağ gecikmesi hariç; 30 tekrar)

Veri: `flask yuk-verisi` — 101 kullanıcı, 350 ilan, 250 bağış, 400 bildirim.

| Sayfa | SQLite ort. (ms) | PostgreSQL ort. (ms) |
|---|---|---|
| Ana sayfa | 1,6 | 3,5 |
| Aktif çağrılar | 3,4 | 5,1 |
| Aktif çağrılar (3. sayfa) | 2,9 | 4,2 |
| Filtreli liste | 2,8 | 3,8 |
| İlan detay | 2,2 | 3,1 |
| Bildirimler | 2,4 | 3,5 |
| Bağışlarım | 2,5 | 3,3 |
| Panelim | 2,5 | 3,7 |
| İlanlarım | 2,8 | 4,0 |
| Yönetici paneli | 2,0 | 3,5 |
| Onay kuyruğu | 6,3 | 7,9 |
| İşlem günlüğü | 2,4 | 4,1 |

Sorgu planları (SQLite `EXPLAIN QUERY PLAN`): aktif ilan listesi `idx_cagri_sure`, gönüllü eşleştirme `idx_kullanici_eslestirme`,
bağış geçmişi `idx_bagis_kullanici`, giriş sayımı `idx_giris_anahtar_zaman` indeksini kullanıyor.

**Sınır:** Bu ölçüm uygulama + veritabanı süresidir. Canlı ortamda ağ gecikmesi ve ücretsiz barındırıcının soğuk başlatması eklenir; Faz 7'de canlı adreste yeniden ölçülmeli.

## 5. Erişilebilirlik

axe-core ilk taramada her sayfada renk kontrastı (bağlantı rengi, ikincil metin, menüdeki kullanıcı adı) ve "bilgi şeridi landmark dışında" bulgusu verdi.
Düzeltildi: bağlantı rengi `#0a58ca`, ikincil metin `#55627a`, menü adı `#d3dbe6`, şerit `<aside>`. Yeniden taramada 0 ihlal.
Ekran görüntüleri: `docs/ekran/`. Not: axe otomatik denetim kuralların bir kısmını yakalar; ekran okuyucuyla elle deneme **yapılmadı**.

## 6. Güncelleme (30.12.2026)

İlan açma yetkisi, süresi dolan ilan sınırı, parola değiştirme ve yedek betiği eklendikten sonra: SQLite **259 geçti**, PostgreSQL 16 **258 geçti, 1 atlandı**.
E-posta ile parola yenileme eklendikten sonra: SQLite **268 geçti**, PostgreSQL 16 **267 geçti, 1 atlandı** (e-posta servisi testte sahte sunucuyla denendi).
`scripts/yedek.py` ile PostgreSQL 16'da yedek alındı ve boş veritabanına geri yüklendi (örnek veri; canlı veritabanında henüz denenmedi).
Erişilebilirlik taraması yeni sayfalarla yinelendi: 17 sayfa × 2 görünüm (axe-core 4.14.1), **0 ihlal**. Ekran görüntüleri yenilendi.
Yukarıdaki performans ölçümleri 17.12.2026 sürümüne aittir.

### 31.12.2026

Bekleyen ilanı düzenleme ve durum açıklamaları eklendikten sonra: SQLite **308 geçti**, PostgreSQL 16 **307 geçti, 1 atlandı**.
Değişen ekranlar (ilan formu, düzenleme, İlanlarım, ilan detayı, onay kuyruğu) 360, 768 ve 1280 px'te tarandı (axe-core 4.14.1): **0 ihlal**, yatay kaydırma yok.

"Bana uygun" süzgeci ve süreye göre sıralama eklendikten sonra (akşam): SQLite **315 geçti**, PostgreSQL 16 **314 geçti, 1 atlandı**.
Aktif çağrılar sayfası 5 ayrı seçenekle 360, 768 ve 1280 px'te tarandı (axe-core 4.14.1): **0 ihlal**, yatay kaydırma yok.

### 01.01.2027

"Yardımcı olabilirim" bildirimi eklendikten sonra: SQLite **328 geçti**, PostgreSQL 16 **327 geçti, 1 atlandı**. Yeni migration dolu veritabanında iki yönde denendi; kayıt kaybı yok.
İlan detayı (gönüllü ve ilan sahibi), İlanlarım ve KVKK sayfaları 360, 768 ve 1280 px'te tarandı (axe-core 4.14.1): **0 ihlal**, yatay kaydırma yok.

Onay kuyruğuna süzgeç ve süre uyarısı eklendikten sonra (akşam): SQLite **339 geçti**, PostgreSQL 16 **338 geçti, 1 atlandı**.
Onay kuyruğu 4 ayrı seçenekle 360, 768 ve 1280 px'te tarandı (axe-core 4.14.1): **0 ihlal**, yatay kaydırma yok.

## 7. Doğrulanamayanlar

- Docker imajı ve `docker compose up` (bu ortamda Docker servisi yok).
- Gerçek kullanıcılarla kullanılabilirlik denemesi (Faz 7).
- Canlı ortam performansı, gerçek SMTP sunucusu (testte sahte SMTP sunucusu kullanıldı).
- Ekran okuyucu ve gerçek mobil cihaz denemesi.
