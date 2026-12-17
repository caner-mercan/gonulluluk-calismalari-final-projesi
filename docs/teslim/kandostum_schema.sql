PRAGMA foreign_keys = ON;

CREATE TABLE kullanicilar (
  kullanici_id     INTEGER PRIMARY KEY AUTOINCREMENT,
  ad_soyad         VARCHAR(100) NOT NULL,
  eposta           VARCHAR(150) NOT NULL UNIQUE,
  sifre_hash       VARCHAR(255) NOT NULL,
  telefon          VARCHAR(20),
  sehir            VARCHAR(60)  NOT NULL,
  kan_grubu        VARCHAR(5)   NOT NULL
                   CHECK (kan_grubu IN ('A+','A-','B+','B-','AB+','AB-','0+','0-')),
  rol              VARCHAR(20)  NOT NULL DEFAULT 'gonullu'
                   CHECK (rol IN ('gonullu','talep_sahibi','yonetici')),
  bildirim_izni    BOOLEAN      NOT NULL DEFAULT 0 CHECK (bildirim_izni IN (0,1)),
  kvkk_onay_tarihi DATETIME     NOT NULL,
  aktif_mi         BOOLEAN      NOT NULL DEFAULT 1 CHECK (aktif_mi IN (0,1)),
  kayit_tarihi     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_kullanici_eslestirme ON kullanicilar (sehir, kan_grubu);

CREATE TABLE acil_cagrilar (
  cagri_id         INTEGER PRIMARY KEY AUTOINCREMENT,
  olusturan_id     INTEGER REFERENCES kullanicilar(kullanici_id) ON DELETE SET NULL,
  sehir            VARCHAR(60)  NOT NULL,
  kan_grubu        VARCHAR(5)   NOT NULL
                   CHECK (kan_grubu IN ('A+','A-','B+','B-','AB+','AB-','0+','0-')),
  kurum_adi        VARCHAR(150) NOT NULL,
  iletisim         VARCHAR(100) NOT NULL,
  aciklama         TEXT,
  durum            VARCHAR(20)  NOT NULL DEFAULT 'incelemede'
                   CHECK (durum IN ('incelemede','aktif','karsilandi','iptal',
                                    'reddedildi','suresi_doldu')),
  ret_gerekcesi    TEXT,
  olusturma_tarihi DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  son_gecerlilik   DATETIME     NOT NULL,
  CHECK (son_gecerlilik > olusturma_tarihi)
);
CREATE INDEX idx_cagri_eslestirme ON acil_cagrilar (durum, sehir, kan_grubu);
CREATE INDEX idx_cagri_sure       ON acil_cagrilar (durum, son_gecerlilik);

CREATE TABLE bildirimler (
  bildirim_id      INTEGER PRIMARY KEY AUTOINCREMENT,
  kullanici_id     INTEGER NOT NULL REFERENCES kullanicilar(kullanici_id) ON DELETE CASCADE,
  cagri_id         INTEGER NOT NULL REFERENCES acil_cagrilar(cagri_id)   ON DELETE CASCADE,
  gonderim_tarihi  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  okundu           BOOLEAN  NOT NULL DEFAULT 0 CHECK (okundu IN (0,1)),
  kanal            VARCHAR(10) NOT NULL DEFAULT 'APP' CHECK (kanal IN ('APP','EMAIL')),
  UNIQUE (kullanici_id, cagri_id)
);

CREATE TABLE bagis_kayitlari (
  bagis_id         INTEGER PRIMARY KEY AUTOINCREMENT,
  kullanici_id     INTEGER NOT NULL REFERENCES kullanicilar(kullanici_id) ON DELETE CASCADE,
  bagis_tarihi     DATE     NOT NULL,
  bagis_noktasi    VARCHAR(150),
  aciklama_notu    VARCHAR(255),
  eklenme_tarihi   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_bagis_kullanici ON bagis_kayitlari (kullanici_id, bagis_tarihi DESC);

CREATE TABLE yonetici_log (
  log_id           INTEGER PRIMARY KEY AUTOINCREMENT,
  yonetici_id      INTEGER NOT NULL REFERENCES kullanicilar(kullanici_id) ON DELETE RESTRICT,
  hedef_cagri_id   INTEGER REFERENCES acil_cagrilar(cagri_id) ON DELETE SET NULL,
  islem_turu       VARCHAR(30) NOT NULL
                   CHECK (islem_turu IN ('ONAYLA','REDDET','IPTAL_ET','SIL','ESLESTIR')),
  islem_detayi     TEXT,
  islem_tarihi     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Günlük yalnızca-ekleme (append-only): güncelleme ve silme tetikleyicilerle engellenir.
CREATE TRIGGER trg_log_no_update BEFORE UPDATE ON yonetici_log
BEGIN SELECT RAISE(ABORT, 'yonetici_log salt eklemelidir'); END;
CREATE TRIGGER trg_log_no_delete BEFORE DELETE ON yonetici_log
BEGIN SELECT RAISE(ABORT, 'yonetici_log salt eklemelidir'); END;

-- UC-13: onaylanan ilan için eşleşen gönüllülere bildirim üret (mükerrer engelli)
INSERT OR IGNORE INTO bildirimler (kullanici_id, cagri_id)
SELECT k.kullanici_id, c.cagri_id
FROM   acil_cagrilar c
JOIN   kullanicilar  k
       ON  k.sehir = c.sehir AND k.kan_grubu = c.kan_grubu
WHERE  c.cagri_id = :cagri_id
  AND  c.durum = 'aktif'
  AND  k.bildirim_izni = 1 AND k.aktif_mi = 1
  AND  k.rol IN ('gonullu','talep_sahibi')
  AND  k.kullanici_id IS NOT c.olusturan_id;

-- UC-10: süresi dolan ilanları pasifleştir
UPDATE acil_cagrilar SET durum = 'suresi_doldu'
WHERE durum = 'aktif' AND son_gecerlilik <= datetime('now');
