from datetime import date, datetime

from flask_wtf import FlaskForm
from wtforms import DateField, StringField
from wtforms.validators import DataRequired, Length, ValidationError

from ..auth.forms import _strip
from ..zaman import bugun


class TarihAlani(DateField):
    """HTML <input type=date> biçimi (YYYY-AA-GG); hata mesajı Türkçe."""

    def process_formdata(self, valuelist):
        if not valuelist or not valuelist[0].strip():
            self.data = None
            return
        try:
            self.data = datetime.strptime(valuelist[0].strip(), "%Y-%m-%d").date()
        except ValueError:
            self.data = None
            raise ValueError("Geçerli bir tarih gir.")


class BagisForm(FlaskForm):
    bagis_tarihi = TarihAlani("Bağış tarihi", validators=[DataRequired("Bağış tarihini seç.")])
    bagis_noktasi = StringField(
        "Bağış noktası (isteğe bağlı)", filters=[_strip],
        validators=[Length(max=150, message="En fazla 150 karakter.")],
    )
    aciklama_notu = StringField(
        "Not (isteğe bağlı)", filters=[_strip],
        validators=[Length(max=255, message="En fazla 255 karakter.")],
    )

    def validate_bagis_tarihi(self, alan):
        if alan.data > bugun():
            raise ValidationError("Gelecek tarihli bağış kaydedilemez.")
        if alan.data < date(1950, 1, 1):
            raise ValidationError("Tarih 1950'den önce olamaz.")
