# Faz 6 · Güvenlik, Performans ve Otomatik Test

> **Süre:** Gün 18–21 · **Kapı:** Gate 6 (Gün 21): ölçütler karşılandı mı?

## Hedef

Prototipin güvenli ve hızlı olduğunu ölçmek; §16 metriklerinin teknik kısmını sayılarla doldurmak.

## Bu oturuma neyle başlarsın

- Faz 5 zip'i

**Hazır başlangıç promptu** (yeni sohbette yapıştır, dosyaları ekle):

> KanDostum projesi Faz 6. Ekteki zip'ten devam et; önce `pytest`. Yetki matrisi, güvenlik, performans ve erişilebilirlik testlerini yaz ve çalıştır. Bulduğun hataları düzelt, ölçümleri tablo hâlinde ver.

## Görevler (haftalara ve günlere göre)

Sorumlu: **Claude** kodu ve belgeyi üretir ve test eder; **Soykan** ve **Caner** gerçek dünyada yapılması gereken işleri üstlenir. Kutuları bitirdikçe işaretle.

### Hafta 3 (Gün 15–21)

- [ ] **B6-01** · Gün 18 · **Claude** — Yetki matrisi testi: her route × her rol (403 / 302 / 200)
  - **Bitti tanımı:** Tablonun her satırı otomatik testli
- [ ] **B6-02** · Gün 19 · **Claude** — Güvenlik: SQL enjeksiyon, XSS, CSRF denemeleri; güvenli çerez ve başlıklar; giriş deneme sınırı; `pip-audit`
  - **Bitti tanımı:** Tüm denemeler başarısız; bilinen kritik bağımlılık açığı yok
- [ ] **B6-03** · Gün 19 · **Claude** — Performans: 100 kullanıcı + 1.000 kayıtlık veri üretici; ölçüm hem SQLite hem PostgreSQL'de
  - **Bitti tanımı:** Liste ve filtre sayfaları ortalama < 3 sn; indeks kullanımı sorgu planıyla doğrulandı
  - PostgreSQL ölçümü bu ortamda yapılamazsa Actions veya senin Docker ortamında çalıştırılacak betik hazırlanır
- [ ] **B6-04** · Gün 20 · **Claude** — Otomatik erişilebilirlik denetimi ve ekran görüntüleri (Playwright)
  - **Bitti tanımı:** Denetim raporu; kritik ihlal sıfır
- [ ] **B6-05** · Gün 20 · **Claude** — Hata düzeltme turu ve test kapsama raporu
  - **Bitti tanımı:** Kritik ve yüksek öncelikli hata kalmadı
- [ ] **B6-06** · Gün 21 · **Soykan** · ~30 dk — Test raporunu oku; açık risk var mı karar ver
  - **Bitti tanımı:** **Gate 6:** güvenlik ve performans ölçütleri karşılandı

## Bu fazın çıktısı

Zip güncellemesi, test raporu (yetki, güvenlik, performans, erişilebilirlik), kapsama raporu

## Senin doğrulaman (kendi bilgisayarında)

- [ ] `pytest --cov` çalıştır
- [ ] Performans betiğini Docker + PostgreSQL ortamında çalıştır, sürelere bak

## Faz çıkış kriterleri

- [ ] Yetki ve enjeksiyon testlerinde açık yok
- [ ] Performans < 3 sn
- [ ] ≥ 90 test yeşil

## Risk ve önlem

PostgreSQL performansı bu ortamda ölçülemeyebilir; betik senin ortamında çalıştırılır ve sonuç rapora işlenir.

## Rapora yansıması

§14, §15 ve §16 (teknik ölçümler) için veri toplanır.

## Oturum sonu

Claude'dan şunları iste: projenin **güncel zip'i**, `CHANGELOG.md`'ye bu fazın eklenmesi ve açık kalan maddelerin listesi. Zip'i indirip GitHub'a push et.

---
Roadmap özeti: 00-README · Sonraki: Faz 7
