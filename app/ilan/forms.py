import re

from flask_wtf import FlaskForm
from wtforms import BooleanField, SelectField, StringField, TextAreaField
from wtforms.fields import SelectChoice
from wtforms.validators import DataRequired, Length, Regexp, ValidationError

from ..auth.forms import IL_SECENEKLERI, KAN_SECENEKLERI, TELEFON_RE, _strip
from ..sabitler import GECERLILIK_SAATLERI

SURE_SECENEKLERI = [SelectChoice(str(s), f"{s} saat") for s in GECERLILIK_SAATLERI]


def kisisel_veri_yok(form, alan):
    """K3: açıklamada telefon veya T.C. kimlik no (11 ardışık rakam) bulunmamalı.

    Açıklamayı giriş yapan herkes görür; telefon yalnızca eşleşenlere gösterilen iletişim alanına yazılmalıdır.
    """
    metin = re.sub(r"[\s()\-.]", "", alan.data or "")
    if re.search(r"(?<!\d)(?:0|\+?90)[2-5]\d{9}(?!\d)|(?<!\d)5\d{9}(?!\d)", metin):
        raise ValidationError("Telefon numarasını açıklamaya değil, yukarıdaki iletişim telefonu alanına yaz.")
    if re.search(r"(?<!\d)\d{11}(?!\d)", metin):
        raise ValidationError("Açıklamada T.C. kimlik numarası gibi kişisel veri olmamalı.")


class IlanForm(FlaskForm):
    kurum_adi = StringField(
        "Hastane / kan merkezi", filters=[_strip],
        validators=[DataRequired("Kurum adı gerekli."), Length(3, 150, "Kurum adı 3–150 karakter olmalı.")],
    )
    sehir = SelectField("Şehir", choices=IL_SECENEKLERI, validators=[DataRequired("Şehir seç.")])
    kan_grubu = SelectField("Gereken kan grubu", choices=KAN_SECENEKLERI, validators=[DataRequired("Kan grubu seç.")])
    iletisim = StringField(
        "İletişim telefonu", filters=[_strip],
        validators=[
            DataRequired("İletişim telefonu gerekli."),
            Regexp(TELEFON_RE, message="Telefon yalnızca rakam, +, boşluk, ( ) ve - içerebilir (7–20 karakter)."),
        ],
    )
    aciklama = TextAreaField(
        "Açıklama (isteğe bağlı)", filters=[_strip],
        validators=[Length(max=500, message="Açıklama en fazla 500 karakter olabilir."), kisisel_veri_yok],
    )
    gecerlilik_saat = SelectField("Geçerlilik süresi", choices=SURE_SECENEKLERI, default="24",
                                  validators=[DataRequired("Süre seç.")])
    onay = BooleanField(
        "Bilgilerin doğru olduğunu; hasta adı, tanı veya T.C. kimlik no gibi kişisel/sağlık verisi yazmadığımı onaylıyorum.",
        validators=[DataRequired("Devam etmek için onay vermelisin.")],
    )


class RedForm(FlaskForm):
    gerekce = TextAreaField(
        "Red gerekçesi", filters=[_strip],
        validators=[DataRequired("Red gerekçesi zorunlu."), Length(5, 500, "Gerekçe 5–500 karakter olmalı.")],
    )
