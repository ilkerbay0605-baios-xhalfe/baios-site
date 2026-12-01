"""km-074 site dönüşü bekçileri: yasak sözcükler · iki çağrı · form yapısı · korunan yollar · dizin dosyaları.

Brif (KM km-074 site dönüşü, 2026-12-02): tek sayfa, çapalı bölümler; «Baios fabrikası» (yalın «fabrika» yok);
«harness» her dilde tam bir kez; ajan/çekirdek/rakip adı, indirme, kurulum komutu, fiyat, kayıt, demo yok;
iki çağrı (#iletisim); iletişim yalnız baios@baios.dev + form. Üretim ``test_uret.cikti`` fikstüründen (tmp).
"""
from __future__ import annotations

import re
from html import unescape
from pathlib import Path

import pytest

from test_uret import KOK, cikti  # noqa: F401 (pytest fikstürü adıyla kaydedilir)
from yaml_alt import yaml_oku

DILLER = {"tr": ("index.html", "gizlilik.html"), "en": ("en/index.html", "en/gizlilik.html")}
KORUNAN = ("entegrasyon/isbasi/callback/index.html", "style.css", "robots.txt", "CNAME")
YASAK = [  # (desen, neden) — görünür metin + llms dosyaları; korunan dosyalar hariç
    (r"\bagents?\b|\bajan(lar)?\w*", "ajan adı/kavramı"), (r"çekirdek|cekirdek|\bcore\b", "çekirdek"),
    (r"\bfiyat\w*|\bprice\w*|\bpricing\b|ücretsiz|\bfree\b", "fiyat"),
    (r"\bindir(in|mek)?\b|\bdownload\w*", "indirme"),
    (r"pip install|npm install|brew install|curl\s+\S+\s*\|\s*(ba)?sh", "kurulum komutu"),
    (r"kayıt ol|üye ol|sign[ -]?up|\bregister\b", "kayıt"), (r"\bdemo\b", "demo"),
    (r"\bclaude\b|\bcursor\b|copilot|\bdevin\b|\bcodex\b|windsurf|\baider\b|openai|anthropic|chatgpt|gemini",
     "rakip/araç adı"),
    (r"gdpr@|integrations@|xhalfe\.com", "eski adres"), (r"\+90|\b0\s?\(?\d{3}\)?\s?\d{3}\s?\d{2}", "telefon"),
    (r"\bconnector\w*|bağlayıcı", "bağlayıcı iddiası"), (r"\d+\s*(kapı|gate)", "kapı sayısı"),
]


def _metin(html: str) -> str:
    """Görünür metin (etiketler, betik ve yorumlar atılır; varlıklar çözülür)."""
    html = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", " ", html, flags=re.S)
    return unescape(re.sub(r"<[^>]+>", " ", html))


def _sayfa(cikti_: Path, ad: str) -> str:
    return (cikti_ / ad).read_text(encoding="utf-8")


def _taranan(cikti_: Path) -> dict[str, str]:
    """Korunan olmayan HTML sayfaların görünür metni + llms dosyaları."""
    sonuc = {p.relative_to(cikti_).as_posix(): _metin(p.read_text(encoding="utf-8"))
             for p in sorted(cikti_.rglob("*.html")) if p.relative_to(cikti_).as_posix() not in KORUNAN}
    for ad in ("llms.txt", "llms-full.txt"):
        sonuc[ad] = _sayfa(cikti_, ad)
    return sonuc


@pytest.mark.parametrize(("desen", "neden"), YASAK, ids=[n for _, n in YASAK])
def test_yasak_sozcuk_yok(cikti: Path, desen: str, neden: str) -> None:
    bulgu = {ad: re.findall(desen, m, flags=re.I) for ad, m in _taranan(cikti).items()}
    assert {ad: b for ad, b in bulgu.items() if b} == {}, neden


def test_yasak_tarayici_yakalar() -> None:
    """Desenler boş değil: örnek cümlelerin her biri en az bir deseni tetikler."""
    for ornek in ("Claude ile çalışır", "fiyat listesi", "Download now", "pip install baios", "demo iste",
                  "Kayıt ol", "integrations@baios.dev", "18 kapı", "AI agent", "çekirdek mimari"):
        assert any(re.search(d, ornek, flags=re.I) for d, _ in YASAK), ornek


def test_fabrika_yalniz_baios_fabrikasi(cikti: Path) -> None:
    """«fabrika» / «factory» yalnız «Baios fabrika…» / «Baios factory» kalıbında (yalın kullanım yok)."""
    for ad, metin in _taranan(cikti).items():
        assert len(re.findall(r"fabrika", metin, re.I)) == len(re.findall(r"Baios fabrika", metin)), ad
        assert len(re.findall(r"factory", metin, re.I)) == len(re.findall(r"Baios factory", metin)), ad


@pytest.mark.parametrize("dil", list(DILLER))
def test_harness_dil_basina_bir_kez(cikti: Path, dil: str) -> None:
    toplam = sum(len(re.findall(r"harness", _metin(_sayfa(cikti, ad)), re.I)) for ad in DILLER[dil])
    assert toplam == 1


@pytest.mark.parametrize(("ad", "dil"), [("index.html", "tr"), ("en/index.html", "en")])
def test_iki_cagri_iletisime(cikti: Path, ad: str, dil: str) -> None:
    html = _sayfa(cikti, ad)
    ui = yaml_oku((KOK / "site.yaml").read_text(encoding="utf-8"))["arayuz"]
    dugmeler = re.findall(r'<a class="dugme[^"]*" href="([^"]+)" data-konu="([^"]+)">([^<]+)</a>', html)
    assert [(h, k, unescape(m)) for h, k, m in dugmeler] == [
        ("#iletisim", "erken-erisim", ui["cta_erken"][dil]), ("#iletisim", "birlikte-kuralim", ui["cta_birlikte"][dil])]
    assert html.count('<a class="dugme') == 2 and 'id="iletisim"' in html


