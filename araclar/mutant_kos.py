"""Bekçi mutantları: kopya ağaçta tek değişiklik → üret → denetçi KIRMIZI mı (km-074 motor-1).

Kullanım: ``python3 araclar/mutant_kos.py [ÇALIŞMA_DİZİNİ]`` — her mutant için ağaç (araclar, icerik, veri,
tema, site.yaml + korunan dosyalar) ``ÇALIŞMA_DİZİNİ/<ad>/kok``'a kopyalanır (varsayılan: geçici dizin), tek dizgi değişikliği
uygulanır, ``uret.py`` koşar, sonra beklenen denetçi koşar. Durum: ÖLDÜ (denetçi rc≠0 ve beklenen iz
çıktıda) · YAŞADI (denetçi geçti — bekçi açığı) · KARIŞIK (``yalniz`` mutantta başka kural da ateşledi;
fikstür tek kuralı sınamıyor) · ÇÖKTÜ (beklenmeyen üretim hatası) · UYGULANAMADI (eski dizgi kaynakta tam
1 kez yok). Önce değişikliksiz taban koşulur; taban yeşil değilse sonuç geçersiz.
Asıl çalışma ağacına yazılmaz. Tüm mutantlar ÖLDÜ ise rc=0.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KOPYA = ("araclar", "icerik", "veri", "tema", "site.yaml", "entegrasyon", "style.css", "robots.txt", "CNAME")
DENETCI = {
    "cikti": ("araclar/cikti_denetle.py", "{cikti}", "{kok}"),
    "kontrast": ("araclar/kontrast.py", "{cikti}"),
    "icerik": ("araclar/icerik_dogrula.py", "{kok}"),
    # km-074 denetim Ş1: ana sayfa metni kaynağa sabitli testler (``-m`` ile başlayan komut köke bağlanmaz).
    "metin": ("-m", "pytest", "-q", "-p", "no:cacheprovider", "araclar/test_metin_tr.py", "araclar/test_metin_en.py"),
    # km-074 yazı tipi denetimi Ş1: yazı tipi/lisans baytları ve @font-face tanımlayıcıları teste sabit.
    "yazi": ("-m", "pytest", "-q", "-p", "no:cacheprovider", "araclar/test_yazi_tipi.py"),
    # km-074 ad denetimi Ş1: gizlilik cümleleri ve ``ozet`` (meta, og, llms.txt) teste sabit.
    "hukuk": ("-m", "pytest", "-q", "-p", "no:cacheprovider", "araclar/test_site_hukuk.py"),
}


@dataclass(frozen=True)
class Mutant:
    """Tek mutasyon: ``dosya`` içinde ``eski`` → ``yeni``; ``denetci`` ``iz`` ile kırmızı olmalı.

    ``denetci == "uret"``: üretimin kendisi reddetmeli (rc≠0, ``iz`` çıktıda)."""

    ad: str
    dosya: str
    eski: str
    yeni: str
    denetci: str
    iz: str
    yalniz: bool = False  # True: her HATA satırı ``iz`` taşımalı (kural tek başına ateşler; motor-1-Ş Ş1)
    bayt: str = ""  # doluysa ikili mutasyon: ``dosya`` baytları bu kökten göreli dosyanınkiyle değişir (eski==yeni=="")


MUTANTLAR: tuple[Mutant, ...] = (
    # km-075 w2a: hreflang satırları artık uret.alternatifler'de (site.yaml diller[]); hreflang-sil/d7/p1 oraya bağlı.
    Mutant("hreflang-sil", "araclar/uret.py", "[(d, yollar[d]) for d in diller.kodlar]",
           "[(d, yollar[d]) for d in diller.kodlar[:1]]", "cikti", "hreflang"),
    Mutant("nojekyll-sil", "araclar/uret.py", '        ekle(ISARET, "")\n', "", "cikti", ".nojekyll"),
    # km-074: korunan dosya (İşbaşı callback, CNAME, robots.txt, style.css) çıktıda bayt bayt aynı olmalı.
    Mutant("korunan-bayt", "araclar/ek_dosyalar.py", "sonuc[y] = (kok / y).read_bytes()",
           'sonuc[y] = (kok / y).read_bytes() + b" "', "cikti", "korunan", True),
    Mutant("kirik-menu", "araclar/uret.py", '<li><a href="{escape(yol)}"', '<li><a href="{escape(yol)}x"',
           "cikti", "kırık bağlantı"),
    Mutant("kirik-icerik", "icerik/tr/404.md", "[Ana sayfaya dön](/)", "[Ana sayfaya dön](/yok/)",
           "cikti", "kırık bağlantı"),
    Mutant("s4-satir-ici", "araclar/ana_sayfa.py", "'<div class=\"baios-iletisim__izgara\">'",
           "'<div class=\"baios-iletisim__izgara\" style=\"x\">'", "cikti", "Ş4"),
    # km-074 kimlik 1.0: R1/R2/R4 yeni bileşenlerde (Kanıt notu · Düzen rol kartı · ortak çerçeve belirteci).
    Mutant("r1-kalitilan-renk", "tema/stil.css", ".baios-kanit__not { color: var(--baios-ink-muted); }",
           ".baios-kanit__not { color: var(--baios-patina-tint); }", "kontrast", "KASKAD"),
    Mutant("r2-ata-zemin", "tema/stil.css", "border-radius: var(--baios-radius-lg);\n    background: var(--baios-surface); "
           "color: var(--baios-ink); }\n.baios-roller dt", "border-radius: var(--baios-radius-lg);\n    background: "
           "var(--baios-ink); color: var(--baios-ink); }\n.baios-roller dt", "kontrast", "KASKAD"),  # dt/dd kalıtır
    Mutant("r4-kenarlik", "tema/stil.css", "--baios-cerceve: 1px solid var(--baios-border);",
           "--baios-cerceve: 1px solid var(--baios-surface);", "kontrast", "R4"),  # kart kenarı dış zemine karşı
    Mutant("g9-bos-kaynak", "icerik/tr/404.md", "kaynak:\n  - AO:§1 P9 (404 yok, EV:13; metni KM yazar)\n",
           'kaynak: [""]\n', "uret", "boş öğe"),
    # Ş1 (denetim D1–D7): her kural için tek başına ateşleyen bozuk çıktı — kural silinirse mutant YAŞAR.
    Mutant("d1-h1-cift", "tema/temel.html", '<main id="icerik" class="kap" tabindex="-1">\n',
           '<main id="icerik" class="kap" tabindex="-1">\n<h1>x</h1>\n', "cikti", "h1 sayısı", True),
    Mutant("d2-bolge-cift", "tema/temel.html", "</footer>\n", "</footer>\n<footer></footer>\n",
           "cikti", "<footer> sayısı", True),
    Mutant("d3-atla-sinif", "tema/temel.html", '<a class="atla" href="#icerik">', '<a class="atlama" href="#icerik">',
           "cikti", "atlama bağlantısı", True),
    Mutant("d4-stil-bag", "tema/temel.html", '<link rel="stylesheet" href="/tema/stil.css">',
           '<link rel="stylesheets" href="/tema/stil.css">', "cikti", "stil bağları", True),
    Mutant("d5-lang-gecersiz", "tema/temel.html", '<html lang="{{dil}}">', '<html lang="xx">',
           "cikti", "html lang", True),
    Mutant("d6-parca-yok", "icerik/tr/404.md", "[Ana sayfaya dön](/)", "[Ana sayfaya dön](/#yok)",
           "cikti", "kimliği yok", True),
    Mutant("d7-karsilikli", "araclar/uret.py", "[(d, yollar[d]) for d in diller.kodlar]",
           '[(d, "/en/" if d == "en" else yollar[d]) for d in diller.kodlar]', "cikti", "karşılıklı değil", True),
    Mutant("p1-lang-ters", "araclar/uret.py", '"dil": dil, "alan_adi"',
           '"dil": next(d for d in self.diller.kodlar if d != dil), "alan_adi"',
           "cikti", "html lang", True),  # Ş2: geçerli değer, yanlış bağlam (TR sayfa lang="en")
    # km-074 site-kimlik denetimi Ş1: denetçinin yaşayan dört içerik mutantı (A1/A2/A8/A9) metin testinde ölür.
    Mutant("a1-kanit-sozcuk", "veri/ana_tr.json", '"Birden çok projeyi tek Kontrol Merkezinden izle."',
           '"Birden çok projeyi tek Kontrol Merkezinden yönet."', "metin", "test_ana_sayfa_metni[kanit]"),
    Mutant("a2-h3-metni", "veri/ana_tr.json", '"baslik": "Neden Baios Fabrika\'yı kullanmalısın?"',
           '"baslik": "Neden Baios?"', "metin", "test_ana_sayfa_metni[duzen]"),
    Mutant("a8-dongu-rol", "veri/ana_tr.json", '["2", "Etki analizi", "Etki Analisti",',
           '["2", "Etki analizi", "Sistem Mimarı",', "metin", "test_ana_sayfa_metni[dongu]"),
    Mutant("a9-hedef-kaynakli", "veri/ana_tr.json", '["Birden çok projeyi tek Kontrol Merkezinden izle.", "[HEDEF]"]',
           '["Birden çok projeyi tek Kontrol Merkezinden izle.", "kaynak: rol dosyaları"]', "metin",
           "test_ana_sayfa_metni[kanit]"),  # kaynaksız iddia kaynaklı görünür
    # km-074 ad denetimi Ş1: denetçinin yaşayan A4/A5 mutantları (gizlilik ``ozet`` eski açılışa döner).
    Mutant("a4-ozet-tr", "icerik/tr/gizlilik.md", "ozet: Baios Fabrika ve Xhalfe senin ortamında çalışır;",
           "ozet: Xhalfe senin ortamında çalışır;", "hukuk",
           "test_gizlilik_ozeti_kaynak_meta_llms[gizlilik/index.html]"),
    Mutant("a5-ozet-en", "icerik/en/privacy.md", "ozet: The Baios factory and Xhalfe run in your environment;",
           "ozet: Xhalfe runs in your environment;", "hukuk",
           "test_gizlilik_ozeti_kaynak_meta_llms[en/privacy/index.html]"),
    # km-074 yazı tipi (İlker 12-02 «yazı a»): üçüncü taraf yazı tipi adresi ve swap'sız @font-face üretimde RED.
    Mutant("y1-dis-yazi", "tema/stil.css", 'url("yazi/inter-latin-wght-normal.woff2")',
           'url("https://fonts.gstatic.com/s/inter/v20/inter.woff2")', "uret", "yerel ve göreli değil"),
    Mutant("y2-swap-yok", "tema/stil.css", 'font-display: swap;\n    src: url("yazi/inter-latin-wght-normal.woff2")',
           'font-display: block;\n    src: url("yazi/inter-latin-wght-normal.woff2")', "uret", "font-display"),
    # km-074 yazı tipi denetimi Ş1: denetçinin yaşayan üç mutantı (Z5/Z8/Z9) yazı tipi testinde ölür.
    Mutant("z5-agirlik-dar", "tema/stil.css", 'font-weight: 100 900; font-display: swap;\n    src: url("yazi/inter-latin-'
           'wght', 'font-weight: 400; font-display: swap;\n    src: url("yazi/inter-latin-wght', "yazi",
           "test_font_face_tanimlayicilari"),  # Inter latin: değişken eksen tek ağırlığa daralır
    Mutant("z8-lisans-kirp", "tema/yazi/OFL-space-grotesk.txt", "TERMINATION\nThis license becomes null and void if "
           "any of the above conditions are\nnot met.\n\n", "", "yazi", "test_yazi_sha256[tema/yazi/OFL-space-grotesk"),
    Mutant("z9-bayt-takas", "tema/yazi/space-grotesk-latin-500-normal.woff2", "", "", "yazi",
           "test_yazi_sha256[tema/yazi/space-grotesk-latin-500", bayt="tema/yazi/jetbrains-mono-latin-400-normal.woff2"),
)


def _kos(komut: list[str], cwd: Path) -> tuple[int, str]:
    sonuc = subprocess.run([sys.executable, *komut], cwd=cwd, capture_output=True, text=True, check=False)
    return sonuc.returncode, sonuc.stdout + sonuc.stderr


def _kopyala(hedef: Path) -> Path:
    kok = hedef / "kok"
    for ad in KOPYA:
        kaynak = KOK / ad
        if kaynak.is_dir():
            shutil.copytree(kaynak, kok / ad, ignore=shutil.ignore_patterns("__pycache__", "_cikti"))
        else:
            kok.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, kok / ad)
    return kok


def denetciler(kok: Path, cikti: Path, adlar: tuple[str, ...] = tuple(DENETCI)) -> dict[str, tuple[int, str]]:
    """Seçili denetçileri koşar: ad → (rc, çıktı)."""
    alan = {"kok": str(kok), "cikti": str(cikti)}
    def komut(ad: str) -> list[str]:
        bas, *kalan = DENETCI[ad]
        return [bas if bas == "-m" else str(kok / bas), *(a.format(**alan) for a in kalan)]

    return {ad: _kos(komut(ad), kok) for ad in adlar}


def mutant_kos(m: Mutant | None, calisma: Path) -> tuple[str, str]:
    """Bir mutantı (None = taban) koşar; (durum, ayrıntı)."""
    kok = _kopyala(calisma / (m.ad if m else "taban"))
    if m is not None and m.bayt:
        (kok / m.dosya).write_bytes((kok / m.bayt).read_bytes())  # imza geçerli, içerik yanlış (denetim Z9)
    elif m is not None:
        dosya = kok / m.dosya
        metin = dosya.read_text(encoding="utf-8")
        if metin.count(m.eski) != 1:
            return "UYGULANAMADI", f"{m.dosya}: eski dizgi {metin.count(m.eski)} kez"
        dosya.write_text(metin.replace(m.eski, m.yeni), encoding="utf-8")
    cikti = kok / "_cikti"
    rc, cik = _kos([str(kok / "araclar/uret.py"), str(kok), str(cikti)], kok)
    if m is not None and m.denetci == "uret":
        return ("ÖLDÜ", f"uret rc={rc}") if rc and m.iz in cik else ("YAŞADI", f"uret rc={rc}")
    if rc:
        return "ÇÖKTÜ", cik.strip().splitlines()[-1] if cik.strip() else f"uret rc={rc}"
    sonuc = denetciler(kok, cikti, (m.denetci,) if m else tuple(DENETCI))
    if m is None:
        kirmizi = [f"{ad} rc={r}" for ad, (r, _) in sonuc.items() if r]
        return ("YEŞİL", "tüm denetçiler rc=0") if not kirmizi else ("KIRMIZI", ", ".join(kirmizi))
    rc, cik = sonuc[m.denetci]
    hata = [s for s in cik.splitlines() if s.startswith("HATA ")]
    satir = next((s for s in cik.splitlines() if m.iz in s), "")
    if not (rc and satir):
        return "YAŞADI", f"{m.denetci} rc={rc}"
    yabanci = [s for s in hata if m.iz not in s]
    if m.yalniz and yabanci:
        return "KARIŞIK", f"{len(yabanci)}/{len(hata)} HATA başka kural: {yabanci[0][:90]}"
    return "ÖLDÜ", (f"{len(hata)} HATA · " if hata else "") + satir.strip()[:110]


def hepsi(calisma: Path) -> list[tuple[str, str, str]]:
    """Taban + tüm mutantlar: (ad, durum, ayrıntı) listesi."""
    return [("taban", *mutant_kos(None, calisma))] + [(m.ad, *mutant_kos(m, calisma)) for m in MUTANTLAR]


def main(argv: list[str]) -> int:
    """Komut satırı girişi: Markdown tablo basar."""
    with tempfile.TemporaryDirectory(prefix="km074_mutant_") as gecici:
        calisma = Path(argv[1]) if len(argv) > 1 else Path(gecici)
        if (calisma / "taban").exists():
            print(f"HATA {calisma}: önceki koşu var; boş dizin verin")
            return 2
        sonuc = hepsi(calisma)
    print("| Mutant | Durum | Ayrıntı |\n|---|---|---|")
    print("\n".join(f"| {a} | {d} | {x.replace('|', '/')} |" for a, d, x in sonuc))
    taban_yesil = sonuc[0][1] == "YEŞİL"
    return 0 if taban_yesil and all(d == "ÖLDÜ" for _, d, _ in sonuc[1:]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
