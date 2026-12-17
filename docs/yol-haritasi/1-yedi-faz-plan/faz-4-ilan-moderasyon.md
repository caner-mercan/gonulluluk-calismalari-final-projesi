# Faz 4 · İlan Yaşam Döngüsü ve Moderasyon

> **Süre:** Gün 15–18 · **Rapor bölümleri:** §6 (F-03, F-04, F-09, F-11, F-12), §8 (UC-07…10, 12), §14 (R-01, R-03)

| | |
|---|---|
| **Girdi** | Kimlik modülü ve şablon iskeleti (Faz 3) |
| **Çıktı** | İlan formu, onay kuyruğu, ilanlarım, süre sonu mekanizması, denetim günlüğü |
| **Kapı (gate)** | Ara kontrol (Gün 17): onay akışı çalışıyor mu? |

## Hedef

İlanın oluşturulmasından yönetici onayına, kapatılmasına ve **otomatik süre sonuna** kadar tüm yaşam döngüsü.

## Görevler (haftalara ve günlere göre)

Sorumlu "Ortak" olan görevde süre **kişi başına** yazılmıştır. Kutuları görev bitince işaretle.

### Hafta 3 (Gün 15–21) — bu fazdaki yük: Soykan 18 sa · Caner 16 sa

- [ ] **F4-01** · Gün 15–16 · **Soykan** · 4 sa — İlan servis katmanı ve durum geçiş kuralları (BR-01…BR-07)
  - **Bitti tanımı:** Yalnızca izinli geçişler (incelemede→aktif/reddedildi vb.) yapılabiliyor
  - **Bağımlılık:** Gate 3a
  - Durum makinesi tek fonksiyonda toplanır
  - Geçersiz geçiş hata verir ve test edilir
- [ ] **F4-02** · Gün 15–16 · **Caner** · 5 sa — İlan formu şablonu (Ekran 3): doğrulama, mahremiyet ve tıbbi uyarı, geçerlilik seçici
  - **Bitti tanımı:** Hasta adı / tanı uyarısı ve tıbbi uyarı kutusu görünür
  - **Bağımlılık:** F3-03
- [ ] **F4-03** · Gün 16 · **Soykan** · 3 sa — İlan oluşturma rotası (UC-07)
  - **Bitti tanımı:** İlan 'incelemede' ile kaydediliyor; zorunlu alan ve son geçerlilik doğrulanıyor
  - **Bağımlılık:** F4-01
- [ ] **F4-04** · Gün 17 · **Soykan** · 4 sa — Yönetici onay kuyruğu rotası: onayla / reddet + gerekçe + yonetici_log (UC-08)
  - **Bitti tanımı:** Red için gerekçe zorunlu; her işlem günlüğe yazılıyor
  - **Bağımlılık:** F4-01
  - Onayda UC-13 henüz bağlı değil; Faz 5'te include edilecek
  - Günlüğe UPDATE / DELETE tetikleyici ile engelli
- [ ] **F4-05** · Gün 17 · **Caner** · 4 sa — Yönetici paneli şablonu (Ekran 6): kuyruk, red gerekçesi penceresi
  - **Bitti tanımı:** Onayla / Reddet düğmeleri, gerekçe alanı, boş kuyruk durumu
  - **Bağımlılık:** F4-02
- [ ] **F4-06** · Gün 17–18 · **Caner** · 5 sa — "İlanlarım" sayfası ve kapatma (UC-09, F-12): rota + şablon
  - **Bitti tanımı:** Kullanıcı yalnızca kendi ilanını görür; başkasının ilanında 403
  - **Bağımlılık:** F4-03
- [ ] **F4-07** · Gün 18 · **Soykan** · 2,5 sa — Süre sonu mekanizması (UC-10): sorgu filtresi + `flask expire-calls` komutu
  - **Bitti tanımı:** Süresi geçmiş ilan hiçbir listede çıkmıyor; komut durumu 'suresi_doldu' yapıyor
  - **Bağımlılık:** F4-01
- [ ] **F4-08** · Gün 18 · **Soykan** · 2,5 sa — Denetim günlüğü sayfası (UC-12, F-11)
  - **Bitti tanımı:** Salt okunur; tarih ve işlem türüyle filtre
  - **Bağımlılık:** F4-04
- [ ] **F4-09** · Gün 18 · **Ortak** · 2 sa — İlan akışı testleri: oluştur → onayla / reddet → kapat, yetki ve süre sonu
  - **Bitti tanımı:** Testler yeşil
  - **Bağımlılık:** F4-01…F4-08

## Faz çıkış kriterleri

- [ ] İlan en baştan sona çalışıyor: oluştur → onay → kapat / süre sonu
- [ ] Onaylanmayan ilan hiçbir yerde görünmüyor
- [ ] yonetici_log her işlemde dolu ve değiştirilemiyor

## Riskler ve önlemler

R-01: onay kuyruğu ve K1–K5 kontrol listesi devreye girer. R-03: son_gecerlilik zorunluluğu ve tek tıkla 'karşılandı' kapatma çalışır.

## Rapora yansıması

§8 (UC-07…10, 12 gerçekleşen akış), §12 (Hafta 3 ilerleme notu) güncellenir.

---
[← Roadmap özeti](00-README.md) · Sonraki: [Faz 5](faz-5-esleme-bildirim-bagis.md)
