# KanDostum · Proje Roadmap'i

Rapor v4.0'ın (Bölüm 1–19) 28 günlük çevik planı üzerine kurulmuş, **7 fazlı** uygulama yol haritası. Her faz ayrı bir dosyadır; görevler haftalara ve günlere bölünmüştür.

**Başlangıç tarihi (Gün 1):** `____ / ____ / 2026` ← doldur; Gün numaraları buna göre takvime çevrilir.

## 1. Faz özeti

| Faz | Konu | Gün | Hafta | Rapor bölümleri | Kapı |
|---|---|---|---|---|---|
| [1](faz-1-analiz-kapsam.md) | Analiz, Kapsam ve Gereksinimler | 1–3 | 1 | §1–7 (yazım), §19 (kaynakça başlangıcı) | Gate 1 (Gün 3): gereksinimler dondu mu? |
| [2](faz-2-sistem-tasarimi.md) | Sistem Tasarımı: UML, Veri Modeli, Arayüz ve Mimari | 4–7 | 1 | §8, §9, §10, §11, §12 (plan) | Gate 2 (Gün 7): tasarım dondu mu? |
| [3](faz-3-altyapi-kimlik.md) | Altyapı, Kimlik Doğrulama ve Ön Yüz Şablonları | 8–14 | 2 | §6 (F-01, F-02), §7, §10, §11, §15 (rıza) | Gate 3a (Gün 14): çalışan kimlik modülü demosu |
| [4](faz-4-ilan-moderasyon.md) | İlan Yaşam Döngüsü ve Moderasyon | 15–18 | 3 | §6 (F-03, F-04, F-09, F-11, F-12), §8 (UC-07…10, 12), §14 (R-01, R-03) | Ara kontrol (Gün 17): onay akışı çalışıyor mu? |
| [5](faz-5-esleme-bildirim-bagis.md) | Eşleştirme, Bildirim, Bağış Takibi ve Veri Hakları | 18–21 | 3 | §6 (F-05…F-08, F-10), §8 (UC-04…06, 11, 13), §15 | Gate 3b (Gün 21): uçtan uca prototip |
| [6](faz-6-guvenlik-test.md) | Güvenlik, Performans, Erişilebilirlik ve Kullanılabilirlik Testleri | 22–25 | 4 | §6 (N-kodları), §7, §14, §15, §16 | Gate 4 (Gün 25): ölçütler karşılandı mı? |
| [7](faz-7-rapor-sunum-teslim.md) | Rapor Finali, Dokümantasyon, Sunum ve Teslim | 25–28 | 4 | §1–19 (tüm belgenin son hâli) | Teslim (Gün 28) |

> Faz 4 ve 5 Gün 18'de, Faz 6 ve 7 Gün 25'te kısmen örtüşür; farklı kişilerin görevleri olduğu için paralel yürür.

## 2. Hafta hafta bakış

| Hafta | Günler | Fazlar | Haftanın çıktısı (rapor §12 ile uyumlu) |
|---|---|---|---|
| 1 | 1–7 | Faz 1, 2 | Gereksinim Dokümanı, UML Use Case, Detaylı ER, UI Mockup Seti |
| 2 | 8–14 | Faz 3 | Çalışan Flask sunucusu, SQLite, kimlik doğrulama ve profil modülü |
| 3 | 15–21 | Faz 4, 5 | Uçtan uca ilan onayı, bildirim motoru, bağış takip paneli |
| 4 | 22–28 | Faz 6, 7 | Doğrulanmış prototip, test raporu, GitHub deposu, final rapor ve sunum |

## 3. İş yükü (tahmini saat / kişi)

| Hafta | Soykan | Caner | Not |
|---|---|---|---|
| 1 | 24,5 | 22,5 | Tasarım ağırlıklı; Sprint 1 taslağı hazır olduğu için gerçek yük daha düşük olabilir |
| 2 | 21 | 19,5 | Soykan arka uç, Caner şablonlar |
| 3 | 35 | 34,5 | **Kritik hafta**: en yoğun iki faz üst üste |
| 4 | 34 | 33 | Test + rapor; Gün 25–28 sıkışık |
| **Toplam** | **114,5** | **109,5** | |

Saatler tahmindir. **Hafta 3 ve 4 kişi başı yaklaşık 34–35 saat tutuyor; ders yükünün yanında bu ağır.** Takvimin gerçekçi olması için kesinti listesi (§4) baştan planın parçası sayılmalı; Hafta 1'deki hazır taslaklar sayesinde Hafta 1–2'de kazanılan zaman Hafta 3'e aktarılabilir.

## 4. Kesinti listesi (zaman yetmezse, bu sırayla)

