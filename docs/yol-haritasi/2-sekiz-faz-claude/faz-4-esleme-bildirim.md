# Faz 4 · Eşleştirme ve Bildirimler

> **Süre:** Gün 11–14 · **Kapı:** Gate 4 (Gün 14): Hafta 2 demosu

## Hedef

Platformun çekirdek değeri: onaylanan ilanı doğru gönüllüye ulaştırmak.

## Bu oturuma neyle başlarsın

- Faz 3 zip'i

**Hazır başlangıç promptu** (yeni sohbette yapıştır, dosyaları ekle):

> KanDostum projesi Faz 4. Ekteki zip'ten devam et; önce `pytest`. Eşleştirme motorunu UC-08 onayına bağla, mükerrer bildirim engelini veritabanı seviyesinde sağla. Bitince uçtan uca testi çalıştır ve zip ver.

## Görevler (haftalara ve günlere göre)

Sorumlu: **Claude** kodu ve belgeyi üretir ve test eder; **Soykan** ve **Caner** gerçek dünyada yapılması gereken işleri üstlenir. Kutuları bitirdikçe işaretle.

### Hafta 2 (Gün 8–14)

- [ ] **B4-01** · Gün 11–12 · **Claude** — Eşleştirme motoru (UC-13): aynı şehir + aynı kan grubu + izinli + aktif; ilanı açana gönderilmez; UC-08'e bağla
  - **Bitti tanımı:** Eşleşen her profile tam 1 bildirim; eşleşmeyene hiç; aynı ilan iki kez onaylansa da çift bildirim yok
- [ ] **B4-02** · Gün 12 · **Claude** — Aktif çağrılar sayfası (UC-04): şehir / kan grubu filtresi, kalan süre rozeti
  - **Bitti tanımı:** Yalnızca aktif ve süresi dolmamış ilanlar
- [ ] **B4-03** · Gün 13 · **Claude** — Bildirim listesi, detay, okundu işareti, rozet (UC-06); iletişim bilgisi yalnızca eşleşen kullanıcıya
  - **Bitti tanımı:** Süresi dolmuş ilanda iletişim bilgisi gösterilmiyor
- [ ] **B4-04** · Gün 13 · **Claude** — İsteğe bağlı (Could): e-posta bildirimi (SMTP), varsayılan kapalı, ortam değişkeniyle açılır
  - **Bitti tanımı:** Kapalıyken hiçbir e-posta gitmiyor; açıkken test sunucusunda deneniyor
- [ ] **B4-05** · Gün 14 · **Claude** — Uçtan uca test: ilan → onay → eşleşme → bildirim
  - **Bitti tanımı:** Senaryo otomatik testle iki veritabanında geçiyor
- [ ] **B4-06** · Gün 14 · **Soykan** · ~45 dk — Caner ile demo: iki gönüllü (biri eşleşen, biri eşleşmeyen), bir talep sahibi, bir yönetici
  - **Bitti tanımı:** **Gate 4 / Hafta 2 demosu:** çekirdek akış çalışıyor

## Bu fazın çıktısı

Zip güncellemesi, eşleştirme ve bildirim modülü, uçtan uca test

## Senin doğrulaman (kendi bilgisayarında)

- [ ] A+ / Bartın gönüllüsü ile A+ / Bartın ilanı onayla: bildirim düşmeli
- [ ] B+ gönüllüsünde bildirim olmamalı
- [ ] Aynı ilanı tekrar onaylamayı dene: ikinci bildirim olmamalı

## Faz çıkış kriterleri

- [ ] Eşleşme doğruluğu %100 (test senaryolarında)
- [ ] Bildirim mükerrer değil
- [ ] ≥ 55 test yeşil

## Risk ve önlem

Telefon / iletişim bilgisi sızıntısı riski: yalnızca eşleşen ve giriş yapmış kullanıcıya gösterilir, testle kanıtlanır.

## Rapora yansıması

§8 (UC-04, 06, 13), §14 (R-02, R-04) güncellenir.

## Oturum sonu

Claude'dan şunları iste: projenin **güncel zip'i**, `CHANGELOG.md`'ye bu fazın eklenmesi ve açık kalan maddelerin listesi. Zip'i indirip GitHub'a push et.

---
Roadmap özeti: 00-README · Sonraki: Faz 5
