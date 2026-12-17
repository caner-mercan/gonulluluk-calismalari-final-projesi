# Faz 3 · Altyapı, Kimlik Doğrulama ve Ön Yüz Şablonları

> **Süre:** Gün 8–14 · **Rapor bölümleri:** §6 (F-01, F-02), §7, §10, §11, §15 (rıza)

| | |
|---|---|
| **Girdi** | Dondurulmuş tasarım (Faz 2) |
| **Çıktı** | Çalışan uygulama iskeleti; kayıt → giriş → profil akışı; ilk otomatik testler |
| **Kapı (gate)** | Gate 3a (Gün 14): çalışan kimlik modülü demosu |

## Hedef

Çalışan Flask sunucusu, SQLite veritabanı, **güvenli kayıt / giriş / profil** modülü ve duyarlı arayüz iskeleti.

## Görevler (haftalara ve günlere göre)

Sorumlu "Ortak" olan görevde süre **kişi başına** yazılmıştır. Kutuları görev bitince işaretle.

### Hafta 2 (Gün 8–14) — bu fazdaki yük: Soykan 21 sa · Caner 19,5 sa

- [ ] **F3-01** · Gün 8–9 · **Soykan** · 3 sa — Flask iskeleti: app factory, blueprint'ler, config, hata işleyicileri
  - **Bitti tanımı:** `flask run` ile açılıyor; boş blueprint'ler kayıtlı
  - **Bağımlılık:** Gate 2
- [ ] **F3-02** · Gün 8–10 · **Soykan** · 3 sa — SQLite katmanı: get_db, PRAGMA foreign_keys=ON, `init-db` komutu ve seed
  - **Bitti tanımı:** Tek komutla temiz veritabanı + seed; yabancı anahtar kontrolü açık
  - **Bağımlılık:** F3-01
  - Her bağlantıda PRAGMA foreign_keys = ON
  - Seed'deki parolalar hash'li, düz metin yok
- [ ] **F3-03** · Gün 8–10 · **Caner** · 4 sa — base.html, gezinme, flash mesajları, 403 / 404 sayfaları (Bootstrap 5)
  - **Bitti tanımı:** Tüm sayfalar tek yerleşimi kullanıyor; 360 px'te taşma yok
  - **Bağımlılık:** F2-04
- [ ] **F3-04** · Gün 9–10 · **Caner** · 3 sa — Ana sayfa şablonu (Ekran 1) ve KPI kartları için yer tutucular
  - **Bitti tanımı:** Ekran 1 mockup ile uyumlu; KPI'lar sonradan dinamik bağlanacak
  - **Bağımlılık:** F3-03
- [ ] **F3-05** · Gün 11–12 · **Soykan** · 4 sa — Kayıt (UC-01): doğrulama, e-posta normalizasyonu, PBKDF2 hash, KVKK onayı ve kvkk_onay_tarihi
  - **Bitti tanımı:** KVKK onayı olmadan kayıt olmuyor; aynı e-posta ikinci kez kaydedilmiyor
  - **Bağımlılık:** F3-02
  - Zorunlu KVKK onayı ile isteğe bağlı bildirim izni ayrı alan
  - Hata mesajı alan altında, metin olarak
- [ ] **F3-06** · Gün 11–12 · **Caner** · 5 sa — Kayıt ve giriş şablonları (Ekran 2): kan grubu kapsül seçici, istemci tarafı doğrulama
  - **Bitti tanımı:** 8 kan grubu tek dokunuşla seçiliyor; klavye ile gezinilebiliyor
  - **Bağımlılık:** F3-03
- [ ] **F3-07** · Gün 12 · **Soykan** · 3 sa — Giriş / çıkış (UC-02), oturum, `login_required` ve `role_required` dekoratörleri
  - **Bitti tanımı:** Hatalı girişte genel mesaj; yetkisiz erişim 403 / 302
  - **Bağımlılık:** F3-05
- [ ] **F3-08** · Gün 13–14 · **Soykan** · 2,5 sa — Profil güncelleme (UC-03): şehir, kan grubu, telefon, bildirim izni
  - **Bitti tanımı:** Değişiklik veritabanına yazılıyor; listede olmayan kan grubu reddediliyor
  - **Bağımlılık:** F3-07
- [ ] **F3-09** · Gün 13–14 · **Caner** · 4 sa — Profil şablonu ve gönüllü paneli iskeleti (Ekran 4, boş durumlar)
  - **Bitti tanımı:** "Henüz çağrı yok" boş durum mesajları dahil
  - **Bağımlılık:** F3-06
- [ ] **F3-10** · Gün 13–14 · **Soykan** · 2 sa — CSRF koruması ve oturum zaman aşımı (N-02)
  - **Bitti tanımı:** Tüm POST formlarında belirteç; 30 dk boşta kalınca oturum kapanıyor
  - **Bağımlılık:** F3-07
- [ ] **F3-11** · Gün 14 · **Ortak** · 2 sa — İlk pytest seti: kayıt, giriş, yetkisiz erişim (en az 8 test)
  - **Bitti tanımı:** Testler yeşil; her yeni özellik teste eklenir
  - **Bağımlılık:** F3-05…F3-08
- [ ] **F3-12** · Gün 14 · **Ortak** · 1,5 sa — Hafta 2 entegrasyonu ve **Gate 3a** demosu: kayıt → giriş → profil
  - **Bitti tanımı:** İki üye de aynı depodan çalışan uygulamayı yerelde açabiliyor
  - **Bağımlılık:** F3-01…F3-11

## Faz çıkış kriterleri

- [ ] Kayıt, giriş, çıkış ve profil güncelleme uçtan uca çalışıyor
- [ ] Düz metin parola yok; CSRF ve rol dekoratörleri devrede
- [ ] ≥ 8 test yeşil; `init-db` ile sıfırdan kurulum 5 dakikadan kısa

## Riskler ve önlemler

R-04 (veri ihlali): hash, CSRF, rol dekoratörleri bu fazda kurulur. R-02: kayıt ve profil formunda "kan grubu kullanıcı beyanıdır" notu görünür.

## Rapora yansıması

§6 (F-01, F-02 doğrulama notu), §7 (rol uygulaması), §15 (rıza akışının çalışan hâli) güncellenir.

---
[← Roadmap özeti](00-README.md) · Sonraki: [Faz 4](faz-4-ilan-moderasyon.md)
