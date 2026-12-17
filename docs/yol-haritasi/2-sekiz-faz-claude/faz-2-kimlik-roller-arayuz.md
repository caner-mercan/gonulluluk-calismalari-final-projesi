# Faz 2 · Kimlik, Roller ve Arayüz İskeleti

> **Süre:** Gün 4–7 · **Kapı:** Gate 2 (Gün 7): Hafta 1 demosu

## Hedef

Güvenli kayıt, giriş, rol yetkileri ve duyarlı arayüz iskeleti. Hafta 1'in sonunda kayıt → giriş → profil akışı çalışır.

## Bu oturuma neyle başlarsın

- Faz 1 zip'i, mockup ekranları (Sprint 1 Teslim Dosyası), Caner'in mockup geri bildirimi

**Hazır başlangıç promptu** (yeni sohbette yapıştır, dosyaları ekle):

> KanDostum projesi Faz 2. Ekteki Faz 1 zip'inden devam et. Önce `pytest` çalıştır ve durumu raporla. Sonra Faz 2 dosyasındaki B2 görevlerini yap. Arayüzü Sprint 1 mockup'larına uydur. Bitince zip ver.

## Görevler (haftalara ve günlere göre)

Sorumlu: **Claude** kodu ve belgeyi üretir ve test eder; **Soykan** ve **Caner** gerçek dünyada yapılması gereken işleri üstlenir. Kutuları bitirdikçe işaretle.

### Hafta 1 (Gün 1–7)

- [ ] **B2-01** · Gün 4 · **Claude** — Temel şablon: Bootstrap 5, gezinme, flash mesajları, 403/404/500 sayfaları, tasarım dili (mockup'tan)
  - **Bitti tanımı:** Tüm sayfalar tek şablonu kullanıyor; 360 px ve 1920 px'te yatay kaydırma yok
- [ ] **B2-02** · Gün 4 · **Caner** · ~60 dk — Mockup ekranlarını gözden geçir: renk, metin, eksik 4 ekran için istek listesi (giriş, ilanlarım, bildirim listesi, hesap silme)
  - **Bitti tanımı:** Claude'a gidecek net bir düzeltme / istek listesi
- [ ] **B2-03** · Gün 4–5 · **Claude** — Kayıt (UC-01): doğrulama, e-posta normalizasyonu, hash, zorunlu KVKK onayı ve `kvkk_onay_tarihi`
  - **Bitti tanımı:** KVKK onayı olmadan kayıt olmuyor; aynı e-posta ikinci kez kaydedilmiyor
- [ ] **B2-04** · Gün 5 · **Claude** — Giriş / çıkış (UC-02), oturum, `login_required`, `role_required`, CSRF (Flask-WTF), oturum zaman aşımı
  - **Bitti tanımı:** Hatalı girişte genel mesaj; yetkisiz erişim 403/302; tüm POST formlarında CSRF belirteci
- [ ] **B2-05** · Gün 6 · **Claude** — Profil güncelleme (UC-03), dinamik ana sayfa KPI kartları, gönüllü paneli iskeleti ve boş durum mesajları
  - **Bitti tanımı:** Profil değişikliği veritabanına yazılıyor; geçersiz kan grubu reddediliyor
- [ ] **B2-06** · Gün 6 · **Claude** — En az 15 test: kayıt, giriş, rol yetkileri, profil
  - **Bitti tanımı:** Testler iki veritabanında yeşil
- [ ] **B2-07** · Gün 7 · **Soykan** · ~45 dk — Kendin dene: kayıt → giriş → profil; telefondan da aç. Caner ile birlikte hata listesi çıkar
  - **Bitti tanımı:** **Gate 2 / Hafta 1 demosu:** kimlik akışı çalışıyor, hata listesi Claude'a verildi

## Bu fazın çıktısı

Zip güncellemesi, 15+ test, kimlik ve profil modülü, düzeltilmiş şablonlar

## Senin doğrulaman (kendi bilgisayarında)

- [ ] Yeni kullanıcı kaydı aç, giriş yap, profili güncelle, çıkış yap
- [ ] Giriş yapmadan `/profil` adresine git: yönlendirme olmalı
- [ ] Gönüllü hesabıyla `/yonetici` adresine git: 403 olmalı

## Faz çıkış kriterleri

- [ ] Kayıt, giriş, çıkış, profil uçtan uca çalışıyor
- [ ] Düz metin parola yok; CSRF ve rol dekoratörleri devrede
- [ ] ≥ 25 test yeşil (Faz 1 + Faz 2)

## Risk ve önlem

Mockup ile gerçek ekran arasında fark çıkabilir; Caner'in gözden geçirmesi bu yüzden Faz 2'nin başında.

## Rapora yansıması

§6 (F-01, F-02), §7 (rol uygulaması), §9 (gerçek ekranlar) için not alınır.

## Oturum sonu

Claude'dan şunları iste: projenin **güncel zip'i**, `CHANGELOG.md`'ye bu fazın eklenmesi ve açık kalan maddelerin listesi. Zip'i indirip GitHub'a push et.

---
Roadmap özeti: 00-README · Sonraki: Faz 3
