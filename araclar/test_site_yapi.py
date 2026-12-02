"""km-074 kimlik 1.0 yapı bekçileri: bölüm sırası ve çapalar · beş h3 · menü · form yok · iki mailto · slogan ·
yazı tipi yalnız yerel (araclar/test_yazi_tipi.py ayrıntı) ve dış kaynak yok · marka varlıkları.

Otorite: baios ``design_system_1_0/README.md`` «Site yapısı» (UstBant → BaslikBlogu → Sorun → Düzen → Döngü → Kanıt
→ Güven → ReferansSeridi → IletisimBlogu) ve ``bes_baslik_yerlesim_2026_12_02.md`` (beş başlık h3, çapalar).
Üretim ``test_uret.cikti`` fikstüründen (tmp).
"""
from __future__ import annotations

import json
import re
from html import unescape
from pathlib import Path

import pytest

import yazi_tipi
from test_site_donusu import KORUNAN, _sayfa
from test_uret import KOK, cikti  # noqa: F401 (pytest fikstürü adıyla kaydedilir)

ANA = {"tr": "index.html", "en": "en/index.html"}
ONEK = {"tr": "/", "en": "/en/"}
BOLUM_SIRASI = [("baios-baslik", ""), ("baios-bolum", "sorun"), ("baios-bolum", "duzen"), ("baios-bolum", "dongu"),
                ("baios-bolum", "kanit"), ("baios-bolum", "guven"), ("baios-serit", "xhalfe"),
                ("baios-iletisim", "iletisim")]
BES_BASLIK = {  # çapa → (kapsayan bölüm, JSON yolu)
    "baios-nedir": ("baslik", ("baslik", "alt_baslik")), "neden": ("duzen", ("duzen", "neden", "baslik")),
    "sifirdan-mi": ("duzen", ("duzen", "sifirdan", "baslik")),
    "kontrol-merkezi": ("duzen", ("duzen", "kontrol_merkezi", "baslik")),
    "nasil-kurarsin": ("iletisim", ("iletisim", "kurulum", "baslik")),
}
MENU = {"tr": ["Sorun", "Düzen", "Döngü", "Kanıt", "Güven", "Xhalfe"],
        "en": ["Problem", "Order", "Cycle", "Proof", "Trust", "Xhalfe"]}
MAILTO = {"tr": {"mailto:baios@baios.dev?subject=Erken%20eri%C5%9Fim%20listesi",
                 "mailto:baios@baios.dev?subject=Birlikte%20kural%C4%B1m"},
          "en": {"mailto:baios@baios.dev?subject=Early%20access%20list",
                 "mailto:baios@baios.dev?subject=Let%27s%20build%20it%20together"}}
SLOGAN = {"tr": "Önce düzen, sonra hız.", "en": "Order first. Speed follows."}
GIZLILIK = {"tr": "/gizlilik/", "en": "/en/privacy/"}


def _veri(dil: str) -> dict:
    return json.loads((KOK / "veri" / f"ana_{dil}.json").read_text(encoding="utf-8"))


def _bolumler(html: str) -> dict[str, str]:
    """Bölüm kimliği (hero için ``baslik``) → bölüm HTML'i."""
    sonuc = {}
    for _sinif, kimlik, govde in re.findall(r'<section class="([^"]+)"(?: id="([^"]+)")?[^>]*>(.*?)</section>', html,
                                           re.S):
        sonuc[kimlik or "baslik"] = govde
    return sonuc


def _sayfalar(cikti_: Path) -> list[Path]:
    return [p for p in sorted(cikti_.rglob("*.html")) if p.relative_to(cikti_).as_posix() not in KORUNAN]


@pytest.mark.parametrize("dil", list(ANA))
def test_bolum_sirasi_ve_capalar(cikti: Path, dil: str) -> None:
    html = _sayfa(cikti, ANA[dil])
    sira = re.findall(r'<section class="([^"]+)"(?: id="([^"]+)")?', html)
    assert sira == BOLUM_SIRASI
    assert html.index('<header class="baios-ustbant">') < html.index("<main") < html.index("</main>") < html.index(
        '<footer class="baios-altbilgi">')
    assert html.count("<h1") == 1 and '<h1 id="baslik">' in html
    bolum = _bolumler(html)
    for kimlik in ("sorun", "duzen", "dongu", "kanit", "guven", "iletisim"):
        assert bolum[kimlik].count("<h2") == 1, kimlik
    assert re.search(r'<p class="baios-serit__ust" id="xhalfe-ust">', bolum["xhalfe"])


