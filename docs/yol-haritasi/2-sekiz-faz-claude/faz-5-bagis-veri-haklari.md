# Faz 5 · Bağış Takibi, Veri Hakları ve Arayüz Cilası

> **Süre:** Gün 15–18 · **Kapı:** Gate 5 (Gün 18): tüm işlevler tamam mı?

## Hedef

Bağış geçmişi ve sayaç, hesap silme (unutulma hakkı) ve tüm arayüzün mockup ile hizalanması.

## Bu oturuma neyle başlarsın

- Faz 4 zip'i, Caner'in arayüz notları

**Hazır başlangıç promptu** (yeni sohbette yapıştır, dosyaları ekle):

> KanDostum projesi Faz 5. Ekteki zip'ten devam et; önce `pytest`. Bağış takibi, hesap silme ve arayüz düzeltmelerini yap. Sayaç hiçbir yerde 'uygunsunuz' demesin.

## Görevler (haftalara ve günlere göre)

Sorumlu: **Claude** kodu ve belgeyi üretir ve test eder; **Soykan** ve **Caner** gerçek dünyada yapılması gereken işleri üstlenir. Kutuları bitirdikçe işaretle.

### Hafta 3 (Gün 15–21)

- [ ] **B5-01** · Gün 15 · **Claude** — Bağış kaydı (UC-05) ve gün sayacı; bilgi notu
  - **Bitti tanımı:** Gelecek tarih reddi; yalnızca kendi kaydını görme / silme; sayaç doğru
- [ ] **B5-02** · Gün 15–16 · **Claude** — Bağış geçmişi ekranı ve dairesel sayaç; tüm ekranları mockup ile hizala
  - **Bitti tanımı:** Sayaç yalnızca geçen süreyi gösteriyor; tıbbi uygunluk ifadesi yok
- [ ] **B5-03** · Gün 16 · **Claude** — Hesap ve veri silme (UC-11): parola ile yeniden doğrulama, iki aşamalı onay
  - **Bitti tanımı:** Gönüllü verisi siliniyor; talep sahibinin ilanı anonim kalıyor; iki veritabanında testli
- [ ] **B5-04** · Gün 17 · **Claude** — Erişilebilirlik ve mobil düzeltmeleri: etiketler, kontrast, klavye, 360 px, boş durumlar
  - **Bitti tanımı:** Eksik etiket ve düşük kontrast sıfır
- [ ] **B5-05** · Gün 17 · **Caner** · ~60 dk — Arayüz ve Türkçe metin gözden geçirmesi (yazım, ton, tıbbi uyarı metinleri)
  - **Bitti tanımı:** Düzeltme listesi Claude'a verildi
- [ ] **B5-06** · Gün 18 · **Claude** — Demo veritabanı (gerçekçi örnek veri), README ve kurulum kılavuzu taslağı
  - **Bitti tanımı:** Temiz bilgisayarda kılavuzla kurulum deneniyor

## Bu fazın çıktısı

Zip güncellemesi, bağış ve silme modülleri, README taslağı, demo veri

## Senin doğrulaman (kendi bilgisayarında)

- [ ] Bağış ekle, sayaç değişsin; geçmiş tarihli kaydı sil
- [ ] Hesabı sil: giriş yapılamıyor, ilan kaydı kalıyor ama kişi bilgisi yok
- [ ] Telefondan tüm sayfaları gez

## Faz çıkış kriterleri

- [ ] F-01…F-12'nin tamamı çalışıyor
- [ ] Hesap silme veri bırakmıyor
- [ ] ≥ 70 test yeşil

## Risk ve önlem

Hesap silme geri alınamaz; onay akışı ve testler bu yüzden zorunlu.

## Rapora yansıması

§6 (tüm F-kodları), §15 (silme hakkı) güncellenir.

## Oturum sonu

Claude'dan şunları iste: projenin **güncel zip'i**, `CHANGELOG.md`'ye bu fazın eklenmesi ve açık kalan maddelerin listesi. Zip'i indirip GitHub'a push et.

---
Roadmap özeti: 00-README · Sonraki: Faz 6
