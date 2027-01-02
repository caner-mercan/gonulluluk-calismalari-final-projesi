KAN_GRUPLARI = ("A+", "A-", "B+", "B-", "AB+", "AB-", "0+", "0-")
ROLLER = ("gonullu", "talep_sahibi", "yonetici")
# İlan açabilen hesap türleri. Kısıtlamak için bu satırı değiştirmek yeterlidir (menü, panel ve yetki buradan okur).
ILAN_ACABILEN_ROLLER = ("gonullu", "talep_sahibi", "yonetici")
KAYIT_ROLLERI = (
    ("gonullu", "Gönüllü: bağış yapmak istiyorum"),
    ("talep_sahibi", "Hasta yakını: ilan açmak istiyorum"),
)
CAGRI_DURUMLARI = ("incelemede", "aktif", "karsilandi", "iptal", "reddedildi", "suresi_doldu")
BILDIRIM_KANALLARI = ("APP", "EMAIL")
ISLEM_TURLERI = ("ONAYLA", "REDDET", "IPTAL_ET", "SIL", "ESLESTIR")

ILLER = (
    "Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Aksaray", "Amasya", "Ankara", "Antalya",
    "Ardahan", "Artvin", "Aydın", "Balıkesir", "Bartın", "Batman", "Bayburt", "Bilecik",
    "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa", "Çanakkale", "Çankırı", "Çorum",
    "Denizli", "Diyarbakır", "Düzce", "Edirne", "Elazığ", "Erzincan", "Erzurum", "Eskişehir",
    "Gaziantep", "Giresun", "Gümüşhane", "Hakkâri", "Hatay", "Iğdır", "Isparta", "İstanbul",
    "İzmir", "Kahramanmaraş", "Karabük", "Karaman", "Kars", "Kastamonu", "Kayseri", "Kilis",
    "Kırıkkale", "Kırklareli", "Kırşehir", "Kocaeli", "Konya", "Kütahya", "Malatya", "Manisa",
    "Mardin", "Mersin", "Muğla", "Muş", "Nevşehir", "Niğde", "Ordu", "Osmaniye", "Rize",
    "Sakarya", "Samsun", "Şanlıurfa", "Siirt", "Sinop", "Sivas", "Şırnak", "Tekirdağ", "Tokat",
    "Trabzon", "Tunceli", "Uşak", "Van", "Yalova", "Yozgat", "Zonguldak",
)

DURUM_ETIKETLERI = {
    "incelemede": ("İncelemede", "warning"),
    "aktif": ("Aktif", "success"),
    "reddedildi": ("Reddedildi", "danger"),
    "karsilandi": ("Karşılandı", "primary"),
    "iptal": ("İptal edildi", "secondary"),
    "suresi_doldu": ("Süresi doldu", "secondary"),
}
# İlan sahibine gösterilen açıklamalar (İlanlarım ve ilan detayı)
DURUM_ACIKLAMALARI = {
    "incelemede": "Yönetici onayı bekliyor. Şu an yalnızca sen ve yönetici görebilir; onaylanana kadar düzenleyebilirsin.",
    "aktif": "Yayında. Eşleşen gönüllüler iletişim telefonunu görebilir. Yayındaki ilan düzenlenemez; "
             "bilgi yanlışsa iptal edip yeni ilan aç.",
    "reddedildi": "Yönetici onaylamadı, yayınlanmadı. Gerekçeye göre düzelterek yeni ilan açabilirsin.",
    "karsilandi": "İhtiyaç karşılandı olarak kapatıldı. Aktif çağrılarda görünmez.",
    "iptal": "İptal edildi. Aktif çağrılarda görünmez.",
    "suresi_doldu": "Geçerlilik süresi doldu. Aktif çağrılarda görünmez; ihtiyaç sürüyorsa yeni ilan aç.",
}
GECERLILIK_SAATLERI = (6, 12, 24, 48, 72)  # moderasyon kuralı K5: en çok 72 saat
SURE_UYARI_SAATI = 3  # onay kuyruğunda bundan az süresi kalan ilan için uyarı gösterilir
ISTATISTIK_ESIGI = 5  # istatistik sayfasında bundan küçük gruplar gösterilmez, diğerleri bunun katına yuvarlanır
MAX_ACIK_ILAN = 3  # kullanıcı başına aynı anda incelemede + aktif ilan sınırı (kötüye kullanımı azaltır)
