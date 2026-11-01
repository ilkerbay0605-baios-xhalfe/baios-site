"""Prototip yapı testleri: E2/E3/E5/M1 statik ölçütleri + E4/M3 CSS kuralları (km-074 iskelet-1).

Tarayıcı ölçümü gerektirenler (M2 320px kaydırma, M4 %200 yakınlaştırma) burada DEĞİL.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
SAYFALAR = sorted((KOK / "prototip").glob("*.html"))
CSS = (KOK / "tema" / "stil.css").read_text(encoding="utf-8")
ODAKLANIR = {"a", "button", "input", "select", "textarea"}


class _Toplayici(HTMLParser):
    """Etiket sırası, başlıklar, kimlikler, odaklanabilir öğeler ve bağlantı/alt öznitelikleri."""

    def __init__(self) -> None:
        super().__init__()
        self.etiketler: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.etiketler.append((tag, dict(attrs)))


def _oku(yol: Path) -> list[tuple[str, dict[str, str | None]]]:
    t = _Toplayici()
    t.feed(yol.read_text(encoding="utf-8"))
    return t.etiketler


def test_iki_prototip_var() -> None:
    assert [p.name for p in SAYFALAR] == ["gizlilik.html", "index.html"]


@pytest.mark.parametrize("sayfa", SAYFALAR, ids=lambda p: p.name)
def test_e2_baslik_ve_bolgeler(sayfa: Path) -> None:
    etiket = _oku(sayfa)
    seviyeler = [int(t[1]) for t, _ in etiket if t in ("h1", "h2", "h3", "h4", "h5", "h6")]
    assert seviyeler.count(1) == 1 and seviyeler[0] == 1
    assert all(b - a <= 1 for a, b in zip(seviyeler, seviyeler[1:]))
    adlar = [t for t, _ in etiket]
    assert all(adlar.count(b) == 1 for b in ("header", "nav", "main", "footer"))


@pytest.mark.parametrize("sayfa", SAYFALAR, ids=lambda p: p.name)
def test_e2_atlama_baglantisi_ilk_odak(sayfa: Path) -> None:
    etiket = _oku(sayfa)
    ilk = next(o for t, o in etiket if t in ODAKLANIR)
    assert ilk.get("class") == "atla" and ilk.get("href") == "#icerik"
    assert any(t == "main" and o.get("id") == "icerik" for t, o in etiket)


@pytest.mark.parametrize("sayfa", SAYFALAR, ids=lambda p: p.name)
def test_e3_m1_lang_hreflang_viewport(sayfa: Path) -> None:
    etiket = _oku(sayfa)
    assert dict(etiket)["html"].get("lang") == "tr"
    hreflang = {o.get("hreflang") for t, o in etiket if t == "link" and o.get("rel") == "alternate"}
    assert hreflang == {"tr", "en", "x-default"}
    assert any(t == "meta" and o.get("name") == "viewport" and "width=device-width" in (o.get("content") or "")
               for t, o in etiket)
    assert any(t == "meta" and o.get("name") == "robots" and "noindex" in (o.get("content") or "")
               for t, o in etiket)


@pytest.mark.parametrize("sayfa", SAYFALAR, ids=lambda p: p.name)
def test_e5_gorsel_alt_ve_dekoratif(sayfa: Path) -> None:
    etiket = _oku(sayfa)
    assert all("alt" in o for t, o in etiket if t == "img")
    assert all(o.get("aria-hidden") == "true" for t, o in etiket if "cekirdek" in (o.get("class") or ""))
    assert all(o.get("href") for t, o in etiket if t == "a")


def test_css_odak_hareket_hedef() -> None:
    assert ":focus-visible" in CSS and "outline: 3px solid var(--vurgu)" in CSS  # E2
    assert "@media (prefers-reduced-motion: reduce)" in CSS and "animation: none" in CSS  # E4
    assert CSS.count("min-height: 2.75rem") >= 2  # M3: menü + düğme ≥44px (≥24px eşiği)
    assert "flex-wrap: wrap" in CSS and "overflow-wrap: anywhere" in CSS  # M5 + M2 yardımcı


def test_m13_atlama_odakta_gorunur() -> None:
    """E2/M13: .atla ekran dışında (top < 0) başlar, :focus'ta görünür konuma (top ≥ 0) gelir."""
    taban = re.search(r"\.atla\s*\{([^}]*)\}", CSS).group(1)
    odak = re.search(r"\.atla:focus\s*\{([^}]*)\}", CSS)
    assert re.search(r"\btop:\s*-", taban)
    assert odak and re.search(r"\btop:\s*\d", odak.group(1)), "`.atla:focus { top: … }` yok"
