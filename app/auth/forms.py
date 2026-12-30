import re

from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, SelectField, StringField
from wtforms.fields import SelectChoice
from wtforms.validators import DataRequired, EqualTo, Length, Optional, Regexp, ValidationError

from ..extensions import db
from ..models import Kullanici
from ..sabitler import ILLER, KAN_GRUPLARI, KAYIT_ROLLERI

EPOSTA_RE = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
TELEFON_RE = r"^[0-9+\s()\-]{7,20}$"


def _strip(deger):
    return deger.strip() if isinstance(deger, str) else deger


def _eposta(deger):
    return deger.strip().lower() if isinstance(deger, str) else deger


def parola_kurali(form, alan):
    p = alan.data or ""
    if not (re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]", p) and re.search(r"\d", p)):
        raise ValidationError("Parola en az bir harf ve bir rakam içermeli.")


IL_SECENEKLERI = [SelectChoice("", "Şehir seç")] + [SelectChoice(i, i) for i in ILLER]
KAN_SECENEKLERI = [SelectChoice("", "Kan grubu seç")] + [SelectChoice(k, k) for k in KAN_GRUPLARI]
ROL_SECENEKLERI = [SelectChoice(v, e) for v, e in KAYIT_ROLLERI]


class KayitForm(FlaskForm):
    ad_soyad = StringField(
        "Ad soyad", filters=[_strip],
        validators=[DataRequired("Ad soyad gerekli."), Length(2, 100, "Ad soyad 2–100 karakter olmalı.")],
    )
    eposta = StringField(
        "E-posta", filters=[_eposta],
        validators=[
            DataRequired("E-posta gerekli."),
            Length(max=150, message="E-posta en fazla 150 karakter olabilir."),
            Regexp(EPOSTA_RE, message="Geçerli bir e-posta adresi gir."),
        ],
    )
    sifre = PasswordField(
        "Parola",
        validators=[
            DataRequired("Parola gerekli."),
            Length(8, 128, "Parola 8–128 karakter olmalı."),
            parola_kurali,
        ],
    )
    sifre_tekrar = PasswordField(
        "Parola (tekrar)",
        validators=[DataRequired("Parolayı tekrar gir."), EqualTo("sifre", "Parolalar eşleşmiyor.")],
    )
    telefon = StringField(
        "Telefon (isteğe bağlı)", filters=[_strip],
        validators=[Optional(), Regexp(TELEFON_RE, message="Telefon yalnızca rakam, +, boşluk, ( ) ve - içerebilir.")],
    )
    sehir = SelectField("Şehir", choices=IL_SECENEKLERI, validators=[DataRequired("Şehir seç.")])
    kan_grubu = SelectField("Kan grubu", choices=KAN_SECENEKLERI, validators=[DataRequired("Kan grubu seç.")])
    rol = SelectField("Kayıt türü", choices=ROL_SECENEKLERI, validators=[DataRequired("Kayıt türü seç.")])
    bildirim_izni = BooleanField("Şehrimde ve kan grubumda acil çağrı olursa uygulama içi bildirim almak istiyorum.")
    eposta_izni = BooleanField("Bu çağrıları e-posta ile de haber ver. (Yukarıdaki bildirim izni de açık olmalı.)")
    kvkk_onay = BooleanField(
        "KVKK aydınlatma metnini okudum; kişisel verilerimin belirtilen amaçla işlenmesini kabul ediyorum.",
        validators=[DataRequired("Kayıt için KVKK onayı zorunludur.")],
    )

    def validate_eposta(self, alan):
        var = db.session.query(Kullanici.kullanici_id).filter_by(eposta=alan.data).first()
        if var:
            raise ValidationError("Bu e-posta ile zaten bir hesap var. Giriş yapmayı dene.")


class SifirlamaIstekForm(FlaskForm):
    eposta = StringField(
        "E-posta", filters=[_eposta],
        validators=[DataRequired("E-posta gerekli."), Length(max=150), Regexp(EPOSTA_RE, message="Geçerli bir e-posta adresi gir.")],
    )


class YeniParolaForm(FlaskForm):
    sifre = PasswordField(
        "Yeni parola",
        validators=[DataRequired("Parola gerekli."), Length(8, 128, "Parola 8–128 karakter olmalı."), parola_kurali],
    )
    sifre_tekrar = PasswordField(
        "Yeni parola (tekrar)",
        validators=[DataRequired("Parolayı tekrar gir."), EqualTo("sifre", "Parolalar eşleşmiyor.")],
    )


class GirisForm(FlaskForm):
    eposta = StringField("E-posta", filters=[_eposta], validators=[DataRequired("E-posta gerekli.")])
    sifre = PasswordField("Parola", validators=[DataRequired("Parola gerekli.")])
