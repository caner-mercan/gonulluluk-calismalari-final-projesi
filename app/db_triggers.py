"""yonetici_log salt-ekleme koruması. SQLite ve PostgreSQL için ayrı sözdizimi.

Tek istisna: ilan silinince FK kuralı (ON DELETE SET NULL) hedef_cagri_id'yi NULL yapar.
Başka hiçbir sütun değişemez; satır silinemez.
"""
MESAJ = "yonetici_log salt eklemelidir"

SQLITE_KUR = [
    f"""CREATE TRIGGER trg_log_no_update BEFORE UPDATE ON yonetici_log
WHEN NOT (
    NEW.hedef_cagri_id IS NULL AND OLD.hedef_cagri_id IS NOT NULL
    AND NEW.log_id = OLD.log_id AND NEW.yonetici_id = OLD.yonetici_id
    AND NEW.islem_turu = OLD.islem_turu AND NEW.islem_detayi IS OLD.islem_detayi
    AND NEW.islem_tarihi = OLD.islem_tarihi
)
BEGIN SELECT RAISE(ABORT, '{MESAJ}'); END""",
    f"""CREATE TRIGGER trg_log_no_delete BEFORE DELETE ON yonetici_log
BEGIN SELECT RAISE(ABORT, '{MESAJ}'); END""",
]
SQLITE_KALDIR = [
    "DROP TRIGGER IF EXISTS trg_log_no_update",
    "DROP TRIGGER IF EXISTS trg_log_no_delete",
]

PG_KUR = [
    f"""CREATE OR REPLACE FUNCTION yonetici_log_salt_ekleme() RETURNS trigger AS $$
BEGIN
  IF TG_OP = 'UPDATE'
     AND NEW.hedef_cagri_id IS NULL AND OLD.hedef_cagri_id IS NOT NULL
     AND NEW.log_id = OLD.log_id AND NEW.yonetici_id = OLD.yonetici_id
     AND NEW.islem_turu = OLD.islem_turu
     AND NEW.islem_detayi IS NOT DISTINCT FROM OLD.islem_detayi
     AND NEW.islem_tarihi = OLD.islem_tarihi THEN
    RETURN NEW;
  END IF;
  RAISE EXCEPTION '{MESAJ}';
END;
$$ LANGUAGE plpgsql""",
    """CREATE TRIGGER trg_log_no_update BEFORE UPDATE ON yonetici_log
FOR EACH ROW EXECUTE FUNCTION yonetici_log_salt_ekleme()""",
    """CREATE TRIGGER trg_log_no_delete BEFORE DELETE ON yonetici_log
FOR EACH ROW EXECUTE FUNCTION yonetici_log_salt_ekleme()""",
]
PG_KALDIR = [
    "DROP TRIGGER IF EXISTS trg_log_no_update ON yonetici_log",
    "DROP TRIGGER IF EXISTS trg_log_no_delete ON yonetici_log",
    "DROP FUNCTION IF EXISTS yonetici_log_salt_ekleme()",
]


def create_statements(dialect: str):
    return {"sqlite": SQLITE_KUR, "postgresql": PG_KUR}.get(dialect, [])


def drop_statements(dialect: str):
    return {"sqlite": SQLITE_KALDIR, "postgresql": PG_KALDIR}.get(dialect, [])
