# KanDostum — Canlıya Alma Rehberi (Faz 7)

Seçilen kurulum (ücretsiz, kredi kartı gerektirmeyen): **Render** (uygulama) + **Neon** (PostgreSQL) + **GitHub Actions** (süre sonu görevi).
Ücretsiz plan limitleri Aralık 2026 itibarıyla geçerlidir ve değişebilir; kayıt olurken sitelerdeki güncel koşullara bak.

## Neden bu üçlü?

| Parça | Neden | Bilinmesi gereken sınır |
|---|---|---|
| Render web servisi (ücretsiz) | Depodaki `Dockerfile` ve `render.yaml` ile tek tıkla kurulur, HTTPS otomatik | **15 dk istek gelmezse uyur**, ilk istek ~1 dk sürer. Ayda 750 saat. SSH ve zamanlanmış görev yok |
| Neon Postgres (ücretsiz) | Süresi dolmaz (Render'ın ücretsiz Postgres'i 30 günde biter), 1 GB, kart gerekmez | Boştayken uyur, ilk bağlantı birkaç sn gecikir; ayda 100 CU-saat, aşılırsa o ay askıya alınır (veri silinmez) |
| GitHub Actions | Render ücretsiz planında cron yok; `flask expire-calls` 15 dakikada bir çalışır | Depo 60 gün hareketsiz kalırsa GitHub zamanlanmış işleri durdurur |

**Demo/kullanıcı testi öncesi:** siteyi 2 dakika önce bir kez aç (uyandırma). Gerçek bir hizmet olarak çalışacaksa Render'ın ücretli planı (uyumaz) gerekir.

## Adımlar (hesapları sen açıyorsun; parolaları ve adresleri kimseyle, bana da, paylaşma)

### 1. Neon veritabanı
1. https://neon.com adresinde GitHub ile kayıt ol → **New project** (bölge: Frankfurt/Avrupa, Postgres 16 veya üstü).
2. Proje panelinde **Connect** → bağlantı adresini kopyala (`postgresql://…neon.tech/…?sslmode=require`). Bu adres bir **gizli bilgidir**.

### 2. Render web servisi
1. https://render.com → GitHub ile kayıt ol, GitHub'a bu repoya erişim izni ver.
2. **New → Blueprint** → bu repoyu seç. Render `render.yaml` dosyasını okur; servis adı `kandostum`, plan `free`.
3. `DATABASE_URL` sorulunca Neon adresini **Render'ın kendi alanına** yapıştır. `SECRET_KEY` otomatik üretilir.
4. Deploy bitince adres `https://kandostum-….onrender.com` olur. `/saglik` adresi `{"durum":"ok"}` dönmeli.
   Her açılışta `flask db upgrade` çalışır; tablolar ilk açılışta kendiliğinden kurulur.

### 3. İlk yönetici hesabı (Render ücretsiz planında SSH yok → kendi bilgisayarından)
```bash
git clone <repo> && cd <repo> && pip install -r requirements.txt
export DATABASE_URL='<Neon adresi>'   # Windows PowerShell: $env:DATABASE_URL='...'
export FLASK_APP=wsgi.py APP_ENV=development
flask create-admin                    # e-posta, ad, şehir, kan grubu ve parolayı sorar
```
Parolayı komut satırında sen yaz; kimseyle paylaşma. İş bitince terminali kapat (ortam değişkeni silinir).
Bilgisayarında Python yoksa: GitHub'da repoda **Code → Codespaces** ile aynı komutları çalıştırabilirsin.

### 4. Süre sonu görevi (GitHub Actions)
Repo → **Settings → Secrets and variables → Actions**:
- *Secrets* → **New repository secret**: `DATABASE_URL` = Neon adresi.
- *Variables* → **New repository variable**: `SURE_SONU_AKTIF` = `1`.
Sonra **Actions → sure-sonu-gorevi → Run workflow** ile bir kez elle çalıştır; "… ilan süresi doldu olarak işaretlendi." yazmalı.
Bu görev çalışmasa bile süresi dolan ilanlar listelerde görünmez; görev yalnızca durumu "suresi_doldu" yapar.