@pytest.mark.parametrize("dil", list(ANA))
def test_bes_baslik_h3_capalari(cikti: Path, dil: str) -> None:
    html = _sayfa(cikti, ANA[dil])
    bolum, veri = _bolumler(html), _veri(dil)
    assert [k for k in re.findall(r'<h3 id="([^"]+)"', html)] == list(BES_BASLIK)
    for capa, (kapsayan, yol) in BES_BASLIK.items():
        metin = veri
        for anahtar in yol:
            metin = metin[anahtar]
        assert f'<h3 id="{capa}">{metin}</h3>' in unescape(bolum[kapsayan]), capa
    assert len(set(re.findall(r'\bid="([^"]+)"', html))) == len(re.findall(r'\bid="([^"]+)"', html))  # tekil


@pytest.mark.parametrize("dil", list(ANA))
def test_menu_bes_baslik_ve_xhalfe(cikti: Path, dil: str) -> None:
    for ad in (ANA[dil], GIZLILIK[dil].strip("/") + "/index.html"):
        nav = re.search(r"<nav [^>]*>(.*?)</nav>", _sayfa(cikti, ad), re.S).group(1)
        ogeler = re.findall(r'<a href="([^"]+)">([^<]+)</a>', nav)
        assert [unescape(e) for _, e in ogeler] == MENU[dil], ad
        assert [h for h, _ in ogeler] == [f"{ONEK[dil]}#{k}" for k in ("sorun", "duzen", "dongu", "kanit", "guven",
                                                                      "xhalfe")], ad


@pytest.mark.parametrize("dil", list(ANA))
def test_iki_mailto_ve_duz_adres(cikti: Path, dil: str) -> None:
    html = _sayfa(cikti, ANA[dil])
    assert set(re.findall(r'href="(mailto:[^"]+)"', html)) == MAILTO[dil]
    erken, birlikte = sorted(MAILTO[dil], key=lambda m: "Erken" not in m and "Early" not in m)
    ust = re.search(r'<div class="baios-ustbant__yan">(.*?)</div>', html, re.S).group(1)
    assert f'<a class="baios-dugme baios-dugme--kucuk" href="{erken}">' in ust
    iletisim = _bolumler(html)["iletisim"]
    assert iletisim.count(f'href="{erken}"') == 1 and iletisim.count(f'href="{birlikte}"') == 1
    assert '<p class="baios-iletisim__adres">baios@baios.dev</p>' in iletisim
    assert f'<a href="{GIZLILIK[dil]}">' in iletisim


def test_form_yok(cikti: Path) -> None:
    for p in _sayfalar(cikti):
        html = p.read_text(encoding="utf-8")
        for iz in ("<form", "<input", "<textarea", "<select", "<script", "<noscript", "<iframe", "data-uc="):
            assert iz not in html, (p.name, iz)
    assert not list(cikti.rglob("*.js")) and not (KOK / "tema" / "form.js").exists()
    assert not (KOK / "araclar" / "bolumler.py").exists()
    yaml = (KOK / "site.yaml").read_text(encoding="utf-8")
    assert not re.search(r"^form:|\bform_\w+:", yaml, re.M)


@pytest.mark.parametrize("dil", list(ANA))
def test_slogan_altbilgide_tek(cikti: Path, dil: str) -> None:
    for ad in (ANA[dil], GIZLILIK[dil].strip("/") + "/index.html"):
        html = _sayfa(cikti, ad)
        altbilgi = html[html.index('<footer class="baios-altbilgi">'):]
        govde = html[html.index("<body>"):]  # og:image:alt görseli betimler; görünür slogan tek
        assert f"<p>{SLOGAN[dil]}</p>" in altbilgi and govde.count(SLOGAN[dil]) == 1, ad
        assert f'<a href="{GIZLILIK[dil]}">' in altbilgi
    assert "!" not in SLOGAN[dil] and SLOGAN[dil] != SLOGAN[dil].upper()