@pytest.mark.parametrize(("ad", "dil", "gizlilik"), [("index.html", "tr", "/gizlilik.html"),
                                                     ("en/index.html", "en", "/en/gizlilik.html")])
def test_form_yapisi(cikti: Path, ad: str, dil: str, gizlilik: str) -> None:
    html = _sayfa(cikti, ad)
    form = re.search(r"<form\b[^>]*>.*?</form>", html, re.S)
    assert form and html.count("<form") == 1
    bas, govde = form.group(0).split(">", 1)
    assert " hidden" in bas and 'data-uc="https://' in bas and f'data-dil="{dil}"' in bas
    for durum in ("basari", "alan", "cok", "hata", "bekle"):
        assert f'data-{durum}="' in bas, durum
    for alan in ("ad", "eposta", "ileti"):
        assert re.search(rf'name="{alan}"[^>]*required', govde), alan
    assert re.findall(r'<option value="([^"]+)"', govde) == ["erken-erisim", "birlikte-kuralim", "diger"]
    for kimlik in re.findall(r'\bid="(f-[a-z]+)"', govde):
        assert f'<label for="{kimlik}">' in govde, kimlik  # her alanın görünür etiketi
    assert re.search(r'<div class="tuzak" aria-hidden="true">.*name="web_sitesi"[^>]*tabindex="-1"'
                     r'[^>]*autocomplete="off"', govde, re.S)
    assert '<p class="durum" role="status" aria-live="polite"></p>' in govde
    assert re.search(rf'<p class="kvkk">[^<]*Baios Teknoloji Limited Şirketi[^<]*<a href="{gizlilik}">', govde)
    assert re.search(r'<noscript>.*<a href="mailto:baios@baios.dev">baios@baios.dev</a>.*</noscript>', html, re.S)
    assert '<script src="/tema/form.js" defer></script>' in html and "<script>" not in html


def test_eposta_yalniz_baios(cikti: Path) -> None:
    adresler = {a for m in _taranan(cikti).values() for a in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", m)}
    assert adresler == {"baios@baios.dev"}


@pytest.mark.parametrize(("ad", "baslik", "olgu"), [
    ("index.html", "Baios Kontrol Merkezi: bütün ortamlarını ve altyapını tek yerden izle ve yönet",
     "Bugün Baios'un kendi ortamlarında çalışıyor; dışarıya kurulum hedeftir"),
    ("en/index.html", "Baios Control Center: watch and manage every environment and its infrastructure from one place",
     "Today it runs in Baios's own environments; installing it elsewhere is a target"),
])
def test_kontrol_merkezi_basligi_ve_bugun_olgusu(cikti: Path, ad: str, baslik: str, olgu: str) -> None:
    html = unescape(_sayfa(cikti, ad))
    assert f'<h2 id="kontrol-merkezi">{baslik}</h2>' in html and olgu in html


@pytest.mark.parametrize("ad", ["index.html", "en/index.html"])
def test_bolum_sirasi_ve_xhalfe_yer_tutucu(cikti: Path, ad: str) -> None:
    html = _sayfa(cikti, ad)
    sira = re.findall(r'<h2 id="([^"]+)"', html)
    assert sira == ["nedir", "neden", "sifirdan-mi", "kurulum", "kontrol-merkezi", "xhalfe", "iletisim"]
    assert re.search(r'<div class="gorsel-kutu" role="img" aria-label="[^"]+"></div>', html)
    assert "<img" not in html and "xhalfe.com" not in html.lower()


def test_korunan_bayt_bayt(cikti: Path) -> None:
    for y in KORUNAN:
        assert (cikti / y).read_bytes() == (KOK / y).read_bytes(), y


def test_sitemap_ve_llms(cikti: Path) -> None:
    locs = re.findall(r"<loc>([^<]+)</loc>", _sayfa(cikti, "sitemap.xml"))
    beklenen = ["https://baios.dev/", "https://baios.dev/en/", "https://baios.dev/en/gizlilik.html",
                "https://baios.dev/gizlilik.html"]
    assert locs == beklenen
    kisa, tam = _sayfa(cikti, "llms.txt"), _sayfa(cikti, "llms-full.txt")
    for url in beklenen:
        assert f"({url})" in kisa and f"URL: {url}\n" in tam, url
    assert "404" not in kisa and "callback" not in kisa + tam and "<!--" not in tam
    assert "Sitemap: https://baios.dev/sitemap.xml" in _sayfa(cikti, "robots.txt")  # korunan robots → üretilen harita


@pytest.mark.parametrize(("ad", "basliklar"), [
    ("gizlilik.html", ("Veri sorumlusu", "İletişim formu ve e-posta", "Yerelde ne saklanıyor")),
    ("en/gizlilik.html", ("Data controller", "Contact form and e-mail", "What is stored locally")),
])
def test_gizlilik_icerigi(cikti: Path, ad: str, basliklar: tuple[str, ...]) -> None:
    metin = _metin(_sayfa(cikti, ad))
    assert "Baios Teknoloji Limited Şirketi" in metin and "Gaziantep, Türkiye" in metin
    assert "baios@baios.dev" in metin and "Cloudflare" in metin
    for b in basliklar:
        assert b in metin, b
    assert not re.search(r"KVKK'?(ya|ye)? (göre|uyumlu) tasarlan|designed (for|to comply with) KVKK", metin, re.I)
