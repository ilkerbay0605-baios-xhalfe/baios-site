"""Yerel yazı tipi bekçisi (km-074, İlker 2026-12-02 «yazı a»): ``@font-face`` yalnız sitenin kendi dosyaları.

Sözleşme: url() yalnız @font-face içinde ve göreli yerel yol · dış alan adı sıfır · başvurulan her dosya depoda ve
çıktıda (woff2 imzalı) · her ailenin SIL OFL 1.1 lisansı depoda ve çıktıda · depoda başvurulmayan yazı tipi dosyası
yok · Türkçe ğ ş İ latin-ext, ı ç ö ü latin aralığında (unicode-range kaynağından ölçülür) · TR ve ``/en/``
sayfalarından ``/tema/stil.css`` → ``/tema/yazi/…`` yolu çıktıda çözülür · 6 woff2 + 3 OFL sha256 sabit ve
her @font-face aile/biçem/ağırlık/dosya eşlemesi sabit (denetim Ş1). Üretim ``test_uret.cikti`` fikstüründen.
"""
from __future__ import annotations

import hashlib
import re
import shutil
from collections.abc import Callable
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import pytest

import yazi_tipi
from test_uret import KOK, cikti  # noqa: F401 (pytest fikstürü adıyla kaydedilir)

CSS = (KOK / "tema" / "stil.css").read_text(encoding="utf-8")
YUZLER = {  # İlker 12-02: dosya → (aile, font-style, font-weight); Inter 400/600/700 → değişken eksen 100-900
    "tema/yazi/inter-latin-wght-normal.woff2": ("Inter", "normal", "100 900"),
    "tema/yazi/inter-latin-ext-wght-normal.woff2": ("Inter", "normal", "100 900"),
    "tema/yazi/space-grotesk-latin-500-normal.woff2": ("Space Grotesk", "normal", "500"),
    "tema/yazi/space-grotesk-latin-ext-500-normal.woff2": ("Space Grotesk", "normal", "500"),
    "tema/yazi/jetbrains-mono-latin-400-normal.woff2": ("JetBrains Mono", "normal", "400"),
    "tema/yazi/jetbrains-mono-latin-ext-400-normal.woff2": ("JetBrains Mono", "normal", "400"),
}
BEKLENEN = {yol: aile for yol, (aile, _, _) in YUZLER.items()}
SHA256 = {  # km-074 denetim Ş1: fontsource/font-files 5a72889 ile blob eşit (denetim §1-3); bayt değişirse KIRMIZI
    "tema/yazi/inter-latin-ext-wght-normal.woff2": "34b9c504cab7a73e37b746343a449132e56cf7b5481af2cb81dc74dcff25c956",
    "tema/yazi/inter-latin-wght-normal.woff2": "3100e775e8616cd2611beecfa23a4263d7037586789b43f035236a2e6fbd4c62",
    "tema/yazi/jetbrains-mono-latin-400-normal.woff2": "14425ba9c695763c1547f48a206b7aa60350a33ae23de09f0407877f3fcd89eb",
    "tema/yazi/jetbrains-mono-latin-ext-400-normal.woff2":
        "505dfba8ecbe77e82765f36d317ed7ef4ac42719dc5f4ae68d1c483fd22d0d14",
    "tema/yazi/space-grotesk-latin-500-normal.woff2": "1b1a8131d9edf975d9decee81e2f2bf504812f7a4f498e5500f28a613e22e64c",
    "tema/yazi/space-grotesk-latin-ext-500-normal.woff2":
        "ed7e064eda944f88ce2f40101ec20e214004decdf5c0b9ad9219ae21be2dbf13",
    "tema/yazi/OFL-inter.txt": "3b0a5fca3d17942cde889069889dedbbbd075e9b599968c82a95f4d944e9b345",
    "tema/yazi/OFL-jetbrains-mono.txt": "403581b69dac5cff4079205e01c6b467e56af449ecbd7247693ddb1baafa005b",
    "tema/yazi/OFL-space-grotesk.txt": "18a4de52385f6b988782639d5d0cc1326e5a8c2de9a7f01d7b20d9aedcc60943",
}
TELIF = {"Inter": "The Inter Project Authors", "Space Grotesk": "The Space Grotesk Project Authors",
         "JetBrains Mono": "The JetBrains Mono Project Authors"}
DISLA = {".git", "_cikti", "__pycache__", ".pytest_cache"}
SAYFALAR = ("index.html", "en/index.html", "gizlilik/index.html", "en/privacy/index.html", "404.html", "en/404.html")


