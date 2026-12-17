# Faz 3 · İlan Yaşam Döngüsü ve Moderasyon

> **Süre:** Gün 8–11 · **Kapı:** Gate 3 (Gün 11): onay akışı çalışıyor mu?

## Hedef

İlanın oluşturulmasından yönetici onayına, kapatılmasına ve otomatik süre sonuna kadar tüm yaşam döngüsü.

## Bu oturuma neyle başlarsın

- Faz 2 zip'i ve Gate 2 hata listesi

**Hazır başlangıç promptu** (yeni sohbette yapıştır, dosyaları ekle):

> KanDostum projesi Faz 3. Ekteki zip'ten devam et; önce `pytest` ve Gate 2 hata listesindeki maddeleri düzelt. Sonra Faz 3 dosyasındaki B3 görevlerini yap. İlan durum geçişleri tek bir yerde ve testli olsun.

## Görevler (haftalara ve günlere göre)

Sorumlu: **Claude** kodu ve belgeyi üretir ve test eder; **Soykan** ve **Caner** gerçek dünyada yapılması gereken işleri üstlenir. Kutuları bitirdikçe işaretle.

### Hafta 2 (Gün 8–14)

- [ ] **B3-01** · Gün 8 · **Claude** — İlan servis katmanı ve durum makinesi (incelemede → aktif / reddedildi → karşılandı / iptal / suresi_doldu)
  - **Bitti tanımı:** Yalnızca izinli geçişler çalışıyor; geçersiz geçiş hata veriyor ve testli
- [ ] **B3-02** · Gün 8 · **Claude** — İlan formu (UC-07): doğrulama, mahremiyet ve tıbbi uyarı metinleri, geçerlilik seçici
  - **Bitti tanımı:** İlan 'incelemede' kaydediliyor; hasta adı / tanı yazılmaması uyarısı ve tıbbi uyarı görünür
- [ ] **B3-03** · Gün 9 · **Claude** — Yönetici onay kuyruğu (UC-08): onayla / reddet, zorunlu red gerekçesi, `yonetici_log`
  - **Bitti tanımı:** Onaylanmayan ilan listelerde yok; her işlem günlüğe yazılıyor
- [ ] **B3-04** · Gün 10 · **Claude** — 'İlanlarım' sayfası ve kapatma (UC-09); yöneticinin tüm ilanları kapatabilmesi
  - **Bitti tanımı:** Kullanıcı yalnızca kendi ilanını görür; başkasının ilanında 403
- [ ] **B3-05** · Gün 10 · **Claude** — Süre sonu (UC-10): listeleme filtresi + `flask expire-calls` komutu
  - **Bitti tanımı:** Süresi geçmiş ilan hiçbir listede çıkmıyor
  - Yayında bu komut zamanlanmış görev (cron) olarak çalıştırılır; Faz 7'de kurulur
- [ ] **B3-06** · Gün 11 · **Claude** — Denetim günlüğü sayfası (UC-12) ve ilan akışı testleri
  - **Bitti tanımı:** Günlük salt okunur; filtre çalışıyor
- [ ] **B3-07** · Gün 11 · **Soykan** · ~30 dk — Moderasyon kontrol listesi (K1–K5) son hali; 5–6 test ilanı aç, onayla, reddet
  - **Bitti tanımı:** **Gate 3:** onay akışı elle denendi

## Bu fazın çıktısı

Zip güncellemesi, ilan ve yönetici modülleri, durum geçiş testleri

## Senin doğrulaman (kendi bilgisayarında)

- [ ] Talep sahibi hesabıyla ilan aç → yönetici ile onayla → aktif listede gör
- [ ] Reddet: gerekçe olmadan red olmuyor
- [ ] Süresi geçmiş ilanı seed'den dene: listede görünmemeli

## Faz çıkış kriterleri

- [ ] Oluştur → onay → kapat / süre sonu akışı çalışıyor
- [ ] `yonetici_log` her işlemde dolu ve değiştirilemiyor
- [ ] ≥ 40 test yeşil

## Risk ve önlem

Durum geçişleri dağılırsa tutarsızlık çıkar; bu yüzden tek fonksiyon ve test zorunlu.

## Rapora yansıması

§8 (UC-07…10, 12), §14 (R-01, R-03) güncellenir.

## Oturum sonu

Claude'dan şunları iste: projenin **güncel zip'i**, `CHANGELOG.md`'ye bu fazın eklenmesi ve açık kalan maddelerin listesi. Zip'i indirip GitHub'a push et.

---
Roadmap özeti: 00-README · Sonraki: Faz 4
