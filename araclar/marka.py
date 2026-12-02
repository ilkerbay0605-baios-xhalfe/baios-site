"""Marka varlıkları (km-074 kimlik 1.0): ``site.yaml marka:`` beyanından logo, favicon, og görseli ve kopyalar.

Beyan biçimi (``yaml_alt`` alt kümesi, iki düzey): ``marka.<ad>: {yol, durum, kaynak}``. Bilinen adlar
``logo`` / ``logo_koyu`` (üst bant; koyu temada ``<source>``) · ``isaret`` / ``isaret_koyu`` (Döngü kapı notu) ·
``xhalfe_logo`` (ReferansSeridi) · ``favicon`` (SVG) · ``favicon_png`` (32 px) · ``apple_ikon`` (180 px) ·
``og_gorsel`` (1200×630). ``durum: istenecek`` olan varlık yok sayılır; beyan edilmeyen varlığın satırı boş kalır
(tek-dil fikstürü markasız üretir). ``.svg``/``.png`` varlıklar çıktıya bayt bayt kopyalanır; dış kaynak yok.
"""
from __future__ import annotations

import struct
from html import escape
from pathlib import Path
from typing import Any

KOPYALANIR = (".svg", ".png")


class MarkaHatasi(ValueError):
    """Marka beyanı ya da varlık dosyası okunamadı."""


def varliklar(site: dict[str, Any]) -> dict[str, str]:
    """Hazır (istenecek olmayan) marka varlıkları: ad → kökten göreli yol."""
    sonuc: dict[str, str] = {}
    for ad, v in (site.get("marka") or {}).items():
        if isinstance(v, dict) and v.get("yol") and v.get("durum") != "istenecek":
            sonuc[str(ad)] = str(v["yol"])
    return sonuc


def kopyalar(kok: Path, site: dict[str, Any]) -> dict[str, bytes]:
    """Çıktıya bayt bayt kopyalanacak görsel varlıklar (göreli yol → bayt)."""
    sonuc: dict[str, bytes] = {}
    for yol in sorted(set(varliklar(site).values())):
        if yol.endswith(KOPYALANIR):
            try:
                sonuc[yol] = (kok / yol).read_bytes()
            except OSError as hata:
                raise MarkaHatasi(f"marka varlığı okunamadı: {yol} ({hata})") from hata
    return sonuc


def png_boyut(veri: bytes) -> tuple[int, int]:
    """PNG başlığından (genişlik, yükseklik); PNG değilse ``MarkaHatasi``."""
    if veri[:8] != b"\x89PNG\r\n\x1a\n" or len(veri) < 24:
        raise MarkaHatasi("PNG değil")
    en, boy = struct.unpack(">II", veri[16:24])
    return int(en), int(boy)


def bas(kok: Path, site: dict[str, Any], alan: str, og_alt: str) -> str:
    """``<head>`` satırları: favicon (SVG + PNG), apple-touch-icon, og:image (mutlak URL, boyut, alt)."""
    v = varliklar(site)
    satir = []
    if "favicon" in v:
        satir.append(f'<link rel="icon" href="/{escape(v["favicon"])}" type="image/svg+xml">')
    if "favicon_png" in v:
        satir.append(f'<link rel="icon" href="/{escape(v["favicon_png"])}" type="image/png" sizes="32x32">')
    if "apple_ikon" in v:
        satir.append(f'<link rel="apple-touch-icon" href="/{escape(v["apple_ikon"])}">')
    if "og_gorsel" in v:
        en, boy = png_boyut((kok / v["og_gorsel"]).read_bytes())
        satir += [f'<meta property="og:image" content="https://{alan}/{escape(v["og_gorsel"])}">',
                  f'<meta property="og:image:width" content="{en}">',
                  f'<meta property="og:image:height" content="{boy}">',
                  f'<meta property="og:image:alt" content="{og_alt}">',
                  '<meta name="twitter:card" content="summary_large_image">']
    return "\n".join(satir)


def logo(site: dict[str, Any], ana_yol: str, etiket: str, ad: str) -> str:
    """Üst bant logo bağlantısı: logo beyanlıysa tema duyarlı ``<picture>``, değilse marka adı metni."""
    v = varliklar(site)
    if "logo" not in v:
        return f'<a class="baios-ustbant__logo" href="{escape(ana_yol)}">{escape(ad)}</a>'
    koyu = (f'<source srcset="/{escape(v["logo_koyu"])}" media="(prefers-color-scheme: dark)">'
            if "logo_koyu" in v else "")
    img = f'<img src="/{escape(v["logo"])}" alt="" width="166" height="48">'
    return (f'<a class="baios-ustbant__logo" href="{escape(ana_yol)}" aria-label="{etiket}">'
            f"<picture>{koyu}{img}</picture></a>")


def yol(site: dict[str, Any], ad: str) -> str:
    """Kök-mutlak varlık yolu; beyan yoksa boş dizgi."""
    v = varliklar(site)
    return f"/{v[ad]}" if ad in v else ""