def _araliklar(deger: str) -> list[tuple[int, int]]:
    """``U+0100-02BA, U+0131`` → [(0x100, 0x2ba), (0x131, 0x131)]."""
    sonuc = []
    for parca in deger.split(","):
        bas, _, son = parca.strip()[2:].partition("-")
        sonuc.append((int(bas, 16), int(son or bas, 16)))
    return sonuc


def _kapsar(araliklar: list[tuple[int, int]], harf: str) -> bool:
    return any(a <= ord(harf) <= b for a, b in araliklar)


def test_kaynak_css_basvurulari() -> None:
    assert yazi_tipi.basvurular(CSS) == BEKLENEN
    for kural in yazi_tipi.kurallar(CSS):
        assert kural["font-display"] == "swap" and kural["unicode-range"].startswith("U+"), kural


def test_font_face_tanimlayicilari() -> None:
    """Her @font-face: dosya → aile · biçem · ağırlık sabit (Inter aralığı daralırsa 600/700 sahte kalın olur)."""
    yuzler = [(f"tema/{url}", (k["font-family"].strip('"'), k.get("font-style"), k.get("font-weight")))
              for k in yazi_tipi.kurallar(CSS) for url in re.findall(r'url\("([^"]+)"\)', k["src"])]
    assert len(yuzler) == len(YUZLER) and dict(yuzler) == YUZLER


@pytest.mark.parametrize("yol", sorted(SHA256))
def test_yazi_sha256(cikti: Path, yol: str) -> None:  # noqa: F811
    """Yazı tipi ve OFL baytları kaynağa sabit: depo ve çıktı sha256 = fontsource 5a72889 (lisans kırpılamaz)."""
    assert hashlib.sha256((KOK / yol).read_bytes()).hexdigest() == SHA256[yol], yol
    assert hashlib.sha256((cikti / yol).read_bytes()).hexdigest() == SHA256[yol], yol


def test_sha256_kapsami() -> None:
    """Sabit listesi = başvurulan 6 woff2 + 3 aile lisansı (dosya eklenip sabitsiz kalamaz)."""
    assert set(SHA256) == set(BEKLENEN) | {yazi_tipi.lisans_yolu(a) for a in TELIF}


def test_aileler_belirteclerle_eslesir() -> None:
    """@font-face aileleri = ``--baios-font-*`` belirteçlerinin ilk adı (tipografi ölçüleri değişmedi)."""
    ilk = {m.strip('"') for m in re.findall(r"--baios-font-[a-z]+:\s*(\"[^\"]+\")", CSS)}
    assert ilk == set(BEKLENEN.values())


def test_dosyalar_depoda_ve_ciktida(cikti: Path) -> None:  # noqa: F811
    for yol in BEKLENEN:
        bayt = (KOK / yol).read_bytes()
        assert bayt[:4] == yazi_tipi.WOFF2_IMZA, yol
        assert (cikti / yol).read_bytes() == bayt, yol


@pytest.mark.parametrize("aile", sorted(TELIF))
def test_lisans_ofl_depoda_ve_ciktida(cikti: Path, aile: str) -> None:  # noqa: F811
    yol = yazi_tipi.lisans_yolu(aile)
    metin = (KOK / yol).read_text(encoding="utf-8")
    assert all(iz in metin for iz in yazi_tipi.OFL_IZ) and TELIF[aile] in metin.splitlines()[0]
    assert (cikti / yol).read_bytes() == (KOK / yol).read_bytes()


def test_depoda_yetim_yazi_tipi_yok() -> None:
    bulunan = {p.relative_to(KOK).as_posix() for p in KOK.rglob("*")
               if p.suffix.lower() in yazi_tipi.YAZI_UZANTI and not DISLA & set(p.relative_to(KOK).parts)}
    assert bulunan == set(BEKLENEN)
    assert yazi_tipi.yetimler(KOK, set(BEKLENEN)) == []


def test_turkce_harfler_unicode_range() -> None:
    """Varsayım değil ölçüm: ğ Ğ ş Ş İ yalnız latin-ext, ı latin'de de, ç ö ü (ve büyükleri) latin'de."""
    for kural in yazi_tipi.kurallar(CSS):
        araliklar = _araliklar(kural["unicode-range"])
        ext = "latin-ext" in kural["src"]
        assert all(_kapsar(araliklar, h) == ext for h in "ğĞşŞİ"), kural["src"]
        assert all(_kapsar(araliklar, h) != ext for h in "çÇöÖüÜ"), kural["src"]
        assert _kapsar(araliklar, "ı"), kural["src"]


