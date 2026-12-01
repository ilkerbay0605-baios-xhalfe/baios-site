"""Sayfa dışı çıktı dosyaları (km-074 site dönüşü): korunan dosyalar, ``sitemap.xml``, ``llms.txt``, ``llms-full.txt``.

Korunan dosya (``site.yaml korunan[]``): canlı yayında olup bayt bayt aynı kalması gereken yol (İşbaşı callback
sayfası, ``CNAME``, ``robots.txt``, callback'in bağladığı eski ``style.css``). Üretici bunları kaynak ağaçtan
OKUR ve değiştirmeden kopyalar; içerik denetimi (``cikti_denetle``, ``kaskad``) korunan HTML'i sayfa saymaz,
yalnız bayt eşitliğini denetler. Dizine girecek sayfa = ``durum: istenecek`` olmayan, ``404.html`` olmayan
içerik sayfası (yönlendirmeler sayfa değildir). ``llms-full.txt`` gövdesi Markdown kaynağıdır:
``<!-- not: … -->`` metni satır olur, öteki yorumlar ve ``{#çapa}`` ekleri atılır.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Protocol
from xml.sax.saxutils import escape as xml_kacis


class EkHatasi(ValueError):
    """Korunan dosya beyanı geçersiz ya da kaynakta yok."""


class SayfaBilgisi(Protocol):
    """``sayfa_model.Sayfa``'nın burada okunan alanları."""

    fm: dict[str, Any]
    govde: str
    yol: str


def korunan_yollar(site: dict[str, Any]) -> list[str]:
    """``site.yaml korunan[]`` → göreli dosya yolları (kök-göreli, ``..``'sız, tekrarsız)."""
    yollar = [str(y) for y in site.get("korunan") or []]
    for y in yollar:
        if not y or y.startswith("/") or ".." in y.split("/") or y.endswith("/"):
            raise EkHatasi(f"site.yaml korunan: göreli dosya yolu bekleniyordu: {y!r}")
    if len(set(yollar)) != len(yollar):
        raise EkHatasi("site.yaml korunan: tekrar eden yol")
    return yollar


def korunanlar(kok: Path, site: dict[str, Any]) -> dict[str, bytes]:
    """Korunan dosyaların baytları (kaynak ağaçtan, değiştirilmeden)."""
    sonuc: dict[str, bytes] = {}
    for y in korunan_yollar(site):
        try:
            sonuc[y] = (kok / y).read_bytes()
        except FileNotFoundError as hata:
            raise EkHatasi(f"korunan dosya kaynakta yok: {y}") from hata
    return sonuc


def dizinlenir(sayfalar: Iterable[SayfaBilgisi]) -> list[SayfaBilgisi]:
    """Site haritası ve llms dosyalarına girecek sayfalar (yol sıralı)."""
    return sorted((s for s in sayfalar if s.fm.get("durum") != "istenecek" and not s.yol.endswith("/404.html")),
                  key=lambda s: s.yol)


def sitemap(alan: str, sayfalar: Iterable[SayfaBilgisi]) -> str:
    """``sitemap.xml`` (yalnız ``loc``; tarih uydurulmaz)."""
    satirlar = [f"  <url>\n    <loc>{xml_kacis(f'https://{alan}{s.yol}')}</loc>\n  </url>" for s in dizinlenir(sayfalar)]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(satirlar) + "\n</urlset>\n")


def duz_metin(govde: str) -> str:
    """Markdown kaynağını llms metnine indirger: ``not:`` yorumu satır olur, öteki yorumlar ve çapalar atılır."""
    metin = re.sub(r"<!--\s*not:\s*(.*?)\s*-->", r"\1", govde)
    metin = re.sub(r"<!--.*?-->\n?", "", metin, flags=re.S)
    metin = re.sub(r"\s*\{#[a-z0-9-]+\}$", "", metin, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", metin).strip()


def llms(alan: str, marka: str, eposta: str, sayfalar: Iterable[SayfaBilgisi]) -> tuple[str, str]:
    """(``llms.txt``, ``llms-full.txt``): llmstxt.org biçimi; özet = ilk dizinlenen sayfanın (``/``) ``ozet``i."""
    liste = dizinlenir(sayfalar)
    if not liste:
        raise EkHatasi("llms: dizinlenecek sayfa yok")
    ana = liste[0]
    bag = [f"- [{s.fm.get('baslik')}](https://{alan}{s.yol}): {s.fm.get('ozet') or ''}".rstrip(": ")
           for s in liste]
    kisa = (f"# {marka}\n\n> {ana.fm.get('ozet') or ''}\n\n## Sayfalar / Pages\n\n" + "\n".join(bag)
            + f"\n\n## İletişim / Contact\n\n- {eposta}\n")
    tam = [f"# {marka}\n\n> {ana.fm.get('ozet') or ''}"]
    tam += [f"---\n\n# {s.fm.get('baslik')}\n\nURL: https://{alan}{s.yol}\n\n{duz_metin(s.govde)}" for s in liste]
    return kisa, "\n\n".join(tam) + "\n"
