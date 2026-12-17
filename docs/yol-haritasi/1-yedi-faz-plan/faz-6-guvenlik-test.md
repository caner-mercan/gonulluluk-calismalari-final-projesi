# Faz 6 · Güvenlik, Performans, Erişilebilirlik ve Kullanılabilirlik Testleri

> **Süre:** Gün 22–25 · **Rapor bölümleri:** §6 (N-kodları), §7, §14, §15, §16

| | |
|---|---|
| **Girdi** | Uçtan uca prototip (Faz 5) |
| **Çıktı** | Test raporu: yetki, güvenlik, performans, erişilebilirlik, 5 kişilik kullanılabilirlik testi, §16 ölçümleri |
| **Kapı (gate)** | Gate 4 (Gün 25): ölçütler karşılandı mı? |

## Hedef

Prototipin **gerçekten çalıştığını ve güvenli olduğunu ölçmek**; §16'daki başarı ölçütlerini sayılarla doldurmak.

## Görevler (haftalara ve günlere göre)

Sorumlu "Ortak" olan görevde süre **kişi başına** yazılmıştır. Kutuları görev bitince işaretle.

### Hafta 4 (Gün 22–28) — bu fazdaki yük: Soykan 19,5 sa · Caner 17 sa

- [ ] **F6-01** · Gün 22 · **Soykan** · 4 sa — Yetki matrisi testi: tüm route × rol (403 / 302) ve otomasyonu
  - **Bitti tanımı:** Faz 2'deki route × rol tablosunun her satırı testli
  - **Bağımlılık:** F2-05
- [ ] **F6-02** · Gün 22–23 · **Soykan** · 3 sa — SQL enjeksiyon, XSS ve CSRF denemeleri; parametreli sorgu denetimi
  - **Bitti tanımı:** Hiçbir sorguda f-string / birleştirme yok; denemeler başarısız
  - **Bağımlılık:** F5-09
- [ ] **F6-03** · Gün 22 · **Soykan** · 1 sa — Parola ve oturum denetimi: veritabanında düz metin yok, çerez bayrakları
  - **Bitti tanımı:** Denetim notu rapora girer
  - **Bağımlılık:** F3-07
- [ ] **F6-04** · Gün 23 · **Soykan** · 3 sa — Performans: 100 kullanıcı + 1.000 kayıtlık veri üretimi ve ölçüm (< 3 sn)
  - **Bitti tanımı:** Liste ve filtre sayfaları ortalama < 3 sn; EXPLAIN QUERY PLAN ile indeks kullanımı doğrulandı
  - **Bağımlılık:** F5-09
  - Veri üretici script ayrı dosya
  - Ölçümü 5 kez tekrarla, ortalamayı yaz
- [ ] **F6-05** · Gün 22–23 · **Caner** · 4 sa — Erişilebilirlik denetimi: kontrast, etiket, klavye, 360 / 1920 px
  - **Bitti tanımı:** Eksik etiket ve düşük kontrast sıfır; yatay kaydırma yok
  - **Bağımlılık:** F5-09
- [ ] **F6-06** · Gün 22 · **Caner** · 2 sa — Kullanılabilirlik testi hazırlığı: 5 görev, form, katılımcı listesi
  - **Bitti tanımı:** T1 kayıt · T2 ilan oluştur · T3 çağrıyı bul · T4 bağış kaydet · T5 ilanı kapat
  - **Bağımlılık:** F5-09
- [ ] **F6-07** · Gün 23–24 · **Ortak** · 3 sa — 5 kişilik görev tabanlı test yürütme ve gözlem notları
  - **Bitti tanımı:** Yardımsız tamamlama ≥ %80 (4/5); gözlemler kayıtlı
  - **Bağımlılık:** F6-06
- [ ] **F6-08** · Gün 24–25 · **Ortak** · 4 sa — Hata ve UX düzeltme turu (öncelikli hata listesi)
  - **Bitti tanımı:** Kritik ve yüksek öncelikli hata kalmadı
  - **Bağımlılık:** F6-01…F6-07
- [ ] **F6-09** · Gün 24–25 · **Caner** · 2,5 sa — §16 başarı ölçütlerinin ölçümü: ≥ 20 test gönüllüsü, moderasyon süresi, eşleşme %100, bildirim 1/profil, TTL %0
  - **Bitti tanımı:** Her metrik için ölçülmüş değer ve yöntem
  - **Bağımlılık:** F6-04, F6-07
- [ ] **F6-10** · Gün 25 · **Ortak** · 1,5 sa — **Gate 4** test raporu ve hata kapanışı
  - **Bitti tanımı:** Test raporu tek sayfa özetiyle hazır
  - **Bağımlılık:** F6-08, F6-09

## Faz çıkış kriterleri

- [ ] §16'daki 6 metriğin hepsi ölçüldü ve kayda geçti
- [ ] Yetki ve enjeksiyon testlerinde açık kalmadı
- [ ] Kullanılabilirlik ≥ %80, performans < 3 sn

## Riskler ve önlemler

R-04: RBAC ve enjeksiyon testleriyle kapatılır. R-05 (gönüllü azlığı): ≥ 20 test gönüllüsü hedefi bu fazda ölçülür.

## Rapora yansıması

§14 (risklerin son durumu), §16 (ölçüm sonuçları) için veri toplanır.

---
[← Roadmap özeti](00-README.md) · Sonraki: [Faz 7](faz-7-rapor-sunum-teslim.md)
