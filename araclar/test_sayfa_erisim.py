"""Sayfa erişilebilirlik testleri: E2/E3/E5/M1 statik ölçütleri + E4/M3 CSS kuralları (km-074 iskelet-1).

km-074 denetim Ş4 (12-02): eski ``prototip/*.html`` iskelet sayfaları yayından kalkar (``yayinla.KALDIRILACAK``);
sayfa ölçütleri artık ÜRETİLEN sayfalarda (``_cikti``; korunan callback ve meta-refresh taşındı sayfaları hariç)
sınanır. Prototipe özgü ``noindex`` ve «iki prototip var» ölçütleri düştü; tek h1, bölgeler, atlama bağlantısı,
``lang``/``hreflang`` ve satır içi stil üretilen sayfada ayrıca ``cikti_denetle``nin işidir.
Tarayıcı ölçümü gerektirenler (M2 320px kaydırma, M4 %200 yakınlaştırma) burada DEĞİL.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from test_uret import KOK, cikti  # noqa: F401 (pytest fikstürü adıyla kaydedilir)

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


SAYFALAR = ("index.html", "404.html", "gizlilik/index.html", "en/index.html", "en/404.html", "en/privacy/index.html")


def test_sayfa_listesi_tam(cikti: Path) -> None:
    """Sınanan liste = üretilen sayfalar − korunan callback − meta-refresh taşındı sayfaları."""
    uretilen = {p.relative_to(cikti).as_posix() for p in cikti.rglob("*.html")
                if "entegrasyon" not in p.parts and 'http-equiv="refresh"' not in p.read_text(encoding="utf-8")}
    assert uretilen == set(SAYFALAR)


# Bilinen tek seviye atlaması: ana sayfada h1 → h3 «Baios nedir?» (bes_baslik_yerlesim_2026_12_02.md: özgün
# başlıklar bölüm içinde h3; başlık bloğunda h2 yok). Baios kararı; km-074 raporunda bulgu olarak iletildi.
BILINEN_ATLAMA = {"index.html": [(1, 3)], "en/index.html": [(1, 3)]}


@pytest.mark.parametrize("ad", SAYFALAR)
def test_e2_baslik_ve_bolgeler(cikti: Path, ad: str) -> None:
    etiket = _oku(cikti / ad)
    seviyeler = [int(t[1]) for t, _ in etiket if t in ("h1", "h2", "h3", "h4", "h5", "h6")]
    assert seviyeler.count(1) == 1 and seviyeler[0] == 1
    assert [(a, b) for a, b in zip(seviyeler, seviyeler[1:]) if b - a > 1] == BILINEN_ATLAMA.get(ad, [])
    adlar = [t for t, _ in etiket]
    assert all(adlar.count(b) == 1 for b in ("header", "nav", "main", "footer"))


@pytest.mark.parametrize("ad", SAYFALAR)
def test_e2_atlama_baglantisi_ilk_odak(cikti: Path, ad: str) -> None:
    etiket = _oku(cikti / ad)
    ilk = next(o for t, o in etiket if t in ODAKLANIR)
    assert ilk.get("class") == "atla" and ilk.get("href") == "#icerik"
    assert any(t == "main" and o.get("id") == "icerik" for t, o in etiket)


@pytest.mark.parametrize("ad", SAYFALAR)
def test_e3_m1_lang_hreflang_viewport(cikti: Path, ad: str) -> None:
    etiket = _oku(cikti / ad)
    assert dict(etiket)["html"].get("lang") == ("en" if ad.startswith("en/") else "tr")
    hreflang = {o.get("hreflang") for t, o in etiket if t == "link" and o.get("rel") == "alternate"}
    assert hreflang == {"tr", "en", "x-default"}
    assert any(t == "meta" and o.get("name") == "viewport" and "width=device-width" in (o.get("content") or "")
               for t, o in etiket)


@pytest.mark.parametrize("ad", SAYFALAR)
def test_e5_gorsel_alt_ve_dekoratif(cikti: Path, ad: str) -> None:
    etiket = _oku(cikti / ad)
    assert all("alt" in o for t, o in etiket if t == "img")
    assert all(o.get("aria-hidden") == "true" for t, o in etiket if "cekirdek" in (o.get("class") or ""))
    assert all(o.get("href") for t, o in etiket if t == "a")


def test_css_odak_hareket_hedef() -> None:
    assert "--baios-odak: 3px solid var(--baios-patina)" in CSS and "outline: var(--baios-odak)" in CSS  # E2
    assert re.search(r":focus-visible\s*\{\s*outline: var\(--baios-odak\)", CSS)
    assert "@media (prefers-reduced-motion: reduce)" in CSS and "animation: none" in CSS  # E4
    assert "--baios-hedef: 2.75rem" in CSS and CSS.count("min-height: var(--baios-hedef)") >= 2  # M3: ≥44px
    assert "flex-wrap: wrap" in CSS and "overflow-wrap: anywhere" in CSS  # M5 + M2 yardımcı


def test_m13_atlama_odakta_gorunur() -> None:
    """E2/M13: .atla ekran dışında (top < 0) başlar, :focus'ta görünür konuma (top ≥ 0) gelir."""
    taban = re.search(r"\.atla\s*\{([^}]*)\}", CSS).group(1)
    odak = re.search(r"\.atla:focus\s*\{([^}]*)\}", CSS)
    assert re.search(r"\btop:\s*-", taban)
    assert odak and re.search(r"\btop:\s*(\d|var\(--baios-space-\d\))", odak.group(1)), "`.atla:focus { top: … }` yok"


SATIR_ICI = re.compile(r"<style\b|(?<![\w-])style\s*=", re.IGNORECASE)
STIL_TARANAN = [KOK / "tema" / "temel.html"]  # üretilen sayfalar: cikti_denetle (aynı desen)


@pytest.mark.parametrize("sayfa", STIL_TARANAN, ids=lambda p: p.name)
def test_s4_satir_ici_stil_yasak_tek_kaynak_stil_css(sayfa: Path) -> None:
    """Ş4: tema/temel.html'de ``<style`` etiketi ve ``style=`` özniteliği yasak.

    Neden: ``kontrast.kullanim_hatalari`` yalnız ``tema/stil.css``'i okur; satır içi stil
    kontrast denetiminin dışında kalır (R3 mutantı yaşardı). Tek stil kaynağı stil.css bağlantısıdır.
    """
    metin = sayfa.read_text(encoding="utf-8")
    assert not SATIR_ICI.findall(metin), f"{sayfa.name}: satır içi stil {SATIR_ICI.findall(metin)}"
    stiller = [o.get("href") or "" for t, o in _oku(sayfa)
               if t == "link" and "stylesheet" in (o.get("rel") or "").lower().split()]
    assert len(stiller) == 1 and stiller[0].endswith("tema/stil.css"), stiller