### 5. Parola yenileme e-postası (Brevo)
Render ücretsiz planı SMTP'yi engellediği için e-posta Brevo'nun web API'siyle gönderilir (ücretsiz plan: günde 300 e-posta).
1. https://www.brevo.com adresinde ücretsiz hesap aç. **Settings → Senders, Domains, IPs → Senders** bölümünden gönderen adresini ekle ve gelen kodla doğrula.
2. Hesap ayarlarındaki API anahtarları bölümünden yeni anahtar oluştur. Bu bir **gizli bilgidir**; sohbete veya GitHub'a yazma.
3. Render → kandostum → **Environment**: `BREVO_API_KEY`, `EPOSTA_GONDEREN` (doğruladığın adres), `UYGULAMA_URL` = `https://kandostum.onrender.com`. Kaydet.
4. Girişte **Parolamı unuttum** ile kendi hesabında dene; gelmezse spam klasörüne, sonra Render **Logs** bölümüne bak.

Gmail gibi ücretsiz bir adres kullanılırsa Brevo gönderen adresini kendi adresiyle değiştirir ve e-posta spam'e düşebilir.

### 6. Yedek
```bash
export DATABASE_URL='<Neon adresi>'            # PowerShell: $env:DATABASE_URL='...'
python scripts/yedek.py al                      # yedekler/ klasörüne yazar
export HEDEF_DATABASE_URL='<BOŞ bir veritabanı>' # canlı adresi yazma
python scripts/yedek.py yukle yedekler/<dosya>
```
Bilgisayarda PostgreSQL istemci araçları (sunucuyla aynı veya daha yeni sürüm) kurulu olmalı. Yedek kişisel veri içerir; paylaşma.

### 7. Canlı kontrol listesi
- [ ] `/saglik` 200 · [ ] kayıt → giriş → çıkış · [ ] yönetici girişi
- [ ] Talep sahibi ilan açar → yönetici onaylar → eşleşen gönüllüde bildirim görünür
- [ ] Telefonda (Chrome/Safari) açılıyor, adres çubuğunda kilit simgesi var
- [ ] Çerezler `Secure` (tarayıcı geliştirici araçları → Application → Cookies)
- [ ] Yanlış parolayı 5 kez dene → 6. denemede "Çok fazla başarısız deneme" mesajı (IP sınırı vekil arkasında doğru çalışıyor demek)
- [ ] Neon panelinde tablolar görünüyor; yeniden deploy sonrası kayıtlar duruyor
- [ ] KVKK metnindeki veri sorumlusu bilgisini doldur (taslaktır!)

## Sık sorunlar

| Belirti | Neden / çözüm |
|---|---|
| Site açılmıyor / çok yavaş | Uyuyor; ~1 dk bekle |
| Açılışta `Yayın yapılandırması eksik` | `SECRET_KEY` veya `DATABASE_URL` Render'da tanımlı değil |
| Veritabanı hatası ilk istekte | Neon uyanıyor; yenile (uygulama `pool_pre_ping` kullanır) |
| Herkes "çok fazla deneme" alıyor | `GUVENILIR_PROXY_SAYISI` 1 olmalı (render.yaml'da ayarlı) |
| Parola yenileme e-postası gitmiyor | 5. adımdaki üç ayarı ve Brevo'daki gönderen doğrulamasını kontrol et |
| İlan bildirim e-postası gitmiyor | `EPOSTA_BILDIRIM=1` olmalı; alıcının profilinde hem bildirim hem e-posta izni açık, şehir ve kan grubu ilanla aynı olmalı. Brevo ücretsiz planı günde 300 e-posta gönderir |
