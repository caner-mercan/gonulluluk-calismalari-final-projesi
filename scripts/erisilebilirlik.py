"""axe-core ile erişilebilirlik taraması (Playwright). Kullanım: python scripts/erisilebilirlik.py <taban_url> <axe.min.js yolu>
Çıktı: ihlal özeti + docs/ekran/*.png ekran görüntüleri."""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

TABAN = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5055"
AXE = Path(sys.argv[2] if len(sys.argv) > 2 else "axe.min.js").read_text()
EKRAN = Path(__file__).resolve().parent.parent / "docs" / "ekran"
PAROLA = "Deneme1234"
SAYFALAR = [
    (None, "/"), (None, "/giris"), (None, "/kayit"), (None, "/kvkk"), (None, "/istatistikler"), (None, "/parolami-unuttum"),
    ("yuk1@kandostum.test", "/ilanlar"), ("yuk1@kandostum.test", "/bildirimler"), ("yuk1@kandostum.test", "/bagis"),
    ("yuk1@kandostum.test", "/panel"), ("yuk1@kandostum.test", "/profil"), ("yuk1@kandostum.test", "/hesap/sil"), ("yuk1@kandostum.test", "/hesap/parola"),
    ("yuk0@kandostum.test", "/ilan/yeni"), ("yuk0@kandostum.test", "/ilanlarim"),
    ("yuk-yonetici@kandostum.test", "/yonetici"), ("yuk-yonetici@kandostum.test", "/yonetici/ilanlar"),
    ("yuk-yonetici@kandostum.test", "/yonetici/gunluk"),
]
GENISLIKLER = {"mobil-360": (360, 740), "masaustu-1280": (1280, 800)}


def giris(page, eposta):
    page.goto(TABAN + "/giris")
    page.fill("input[name=eposta]", eposta)
    page.fill("input[name=sifre]", PAROLA)
    page.click("button[type=submit]")
    page.wait_for_url(lambda u: "/giris" not in u)


def main():
    EKRAN.mkdir(parents=True, exist_ok=True)
    toplam, sorunlu = 0, []
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        for ad, (w, h) in GENISLIKLER.items():
            baglamlar = {}
            for eposta, url in SAYFALAR:
                if eposta not in baglamlar:
                    ctx = tarayici.new_context(viewport={"width": w, "height": h}, locale="tr-TR", bypass_csp=True)
                    pg = ctx.new_page()
                    if eposta:
                        giris(pg, eposta)
                    baglamlar[eposta] = pg
                pg = baglamlar[eposta]
                pg.goto(TABAN + url)
                pg.add_script_tag(content=AXE)
                sonuc = pg.evaluate("async () => await axe.run(document, {runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']}})")
                yatay = pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
                toplam += 1
                for v in sonuc["violations"]:
                    sorunlu.append((ad, url, v["id"], v["impact"], len(v["nodes"]), v["help"]))
                if yatay:
                    sorunlu.append((ad, url, "yatay-kaydirma", "serious", 1, "Sayfa yatay taşıyor"))
                if url in ("/", "/ilanlar", "/panel", "/yonetici/ilanlar", "/bagis", "/giris", "/ilan/yeni"):
                    pg.screenshot(path=str(EKRAN / f"{ad}{url.replace('/', '_') or '_ana'}.png"), full_page=True)
            for pg in baglamlar.values():
                pg.context.close()
        tarayici.close()
    print(f"Taranan sayfa×görünüm: {toplam}; ihlal: {len(sorunlu)}")
    for s in sorunlu:
        print(" -", *s)
    Path(EKRAN.parent / "axe_sonuc.json").write_text(json.dumps(sorunlu, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if sorunlu else 0)


if __name__ == "__main__":
    main()
