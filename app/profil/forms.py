from flask_wtf import FlaskForm
from wtforms import BooleanField, SelectField, StringField
from wtforms.validators import DataRequired, Length, Optional, Regexp

from ..auth.forms import IL_SECENEKLERI, KAN_SECENEKLERI, TELEFON_RE, _strip


class ProfilForm(FlaskForm):
    ad_soyad = StringField(
        "Ad soyad", filters=[_strip],
        validators=[DataRequired("Ad soyad gerekli."), Length(2, 100, "Ad soyad 2–100 karakter olmalı.")],
    )
    telefon = StringField(
        "Telefon (isteğe bağlı)", filters=[_strip],
        validators=[Optional(), Regexp(TELEFON_RE, message="Telefon yalnızca rakam, +, boşluk, ( ) ve - içerebilir.")],
    )
    sehir = SelectField("Şehir", choices=IL_SECENEKLERI, validators=[DataRequired("Şehir seç.")])
    kan_grubu = SelectField("Kan grubu", choices=KAN_SECENEKLERI, validators=[DataRequired("Kan grubu seç.")])
    bildirim_izni = BooleanField("Şehrimde ve kan grubumda acil çağrı olursa uygulama içi bildirim almak istiyorum.")
    eposta_izni = BooleanField("Bu çağrıları e-posta ile de haber ver. (Yukarıdaki bildirim izni de açık olmalı.)")