1. **C (Could) maddeler:** T.C. kimlik benzeri sayı uyarısı (UC-07 A2), 5 ardışık hatada bekleme (UC-02 A3), isteğe bağlı EMAIL bildirim kanalı.
2. F-12 ilanlarım sayfasını sadeleştir (yalnızca liste + kapat düğmesi).
3. UC-12 denetim günlüğü filtrelerini çıkar (yalnızca son 50 kayıt).
4. Mockup'taki 4 ek ekranı (F2-03) yalnızca basit şablonla çöz.

**Asla kesilmeyecekler:** F-01…F-06, F-09, KVKK onayı, yönetici onayı, tıbbi uyarı metinleri, RBAC ve parola hash'i.

## 5. Rapor bölümü → faz eşlemesi (tüm belge)

| Rapor bölümü | Yazılır / tasarlanır | Uygulanır / doğrulanır | Final |
|---|---|---|---|
| §1 Proje tanıtımı, ekip | Faz 1 | — | Faz 7 |
| §2 Problem, literatür | Faz 1 | — | Faz 7 |
| §3 Gerekçe, fayda | Faz 1 | — | Faz 7 |
| §4 Paydaşlar | Faz 1 | — | Faz 7 |
| §5 Kapsam, tıbbi sınır | Faz 1 | Faz 5 (uyarı metinleri) | Faz 7 |
| §6 Gereksinimler | Faz 1 | Faz 3–5 (uygulama), Faz 6 (N-kodları) | Faz 7 |
| §7 Rol ve yetki matrisi | Faz 1–2 | Faz 3 (dekoratörler), Faz 6 (yetki testi) | Faz 7 |
| §8 Use Case | Faz 2 | Faz 4–5 | Faz 7 |
| §9 Arayüz taslakları | Faz 2 | Faz 3–5 | Faz 7 (gerçek ekranlar) |
| §10 Veritabanı, ER | Faz 2 | Faz 3 | Faz 7 (sözlük eşitleme) |
| §11 Teknoloji yığını | Faz 2 | Faz 3 | Faz 7 |
| §12 Plan ve Gantt | Faz 2 | Her fazın sonunda ilerleme notu | Faz 7 (planlanan–gerçekleşen) |
| §13 Maliyet | — | — | Faz 7 |
| §14 Risk analizi | Faz 1 | Faz 3–6 (önlemler) | Faz 7 (son durum) |
| §15 KVKK ve etik | Faz 2 | Faz 3, 5 (rıza, silme), Faz 6 | Faz 7 |
| §16 Başarı ölçütleri | Faz 1 | Faz 6 (ölçüm) | Faz 7 |
| §17 Gelecek geliştirmeler | — | — | Faz 7 |
| §18 Sonuç | — | — | Faz 7 |
| §19 Kaynakça | Faz 1 | Her faz | Faz 7 (APA) |

## 6. Risk → faz eşlemesi (rapor §14)

| Risk | Önlem nerede devreye girer |
|---|---|
| R-01 Asılsız ilan | Faz 1 (K1–K5), Faz 4 (onay kuyruğu) |
| R-02 Hatalı kan grubu beyanı | Faz 3 (beyandır notu), Faz 5 (bildirim metni) |
| R-03 Güncel olmayan ilan | Faz 2 (şema), Faz 4 (TTL ve 'karşılandı') |
| R-04 Veri ihlali | Faz 3 (hash, CSRF), Faz 5 (silme), Faz 6 (RBAC, enjeksiyon testi) |
| R-05 Gönüllü azlığı | Faz 6 (≥ 20 test gönüllüsü), Faz 7 (yol haritası) |

## 7. Kapılar ve haftalık ritim

| Kapı | Faz | Soru |
|---|---|---|
| Gate 1 | Faz 1 | gereksinimler dondu mu? |
| Gate 2 | Faz 2 | tasarım dondu mu? |
| Gate 3a | Faz 3 | çalışan kimlik modülü demosu |
| Ara kontrol | Faz 4 | onay akışı çalışıyor mu? |
| Gate 3b | Faz 5 | uçtan uca prototip |
| Gate 4 | Faz 6 | ölçütler karşılandı mı? |
| Teslim | Faz 7 | Teslim (Gün 28) |

**Ritim:** her gün 15 dakika "dün / bugün / engel"; her hafta sonu (Gün 7, 14, 21, 28) 1 saatlik demo ve plan güncellemesi. Bir görev planlanan süreyi %50'den fazla aşarsa aynı gün kesinti listesine bakılır.

## 8. Girdi dosyaları

- `KanDostum_Sprint1_Teslim_Dosyasi.docx` — Faz 1 ve 2'nin taslak çıktıları
- `kandostum_schema.sql` — doğrulanmış şema, eşleştirme ve süre sonu sorguları (Faz 2, 3, 5)
