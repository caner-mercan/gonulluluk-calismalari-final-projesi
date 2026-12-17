# Faz 5 · Eşleştirme, Bildirim, Bağış Takibi ve Veri Hakları

> **Süre:** Gün 18–21 · **Rapor bölümleri:** §6 (F-05…F-08, F-10), §8 (UC-04…06, 11, 13), §15

| | |
|---|---|
| **Girdi** | Çalışan ilan ve moderasyon akışı (Faz 4) |
| **Çıktı** | Eşleştirme ve bildirim motoru, aktif çağrılar, bağış geçmişi ve sayaç, hesap silme |
| **Kapı (gate)** | Gate 3b (Gün 21): uçtan uca prototip |

## Hedef

Platformun çekirdek değeri: **onaylanan ilanı doğru gönüllüye ulaştırmak**, bağış takibi ve KVKK hak talepleri.

## Görevler (haftalara ve günlere göre)

Sorumlu "Ortak" olan görevde süre **kişi başına** yazılmıştır. Kutuları görev bitince işaretle.

### Hafta 3 (Gün 15–21) — bu fazdaki yük: Soykan 17 sa · Caner 18,5 sa

- [ ] **F5-01** · Gün 18–19 · **Soykan** · 4 sa — Eşleştirme ve bildirim motoru (UC-13): `INSERT OR IGNORE`, 0 eşleşme günlüğü, UC-08'e include
  - **Bitti tanımı:** Onayda yalnızca aynı şehir + aynı kan grubu + izinli + aktif kullanıcılara tam 1 bildirim
  - **Bağımlılık:** F4-04
  - Sorgu `kandostum_schema.sql` içinde hazır
  - İlanı açan kullanıcıya bildirim gitmez
- [ ] **F5-02** · Gün 19–20 · **Caner** · 5 sa — Aktif çağrılar sayfası: rota, şablon ve şehir / kan grubu filtresi (UC-04)
  - **Bitti tanımı:** Yalnızca aktif ve süresi dolmamış ilanlar; kalan süre rozeti
  - **Bağımlılık:** F4-07
- [ ] **F5-03** · Gün 19–20 · **Soykan** · 3 sa — Bildirim arka ucu: liste, okundu işareti, ilan detayı, süresi dolmuş kontrolü (UC-06)
  - **Bitti tanımı:** Süresi dolmuş ilanın iletişim bilgisi gösterilmiyor
  - **Bağımlılık:** F5-01
- [ ] **F5-04** · Gün 19–20 · **Caner** · 4 sa — Bildirim arayüzü: rozet sayısı, liste, detay sayfası
  - **Bitti tanımı:** Okunmamış rozeti, okundu durumu, iletişim bilgisi yalnızca eşleşen kullanıcıya
  - **Bağımlılık:** F5-03
- [ ] **F5-05** · Gün 19–20 · **Soykan** · 3 sa — Bağış kaydı arka ucu ve gün sayacı (UC-05, F-07, F-08)
  - **Bitti tanımı:** Gelecek tarih reddi; yalnızca kendi kaydını görme / silme; sayaç doğru
  - **Bağımlılık:** F3-07
- [ ] **F5-06** · Gün 20 · **Caner** · 4 sa — Bağış arayüzü: Ekran 5 ve dairesel sayaç
  - **Bitti tanımı:** Sayaç yalnızca geçen süreyi gösterir; bilgi notu görünür; "uygunsunuz" ifadesi yok
  - **Bağımlılık:** F5-05
- [ ] **F5-07** · Gün 20–21 · **Soykan** · 3 sa — Hesap ve veri silme arka ucu (UC-11, F-10): parola ile yeniden doğrulama, CASCADE / SET NULL
  - **Bitti tanımı:** Gönüllü verisi tamamen siliniyor; talep sahibinin ilanı anonim kalıyor
  - **Bağımlılık:** F3-07
- [ ] **F5-08** · Gün 21 · **Caner** · 1,5 sa — Hesap silme onay penceresi (arayüz)
  - **Bitti tanımı:** İki aşamalı onay; geri dönüşsüzlük uyarısı
  - **Bağımlılık:** F5-07
- [ ] **F5-09** · Gün 21 · **Ortak** · 3 sa — Uçtan uca entegrasyon testi: ilan → onay → eşleşme → bildirim → bağış → hesap silme
  - **Bitti tanımı:** Tüm senaryo otomatik testle geçiyor
  - **Bağımlılık:** F5-01…F5-08
- [ ] **F5-10** · Gün 21 · **Ortak** · 1 sa — Hafta 3 demosu ve **Gate 3b**
  - **Bitti tanımı:** Tam akış canlı gösterilebiliyor; hata listesi çıkarıldı
  - **Bağımlılık:** F5-09

## Faz çıkış kriterleri

- [ ] Eşleşen her profile tam 1 bildirim; eşleşmeyene hiç bildirim yok
- [ ] Bağış kaydı, sayaç ve silme çalışıyor
- [ ] F-01…F-12'nin tamamı en az bir kez çalıştırıldı

## Riskler ve önlemler

R-02: bildirim ve ilan detayında kan grubu beyanı ve tıbbi sorumluluk notu görünür. R-04: iletişim bilgisi yalnızca eşleşen kullanıcıya gösterilir; hesap silme çalışır.

## Rapora yansıması

§6 (tüm F-kodları için gerçekleşen durum), §15 (silme hakkı ve veri minimizasyonu uygulaması) güncellenir.

---
[← Roadmap özeti](00-README.md) · Sonraki: [Faz 6](faz-6-guvenlik-test.md)
