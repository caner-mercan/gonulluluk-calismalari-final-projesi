# Faz 2 · Sistem Tasarımı: UML, Veri Modeli, Arayüz ve Mimari

> **Süre:** Gün 4–7 · **Rapor bölümleri:** §8, §9, §10, §11, §12 (plan)

| | |
|---|---|
| **Girdi** | Dondurulmuş gereksinimler (Faz 1) |
| **Çıktı** | UC-01…13 spesifikasyonu, ER + SQL şeması, 10 ekranlık mockup, mimari karar kaydı, Git deposu ve görev panosu |
| **Kapı (gate)** | Gate 2 (Gün 7): tasarım dondu mu? |

## Hedef

Kod yazmadan önce **tüm tasarım artefaktlarını tutarlı ve izlenebilir** hâle getirmek: Use Case ↔ Ekran ↔ Tablo ↔ Route.

## Görevler (haftalara ve günlere göre)

Sorumlu "Ortak" olan görevde süre **kişi başına** yazılmıştır. Kutuları görev bitince işaretle.

### Hafta 1 (Gün 1–7) — bu fazdaki yük: Soykan 13 sa · Caner 12 sa

- [ ] **F2-01** · Gün 4–5 · **Soykan** · 3 sa — Use Case diyagramı ve UC-01…UC-13 spesifikasyonlarının son okuması
  - **Bitti tanımı:** Her gereksinim en az bir UC'ye, her UC bir ekrana bağlı (izlenebilirlik tablosu eksiksiz)
  - **Bağımlılık:** Gate 1
  - **Durum:** Taslak hazır (Sprint 1 Teslim Dosyası) · ekip incelemesi bekliyor
- [ ] **F2-02** · Gün 4–6 · **Soykan** · 4 sa — ER şeması ve SQL şemasının kesinleştirilmesi (PRAGMA, kısıtlar, indeksler, seed taslağı)
  - **Bitti tanımı:** schema.sql hatasız çalışır; sözlük ile ER birebir aynı
  - **Bağımlılık:** Gate 1
  - **Durum:** Taslak hazır (Sprint 1 Teslim Dosyası) · ekip incelemesi bekliyor
  - `kandostum_schema.sql` dosyasından başla
  - Seed: 1 yönetici, 3 gönüllü, 1 talep sahibi, 2 örnek ilan
- [ ] **F2-03** · Gün 4–7 · **Caner** · 6 sa — Mockup setinin tamamlanması: 6 hazır ekran + giriş, ilanlarım, bildirim listesi, hesap silme onayı (4 ek ekran)
  - **Bitti tanımı:** 10 ekran, her biri bir UC'ye bağlı; mobil (360 px) ve masaüstü görünümü
  - **Bağımlılık:** F2-01
  - **Durum:** 6 ekran taslak hazır · 4 ek ekran yapılacak
- [ ] **F2-04** · Gün 5–6 · **Caner** · 3 sa — Tasarım sistemi: renk, tipografi, bileşen envanteri, durum rozetleri ve erişilebilirlik ön kontrolü
  - **Bitti tanımı:** Bootstrap değişken dosyası, bileşen listesi, kontrast değerleri kontrol edilmiş
  - **Bağımlılık:** F2-03
- [ ] **F2-05** · Gün 5–6 · **Soykan** · 3 sa — Mimari karar kaydı: klasör yapısı, blueprint ve route listesi, rol-erişim tablosu
  - **Bitti tanımı:** Route × rol tablosu hazır (Faz 6'daki yetki testinin girdisi)
  - **Bağımlılık:** F2-01, F2-02
  - auth, ilan, admin, profil, bagis blueprint'leri
  - Her route için: yöntem, rol, UC, şablon
- [ ] **F2-06** · Gün 6 · **Ortak** · 1,5 sa — Git deposu, dal stratejisi ve görev panosu (bu roadmap'in görevleri issue olarak)
  - **Bitti tanımı:** main + feature/* dalları; her F-xx görevi bir issue
  - **Bağımlılık:** —
- [ ] **F2-07** · Gün 7 · **Ortak** · 1,5 sa — **Gate 2** tasarım incelemesi: Mockup ↔ UC ↔ tablo izlenebilirliği
  - **Bitti tanımı:** Tasarım dondurulur; kodlama başlar
  - **Bağımlılık:** F2-01…F2-06

## Faz çıkış kriterleri

- [ ] 10 ekran, 13 UC, 5 tablo ve route listesi birbirini tutuyor
- [ ] schema.sql temiz veritabanında hatasız çalışıyor
- [ ] Depo ve görev panosu hazır, iki üye de erişebiliyor

## Riskler ve önlemler

R-03 (güncel olmayan ilan) için son_gecerlilik zorunluluğu şemaya kilitlenir; R-04 için telefon maskeleme kuralı ekran tasarımına işlenir.

## Rapora yansıması

§8 (diyagram), §9 (mockup), §10 (ER ve sözlük) güncellenir; §11'e mimari karar özeti eklenir.

---
[← Roadmap özeti](00-README.md) · Sonraki: [Faz 3](faz-3-altyapi-kimlik.md)
