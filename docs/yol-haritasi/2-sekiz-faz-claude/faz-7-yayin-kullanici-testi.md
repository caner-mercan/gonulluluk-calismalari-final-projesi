# Faz 7 · Yayına Alma, Kalıcılık ve Kullanıcı Testi

> **Süre:** Gün 22–24 · **Kapı:** Gate 7 (Gün 24): canlıda çalışıyor ve kalıcı mı?

## Hedef

Uygulamayı gerçek bir ortama alıp **veri kalıcılığını kanıtlamak** ve 5 kişilik kullanılabilirlik testini yapmak.

## Bu oturuma neyle başlarsın

- Faz 6 zip'i

**Hazır başlangıç promptu** (yeni sohbette yapıştır, dosyaları ekle):

> KanDostum projesi Faz 7. Ekteki zip'ten devam et; önce `pytest`. Üretim ayarlarını (gunicorn, ortam değişkenleri, sağlık kontrolü, yedek betiği) hazırla ve seçtiğim barındırma servisi için dağıtım dosyalarını yaz. Parola veya ödeme bilgisi isteme; hesapları ben açacağım.

## Görevler (haftalara ve günlere göre)

Sorumlu: **Claude** kodu ve belgeyi üretir ve test eder; **Soykan** ve **Caner** gerçek dünyada yapılması gereken işleri üstlenir. Kutuları bitirdikçe işaretle.

### Hafta 4 (Gün 22–28)

- [ ] **B7-01** · Gün 22 · **Soykan** · ~45 dk — Barındırma ve yönetilen PostgreSQL hesabını kendin aç (ör. Render / Railway + Neon / Supabase); ücretsiz katman koşullarını güncel olarak kontrol et
  - **Bitti tanımı:** Hesap hazır, veritabanı adresi elinde
  - Parola, ödeme ve anahtar bilgilerini Claude'a yazma
- [ ] **B7-02** · Gün 22 · **Claude** — Üretim ayarları: gunicorn, ortam değişkenleri listesi, sağlık kontrolü, dağıtım dosyaları, `flask create-admin` komutu, zamanlanmış `expire-calls`, yedek betiği (pg_dump)
  - **Bitti tanımı:** Dağıtım adımları README'de adım adım
- [ ] **B7-03** · Gün 22–23 · **Soykan** · ~60 dk — Dağıt: veritabanı adresini ortam değişkenine ekle, `flask db upgrade`, ilk yöneticiyi oluştur
  - **Bitti tanımı:** Uygulama herkese açık adreste açılıyor
- [ ] **B7-04** · Gün 23 · **Soykan** · ~45 dk — Kalıcılık kanıtı: uygulamayı yeniden başlat, veriler duruyor mu; yedekten geri yükleme dene (Claude'un betiğiyle)
  - **Bitti tanımı:** Yeniden başlatma sonrası ilanlar ve kullanıcılar yerinde; geri yükleme çalışıyor
- [ ] **B7-05** · Gün 23–24 · **Caner** · ~2–3 saat — 5 kişilik görev tabanlı kullanılabilirlik testi (görev formunu Claude hazırlar): kayıt, ilan aç, çağrı bul, bağış kaydet, ilanı kapat
  - **Bitti tanımı:** Yardımsız tamamlama ≥ %80 (4/5); notlar kayıtlı
- [ ] **B7-06** · Gün 24 · **Claude** — Test bulgularına göre düzeltme turu; §16 ölçüm betiği (test gönüllü sayısı, moderasyon süresi, eşleşme, bildirim, süre sonu)
  - **Bitti tanımı:** Her metrik için ölçülmüş değer

## Bu fazın çıktısı

Dağıtım dosyaları, yedek / geri yükleme betikleri, canlı adres, kullanılabilirlik test sonuçları, §16 ölçümleri

## Senin doğrulaman (kendi bilgisayarında)

- [ ] Canlı adreste kayıt ol, ilan aç; servisi yeniden başlat; verinin durduğunu kontrol et
- [ ] Yedek al, bir test veritabanına geri yükle

## Faz çıkış kriterleri

- [ ] Canlıda uygulama çalışıyor, yeniden başlatmada veri kalıyor
- [ ] Yedekten geri yükleme çalışıyor
- [ ] Kullanılabilirlik ≥ %80

## Risk ve önlem

Ücretsiz katmanlar süre ya da etkinlik kuralıyla veriyi dondurabilir veya silebilir; sunumdan önce koşulları kontrol et ve her zaman yedek al.

## Rapora yansıması

§13 (barındırma maliyeti), §16 (ölçümler), §17 güncellenir.

## Oturum sonu

Claude'dan şunları iste: projenin **güncel zip'i**, `CHANGELOG.md`'ye bu fazın eklenmesi ve açık kalan maddelerin listesi. Zip'i indirip GitHub'a push et.

---
Roadmap özeti: 00-README · Sonraki: Faz 8
