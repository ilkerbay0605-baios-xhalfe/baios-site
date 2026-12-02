"""Yerel yazı tipleri (km-074, İlker 2026-12-02 «yazı a»): ``tema/stil.css`` ``@font-face`` → çıktı kopyaları.

Sözleşme (üretim bunu çiğneyen CSS'i ``YaziHatasi`` ile REDDEDER):
  · ``url(...)`` yalnız ``@font-face`` içinde ve yalnız göreli yerel yol (şema, ``//``, kök ``/``, ``..``, sorgu yok);
    yol CSS dosyasının dizinine göre çözülür (``tema/stil.css`` → ``yazi/x.woff2`` = ``tema/yazi/x.woff2``).
  · her ``@font-face``: ``font-family`` · ``src`` · ``font-display: swap`` · ``unicode-range``; dosya ``.woff2``
    ve ``wOF2`` imzalı.
  · her aile için ``tema/yazi/OFL-<aile>.txt`` (SIL OFL 1.1 metni) çıktıya da kopyalanır.
  · ``tema/`` altında başvurulmayan yazı tipi dosyası yok (yetim dosya RED).
Üçüncü taraf alan adına istek yok: dosyalar ve lisanslar sitenin kendisinden sunulur.
"""
from __future__ import annotations

import posixpath
import re
from pathlib import Path

CSS_YOLU = "tema/stil.css"
YAZI_DIZIN = "tema/yazi"
YAZI_UZANTI = (".woff2", ".woff", ".ttf", ".otf", ".eot")
WOFF2_IMZA = b"wOF2"
OFL_IZ = ("SIL Open Font License, Version 1.1", "SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007")
_YORUM = re.compile(r"/\*.*?\*/", re.S)
_FONT_FACE = re.compile(r"@font-face\s*\{([^{}]*)\}")
_URL = re.compile(r"url\(\s*([\"']?)(.*?)\1\s*\)")
_BILDIRIM = re.compile(r"([a-z-]+)\s*:\s*([^;]+)")


class YaziHatasi(ValueError):
    """``@font-face`` sözleşmesi çiğnendi ya da yazı tipi / lisans dosyası eksik."""


def kurallar(css: str) -> list[dict[str, str]]:
    """``@font-face`` blokları: özellik → değer (yorumlar atılmış; boşluklar tek)."""
    return [{o: " ".join(d.split()) for o, d in _BILDIRIM.findall(govde)}
            for govde in _FONT_FACE.findall(_YORUM.sub("", css))]


def lisans_yolu(aile: str) -> str:
    """Aile adı → lisans dosyasının kökten göreli yolu (``"Space Grotesk"`` → ``tema/yazi/OFL-space-grotesk.txt``)."""
    return f"{YAZI_DIZIN}/OFL-{'-'.join(aile.lower().split())}.txt"


def _yerel(url: str, css_yolu: str) -> str:
    """Göreli yerel ``url`` → kökten göreli yol; yerel değilse ``YaziHatasi``."""
    if not url or re.match(r"[a-z][a-z0-9+.-]*:", url, re.I) or url.startswith(("/", "\\")) or any(
            c in url for c in "?#\\") or ".." in url.split("/"):
        raise YaziHatasi(f"yazı tipi yolu yerel ve göreli değil: {url!r}")
    return posixpath.normpath(posixpath.join(posixpath.dirname(css_yolu), url))


def basvurular(css: str, css_yolu: str = CSS_YOLU) -> dict[str, str]:
    """Başvurulan yazı tipi dosyaları: kökten göreli yol → aile adı; sözleşme dışı CSS → ``YaziHatasi``."""
    yalin = _YORUM.sub("", css)
    if len(_URL.findall(yalin)) != len(_URL.findall("".join(_FONT_FACE.findall(yalin)))):
        raise YaziHatasi("url() yalnız @font-face içinde kullanılır")
    sonuc: dict[str, str] = {}
    for kural in kurallar(css):
        aile = kural.get("font-family", "").strip("\"' ")
        if not aile or "src" not in kural:
            raise YaziHatasi(f"@font-face font-family/src eksik: {kural}")
        if kural.get("font-display") != "swap" or not kural.get("unicode-range"):
            raise YaziHatasi(f"{aile}: @font-face font-display: swap ve unicode-range ister")
        urller = [u for _, u in _URL.findall(kural["src"])]
        if not urller:
            raise YaziHatasi(f"{aile}: src url() yok")
        for url in urller:
            yol = _yerel(url, css_yolu)
            if not yol.endswith(".woff2"):
                raise YaziHatasi(f"{aile}: yalnız woff2 sunulur: {url!r}")
            sonuc[yol] = aile
    return sonuc


def yetimler(kok: Path, basvurulan: set[str], dizin: str = "tema") -> list[str]:
    """``kok/dizin`` altında başvurulmayan yazı tipi dosyaları (kökten göreli, sıralı)."""
    yollar = (p.relative_to(kok).as_posix() for p in (kok / dizin).rglob("*") if p.suffix.lower() in YAZI_UZANTI)
    return sorted(y for y in yollar if y not in basvurulan)


def kopyalar(kok: Path, css_yolu: str = CSS_YOLU) -> dict[str, bytes]:
    """Çıktıya bayt bayt kopyalanacak yazı tipi + lisans dosyaları (göreli yol → bayt)."""
    try:
        css = (kok / css_yolu).read_text(encoding="utf-8")
    except OSError as hata:
        raise YaziHatasi(f"{css_yolu} okunamadı ({hata})") from hata
    dosyalar = basvurular(css, css_yolu)
    if yetim := yetimler(kok, set(dosyalar)):
        raise YaziHatasi(f"başvurulmayan yazı tipi dosyası: {', '.join(yetim)}")
    sonuc: dict[str, bytes] = {}
    for yol in sorted(dosyalar):
        try:
            sonuc[yol] = (kok / yol).read_bytes()
        except OSError as hata:
            raise YaziHatasi(f"yazı tipi dosyası yok: {yol} ({hata})") from hata
        if sonuc[yol][:4] != WOFF2_IMZA:
            raise YaziHatasi(f"woff2 imzası yok: {yol}")
    for aile in sorted(set(dosyalar.values())):
        yol = lisans_yolu(aile)
        try:
            bayt = (kok / yol).read_bytes()
        except OSError as hata:
            raise YaziHatasi(f"{aile}: lisans dosyası yok: {yol} ({hata})") from hata
        if not all(iz.encode("utf-8") in bayt for iz in OFL_IZ):
            raise YaziHatasi(f"{aile}: {yol} SIL OFL 1.1 metni değil")
        sonuc[yol] = bayt
    return sonuc