def test_yazi_tipi_yerel_ve_dis_kaynak_yok(cikti: Path) -> None:
    """İlker 12-02 «yazı a»: @font-face var ama yalnız göreli yerel yol; dış alan adı, @import, kök dışı url yok."""
    css = re.sub(r"/\*.*?\*/", "", (cikti / "tema" / "stil.css").read_text(encoding="utf-8"), flags=re.S)
    assert "@import" not in css and "//" not in css and "http" not in css.lower()
    dosyalar = yazi_tipi.basvurular(css)  # url() yalnız @font-face içinde, yerel ve göreli (değilse YaziHatasi)
    assert dosyalar and all(y.startswith("tema/yazi/") and y.endswith(".woff2") for y in dosyalar)
    assert sorted(p.relative_to(cikti).as_posix() for p in cikti.rglob("*")
                  if p.suffix in yazi_tipi.YAZI_UZANTI) == sorted(dosyalar)
    for p in _sayfalar(cikti):
        html = p.read_text(encoding="utf-8")
        kaynaklar = re.findall(r'<(?:link|script|img|source)\b[^>]*?\b(?:src|srcset|href)="([^"]+)"', html)
        kaynaklar = [k for k in kaynaklar if not re.search(r'rel="(canonical|alternate)"', html.split(k)[0][-80:])]
        assert all(k.startswith("/") and not k.startswith("//") for k in kaynaklar), (p.name, kaynaklar)
        baglar = re.findall(r'<a\b[^>]*\bhref="([^"]+)"', html)
        assert all(re.match(r"(/(?!/)|#|mailto:baios@baios\.dev)", b) for b in baglar), (p.name, baglar)
        etiketler = " ".join(re.findall(r"<[^>]+>", html)).lower()  # metin değil, öznitelikler («cookies: none»)
        assert not re.search(r"fonts\.googleapis|gstatic|cookie|analytics|gtag|plausible", etiketler), p.name


@pytest.mark.parametrize("ad", ["index.html", "en/index.html", "gizlilik/index.html", "en/privacy/index.html"])
def test_marka_bas_ve_logo(cikti: Path, ad: str) -> None:
    html = _sayfa(cikti, ad)
    for satir in ('<link rel="icon" href="/tema/marka/favicon.svg" type="image/svg+xml">',
                  '<link rel="apple-touch-icon" href="/tema/marka/apple-touch-icon-180.png">',
                  '<meta property="og:image" content="https://baios.dev/tema/marka/og-1200x630.png">',
                  '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">'):
        assert satir in html, satir
    assert re.search(r'<a class="baios-ustbant__logo" href="/(en/)?" aria-label="[^"]+"><picture><source '
                     r'srcset="/tema/marka/baios-logo-koyu-zemin.svg" media="\(prefers-color-scheme: dark\)">', html)
    for yol in re.findall(r'(?:src|srcset|href)="(/tema/marka/[^"]+)"', html):
        assert (cikti / yol.lstrip("/")).read_bytes() == (KOK / yol.lstrip("/")).read_bytes(), yol


@pytest.mark.parametrize("dil", list(ANA))
def test_xhalfe_seridi_ve_kapi_isareti(cikti: Path, dil: str) -> None:
    bolum = _bolumler(_sayfa(cikti, ANA[dil]))
    assert '<img src="/tema/marka/xhalfe-logo-koyu-zemin.svg" alt="Xhalfe" width="315" height="120">' in bolum["xhalfe"]
    assert '<a href="#kanit">' in bolum["xhalfe"] and "http" not in bolum["xhalfe"]
    assert 'srcset="/tema/marka/baios-isaret-koyu-zemin.svg"' in bolum["dongu"]
    assert '<img src="/tema/marka/baios-isaret-acik-zemin.svg" alt=""' in bolum["dongu"]  # süs: boş alt