def test_sayfa_metni_her_ailede_kapsanir(cikti: Path) -> None:  # noqa: F811
    aile_araligi: dict[str, list[tuple[int, int]]] = {}
    for kural in yazi_tipi.kurallar(CSS):
        aile_araligi.setdefault(kural["font-family"].strip('"'), []).extend(_araliklar(kural["unicode-range"]))
    harfler: set[str] = set()
    for ad in SAYFALAR:
        html = re.sub(r"<!--.*?-->|<[^>]+>", " ", (cikti / ad).read_text(encoding="utf-8"), flags=re.S)
        harfler |= set(unescape(html))
    for aile, araliklar in aile_araligi.items():
        assert [h for h in sorted(harfler) if not _kapsar(araliklar, h)] == [], aile


@pytest.mark.parametrize("ad", SAYFALAR)
def test_yol_tr_ve_en_sayfadan_cozulur(cikti: Path, ad: str) -> None:  # noqa: F811
    sayfa = "https://baios.dev/" + ad.removesuffix("index.html")
    html = (cikti / ad).read_text(encoding="utf-8")
    stil = urljoin(sayfa, re.findall(r'<link rel="stylesheet" href="([^"]+)">', html)[0])
    assert urlsplit(stil).netloc == "baios.dev"
    css = (cikti / urlsplit(stil).path.lstrip("/")).read_text(encoding="utf-8")
    for url in re.findall(r'url\("([^"]+)"\)', css):
        hedef = urlsplit(urljoin(stil, url))
        assert hedef.netloc == "baios.dev" and hedef.path.startswith("/tema/yazi/"), url
        assert (cikti / hedef.path.lstrip("/")).is_file(), hedef.path


FF = '@font-face {{ font-family: "X"; font-display: {gos}; src: url("{url}") format("woff2"); unicode-range: U+0-FF; }}'


@pytest.mark.parametrize("css", [
    FF.format(gos="swap", url="https://fonts.gstatic.com/s/x.woff2"),
    FF.format(gos="swap", url="//fonts.googleapis.com/x.woff2"),
    FF.format(gos="swap", url="/tema/yazi/x.woff2"),
    FF.format(gos="swap", url="../yazi/x.woff2"),
    FF.format(gos="swap", url="yazi/x.woff2?v=1"),
    FF.format(gos="swap", url="data:font/woff2;base64,AA"),
    FF.format(gos="swap", url="yazi/x.ttf"),
    FF.format(gos="block", url="yazi/x.woff2"),
    FF.format(gos="swap", url="yazi/x.woff2").replace(" unicode-range: U+0-FF;", ""),
    '.x { background: url("yazi/x.png"); }',
    '@font-face { font-family: "X"; font-display: swap; unicode-range: U+0-FF; }',
])
def test_sozlesme_disi_css_red(css: str) -> None:
    with pytest.raises(yazi_tipi.YaziHatasi):
        yazi_tipi.basvurular(css)


def _agac(tmp_path: Path) -> Path:
    kok = tmp_path / "k"
    shutil.copytree(KOK / "tema", kok / "tema")
    return kok


def test_kopyalar_gercek_agac(tmp_path: Path) -> None:
    sonuc = yazi_tipi.kopyalar(_agac(tmp_path))
    assert set(sonuc) == set(BEKLENEN) | {yazi_tipi.lisans_yolu(a) for a in TELIF}


@pytest.mark.parametrize("bozma, iz", [
    (lambda k: (k / "tema/yazi/inter-latin-wght-normal.woff2").unlink(), "dosyası yok"),
    (lambda k: (k / "tema/yazi/fazla.woff2").write_bytes(b"wOF2"), "başvurulmayan"),
    (lambda k: (k / "tema/eski.ttf").write_bytes(b"\0"), "başvurulmayan"),
    (lambda k: (k / "tema/yazi/OFL-inter.txt").unlink(), "lisans dosyası yok"),
    (lambda k: (k / "tema/yazi/OFL-jetbrains-mono.txt").write_text("MIT", encoding="utf-8"), "OFL 1.1"),
    (lambda k: (k / "tema/yazi/space-grotesk-latin-500-normal.woff2").write_bytes(b"wOFF"), "imzası"),
])
def test_kopyalar_bozuk_agac_red(tmp_path: Path, bozma: Callable[[Path], object], iz: str) -> None:
    kok = _agac(tmp_path)
    bozma(kok)
    with pytest.raises(yazi_tipi.YaziHatasi, match=iz):
        yazi_tipi.kopyalar(kok)


def test_yazi_tipsiz_tema_bos(tmp_path: Path) -> None:
    (tmp_path / "tema").mkdir()
    (tmp_path / "tema" / "stil.css").write_text(":root { --a: #000000; }\n", encoding="utf-8")
    assert yazi_tipi.kopyalar(tmp_path) == {}
