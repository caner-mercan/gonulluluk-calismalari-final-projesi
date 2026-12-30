"""Komut satırı: flask seed | create-admin | reset-password | expire-calls"""
from datetime import date, timedelta

import click
from flask import current_app
from sqlalchemy import func, select

from .extensions import db
from .models import AcilCagri, BagisKaydi, Kullanici, utcnow
from .services import eslesen_gonullulere_bildir, suresi_dolanlari_kapat

SEED_PAROLA = "Deneme1234"  # yalnızca geliştirme verisi içindir


def register_cli(app):
    @app.cli.command("seed")
    @click.option("--zorla", is_flag=True, help="Yayın ortamında da çalıştır (önerilmez).")
    def seed(zorla):
        """Geliştirme için örnek veri: 1 yönetici, 3 gönüllü, 1 talep sahibi, 5 ilan."""
        if current_app.config["APP_ENV"] == "production" and not zorla:
            raise click.ClickException("Yayın ortamında seed çalışmaz. Yönetici için: flask create-admin")
        if db.session.scalar(select(func.count()).select_from(Kullanici)):
            raise click.ClickException("Veritabanı boş değil; seed yalnızca boş veritabanında çalışır.")

        simdi = utcnow()

        def kisi(ad, eposta, sehir, kan, rol="gonullu", izin=True):
            k = Kullanici(
                ad_soyad=ad, eposta=eposta, sehir=sehir, kan_grubu=kan, rol=rol,
                bildirim_izni=izin, kvkk_onay_tarihi=simdi,
            )
            k.set_password(SEED_PAROLA)
            db.session.add(k)
            return k

        kisi("Yönetici Örnek", "yonetici@kandostum.test", "Bartın", "0+", rol="yonetici", izin=False)
        g1 = kisi("Ahmet Yılmaz", "ahmet@kandostum.test", "Bartın", "A+")
        kisi("Ayşe Demir", "ayse@kandostum.test", "Bartın", "0+")
        kisi("Mehmet Kaya", "mehmet@kandostum.test", "Zonguldak", "A+")
        sahip = kisi("Elif Şahin", "elif@kandostum.test", "Bartın", "B+", rol="talep_sahibi")
        db.session.flush()

        aktif = AcilCagri(
            olusturan_id=sahip.kullanici_id, sehir="Bartın", kan_grubu="A+",
            kurum_adi="Bartın Devlet Hastanesi", iletisim="0378 000 00 00",
            aciklama="Örnek ilan (seed).", durum="aktif",
            olusturma_tarihi=simdi - timedelta(minutes=14), son_gecerlilik=simdi + timedelta(hours=24),
        )
        bekleyen = AcilCagri(
            olusturan_id=sahip.kullanici_id, sehir="Zonguldak", kan_grubu="0+",
            kurum_adi="Zonguldak Bülent Ecevit Üniversitesi Hastanesi", iletisim="0372 000 00 00",
            aciklama="Onay bekleyen örnek ilan (seed).", durum="incelemede",
            olusturma_tarihi=simdi - timedelta(minutes=3), son_gecerlilik=simdi + timedelta(hours=24),
        )
        gecmis = [
            AcilCagri(
                olusturan_id=sahip.kullanici_id, sehir="Bartın", kan_grubu=kan, kurum_adi="Bartın Devlet Hastanesi",
                iletisim="0378 000 00 00", aciklama=f"Geçmiş örnek ilan ({durum}).", durum=durum,
                olusturma_tarihi=simdi - timedelta(days=gun), son_gecerlilik=simdi - timedelta(days=gun - 1),
            )
            for durum, kan, gun in (("karsilandi", "0+", 9), ("iptal", "A+", 6), ("reddedildi", "B-", 4))
        ]
        db.session.add_all([aktif, bekleyen, *gecmis])
        db.session.flush()
        db.session.add(BagisKaydi(
            kullanici_id=g1.kullanici_id, bagis_tarihi=date.today() - timedelta(days=105),
            bagis_noktasi="Kızılay Bartın Kan Bağış Noktası",
        ))
        bildirim = eslesen_gonullulere_bildir(aktif.cagri_id)
        db.session.commit()
        click.echo(
            f"Seed tamam: 5 kullanıcı, 5 ilan (aktif, incelemede, karşılandı, iptal, reddedildi), {bildirim} bildirim. "
            f"Geliştirme parolası (hepsi): {SEED_PAROLA}  (yayında kullanma)"
        )

    @app.cli.command("yuk-verisi")
    @click.option("--kullanici", default=100, show_default=True, help="Üretilecek kullanıcı sayısı")
    @click.option("--kayit", default=1000, show_default=True, help="Üretilecek toplam ilan+bildirim+bağış kaydı")
    @click.option("--zorla", is_flag=True, help="Boş olmayan veritabanında da çalıştır")
    def yuk_verisi(kullanici, kayit, zorla):
        """Performans testi için rastgele (ama tekrarlanabilir) veri üretir. Yayın ortamında çalışmaz."""
        import random

        if current_app.config["APP_ENV"] == "production":
            raise click.ClickException("Yayın ortamında yük verisi üretilmez.")
        if not zorla and db.session.scalar(select(func.count()).select_from(Kullanici)):
            raise click.ClickException("Veritabanı boş değil (--zorla ile devam edebilirsin).")
        from .models import Bildirim
        from .sabitler import KAN_GRUPLARI

        rng = random.Random(42)
        simdi = utcnow()
        sehirler = ["Bartın", "Zonguldak", "Karabük", "Kastamonu", "Düzce"]
        # Aynı parola özeti tüm sahte hesaplarda kullanılır (üretim süresini kısaltır)
        ornek = Kullanici(ad_soyad="x", eposta="x@x", sehir="Bartın", kan_grubu="A+")
        ornek.set_password(SEED_PAROLA)
        hash_degeri = ornek.sifre_hash

        yonetici = Kullanici(ad_soyad="Yük Yönetici", eposta="yuk-yonetici@kandostum.test", sehir="Bartın",
                             kan_grubu="0+", rol="yonetici", kvkk_onay_tarihi=simdi, sifre_hash=hash_degeri)
        db.session.add(yonetici)
        kullanicilar = []
        for i in range(kullanici):
            rol = "talep_sahibi" if i % 10 == 0 else "gonullu"
            k = Kullanici(ad_soyad=f"Yük Kullanıcı {i}", eposta=f"yuk{i}@kandostum.test", sehir=rng.choice(sehirler),
                          kan_grubu=rng.choice(KAN_GRUPLARI), rol=rol, bildirim_izni=rng.random() < 0.8,
                          kvkk_onay_tarihi=simdi, sifre_hash=hash_degeri)
            kullanicilar.append(k)
        db.session.add_all(kullanicilar)
        db.session.flush()
        sahipler = [k for k in kullanicilar if k.rol == "talep_sahibi"] or [yonetici]
        gonulluler = [k for k in kullanicilar if k.rol == "gonullu"]

        n_ilan, n_bagis = int(kayit * 0.35), int(kayit * 0.25)
        durumlar = ["aktif"] * 3 + ["karsilandi"] * 3 + ["iptal", "reddedildi", "suresi_doldu", "incelemede"]
        ilanlar = []
        for i in range(n_ilan):
            durum = rng.choice(durumlar)
            basla = simdi - timedelta(hours=rng.randint(1, 24 * 60))
            bitis = simdi + timedelta(hours=rng.randint(1, 48)) if durum in ("aktif", "incelemede") else basla + timedelta(hours=24)
            ilanlar.append(AcilCagri(
                olusturan_id=rng.choice(sahipler).kullanici_id, sehir=rng.choice(sehirler), kan_grubu=rng.choice(KAN_GRUPLARI),
                kurum_adi=f"Hastane-{rng.randint(1, 40)}", iletisim="0378 000 00 00", aciklama=f"Yük verisi {i}",
                durum=durum, olusturma_tarihi=basla, son_gecerlilik=bitis))
        db.session.add_all(ilanlar)
        db.session.flush()
        for i in range(n_bagis):
            db.session.add(BagisKaydi(kullanici_id=rng.choice(gonulluler).kullanici_id,
                                      bagis_tarihi=date.today() - timedelta(days=rng.randint(0, 900)),
                                      bagis_noktasi=f"Nokta-{rng.randint(1, 15)}"))
        cift = set()
        hedef = kayit - n_ilan - n_bagis
        while len(cift) < hedef and len(cift) < len(ilanlar) * len(gonulluler):
            cift.add((rng.choice(gonulluler).kullanici_id, rng.choice(ilanlar).cagri_id))
        db.session.add_all(Bildirim(kullanici_id=u, cagri_id=c, okundu=rng.random() < 0.5) for u, c in cift)
        db.session.commit()
        click.echo(f"Yük verisi: {kullanici + 1} kullanıcı, {n_ilan} ilan, {n_bagis} bağış, {len(cift)} bildirim. "
                   f"Giriş parolası (hepsi): {SEED_PAROLA}")

    @app.cli.command("create-admin")
    @click.option("--eposta", prompt="Yönetici e-postası")
    @click.option("--ad-soyad", prompt="Ad soyad")
    @click.option("--sehir", prompt="Şehir", default="Bartın", show_default=True)
    @click.option("--kan-grubu", prompt="Kan grubu (ör. A+)", default="0+", show_default=True)
    @click.password_option("--parola", prompt="Parola (en az 10 karakter)", confirmation_prompt=True)
    def create_admin(eposta, ad_soyad, sehir, kan_grubu, parola):
        """Yönetici hesabı oluşturur. Parola komut satırında görünmez, depoya girmez."""
        eposta = eposta.strip().lower()
        if len(parola) < 10:
            raise click.ClickException("Yönetici parolası en az 10 karakter olmalı.")
        if db.session.query(Kullanici.kullanici_id).filter_by(eposta=eposta).first():
            raise click.ClickException("Bu e-posta ile zaten bir hesap var.")
        k = Kullanici(
            ad_soyad=ad_soyad.strip(), eposta=eposta, sehir=sehir.strip(),
            kan_grubu=kan_grubu.strip(), rol="yonetici", bildirim_izni=False,
            kvkk_onay_tarihi=utcnow(),
        )
        k.set_password(parola)
        db.session.add(k)
        db.session.commit()
        click.echo(f"Yönetici oluşturuldu: {eposta}")

    @app.cli.command("reset-password")
    @click.option("--eposta", prompt="Kullanıcının e-postası")
    @click.password_option("--parola", prompt="Yeni parola (en az 10 karakter)", confirmation_prompt=True)
    def reset_password(eposta, parola):
        """Parolasını unutan kullanıcıya yeni parola belirler. Önce kişinin hesap sahibi olduğunu doğrula."""
        if len(parola) < 10:
            raise click.ClickException("Parola en az 10 karakter olmalı.")
        k = db.session.query(Kullanici).filter_by(eposta=eposta.strip().lower()).first()
        if k is None:
            raise click.ClickException("Bu e-posta ile hesap bulunamadı.")
        k.set_password(parola)
        db.session.commit()
        click.echo("Parola güncellendi.")

    @app.cli.command("expire-calls")
    def expire_calls():
        """Süresi dolan ilanları kapatır (zamanlanmış görev olarak çalıştırılır)."""
        sayi = suresi_dolanlari_kapat()
        db.session.commit()
        click.echo(f"{sayi} ilan süresi doldu olarak işaretlendi.")

    @app.cli.command("sure-sonu")
    def sure_sonu():
        """Süresi dolan aktif ilanları 'suresi_doldu' yapar (zamanlanmış görev olarak da çalıştırılır)."""
        sayi = suresi_dolanlari_kapat()
        db.session.commit()
        click.echo(f"{sayi} ilan süresi doldu olarak işaretlendi.")
