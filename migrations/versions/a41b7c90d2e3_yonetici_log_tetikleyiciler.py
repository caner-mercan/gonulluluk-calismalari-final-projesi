"""yonetici_log salt-ekleme tetikleyicileri (SQLite ve PostgreSQL)

Revision ID: a41b7c90d2e3
Revises: c8e2d556f11e
Create Date: 2026-12-16 15:00:00

Not: SQL bu dosyaya gömülüdür (geçmiş migration'lar sonradan değişmesin diye).
"""
from alembic import op

revision = "a41b7c90d2e3"
down_revision = "c8e2d556f11e"
branch_labels = None
depends_on = None

SQLITE_KUR = ["CREATE TRIGGER trg_log_no_update BEFORE UPDATE ON yonetici_log\nWHEN NOT (\n    NEW.hedef_cagri_id IS NULL AND OLD.hedef_cagri_id IS NOT NULL\n    AND NEW.log_id = OLD.log_id AND NEW.yonetici_id = OLD.yonetici_id\n    AND NEW.islem_turu = OLD.islem_turu AND NEW.islem_detayi IS OLD.islem_detayi\n    AND NEW.islem_tarihi = OLD.islem_tarihi\n)\nBEGIN SELECT RAISE(ABORT, 'yonetici_log salt eklemelidir'); END", "CREATE TRIGGER trg_log_no_delete BEFORE DELETE ON yonetici_log\nBEGIN SELECT RAISE(ABORT, 'yonetici_log salt eklemelidir'); END"]
SQLITE_KALDIR = ['DROP TRIGGER IF EXISTS trg_log_no_update', 'DROP TRIGGER IF EXISTS trg_log_no_delete']
PG_KUR = ["CREATE OR REPLACE FUNCTION yonetici_log_salt_ekleme() RETURNS trigger AS $$\nBEGIN\n  IF TG_OP = 'UPDATE'\n     AND NEW.hedef_cagri_id IS NULL AND OLD.hedef_cagri_id IS NOT NULL\n     AND NEW.log_id = OLD.log_id AND NEW.yonetici_id = OLD.yonetici_id\n     AND NEW.islem_turu = OLD.islem_turu\n     AND NEW.islem_detayi IS NOT DISTINCT FROM OLD.islem_detayi\n     AND NEW.islem_tarihi = OLD.islem_tarihi THEN\n    RETURN NEW;\n  END IF;\n  RAISE EXCEPTION 'yonetici_log salt eklemelidir';\nEND;\n$$ LANGUAGE plpgsql", 'CREATE TRIGGER trg_log_no_update BEFORE UPDATE ON yonetici_log\nFOR EACH ROW EXECUTE FUNCTION yonetici_log_salt_ekleme()', 'CREATE TRIGGER trg_log_no_delete BEFORE DELETE ON yonetici_log\nFOR EACH ROW EXECUTE FUNCTION yonetici_log_salt_ekleme()']
PG_KALDIR = ['DROP TRIGGER IF EXISTS trg_log_no_update ON yonetici_log', 'DROP TRIGGER IF EXISTS trg_log_no_delete ON yonetici_log', 'DROP FUNCTION IF EXISTS yonetici_log_salt_ekleme()']


def _calistir(ifadeler):
    for ifade in ifadeler:
        op.execute(ifade)


def upgrade():
    ad = op.get_bind().dialect.name
    if ad == "sqlite":
        _calistir(SQLITE_KUR)
    elif ad == "postgresql":
        _calistir(PG_KUR)


def downgrade():
    ad = op.get_bind().dialect.name
    if ad == "sqlite":
        _calistir(SQLITE_KALDIR)
    elif ad == "postgresql":
        _calistir(PG_KALDIR)
