"""km-074 kimlik 1.0 site bekçileri: yasak sözcükler · harness bir kez · e-posta · korunan yollar · dizin dosyaları.

Brif (KM km-074 kimlik 1.0, 2026-12-02; ad İlker 12-02): TR ad özel ad «Baios Fabrika», ek kesmeyle
(«Baios Fabrika'yı/'nın/'yla»; küçük «fabrika», kesmesiz ek ve yalın «Fabrika» yok); «harness» her dilde tam bir kez;
ajan · çekirdek · core · AI-OS · sayısal iddia · araç/rakip adı · fiyat · indirme yok; Worker / Cloudflare / form
cümlesi, Xhalfe «prototip» cümlesi, «Bugün Baios'un kendi ortamlarında…» olgusu ve xhalfe.com yok. Gizlilik
``/gizlilik/`` ve ``/en/privacy/``; eski ``.html`` yolları yönlendirme sayfası. Üretim ``test_uret.cikti`` fikstüründen.
"""
from __future__ import annotations

import json
import re
from html import unescape
from pathlib import Path

import pytest

from test_uret import KOK, cikti  # noqa: F401 (pytest fikstürü adıyla kaydedilir)

DILLER = {"tr": ("index.html", "gizlilik/index.html"), "en": ("en/index.html", "en/privacy/index.html")}
YONLENDIRME = {"gizlilik.html": "/gizlilik/", "en/gizlilik.html": "/en/privacy/"}
KORUNAN = ("entegrasyon/isbasi/callback/index.html", "style.css", "robots.txt", "CNAME")
YASAK = [  # (desen, neden) — görünür metin + llms dosyaları; korunan dosyalar hariç
    (r"\bagents?\b|\bajan(lar)?\w*", "ajan adı/kavramı"), (r"çekirdek|cekirdek|\bcore\b", "çekirdek"),
    (r"\bAI[- ]?OS\b|işletim sistemi|operating system", "AI-OS"),
    (r"\bfiyat\w*|\bprice\w*|\bpricing\b|ücretsiz|\bfree\b", "fiyat"),
    (r"\bindir(in|mek)?\b|\bdownload\w*", "indirme"),
    (r"pip install|npm install|brew install|curl\s+\S+\s*\|\s*(ba)?sh", "kurulum komutu"),
    (r"kayıt ol|üye ol|(?<!no )sign[ -]?up|\bregister\b", "kayıt"), (r"\bdemo\b", "demo"),
    (r"\bclaude\b|\bcursor\b|copilot|\bdevin\b|\bcodex\b|windsurf|\baider\b|openai|anthropic|chatgpt|gemini",
     "rakip/araç adı"),
    (r"gdpr@|integrations@|xhalfe\.com", "eski adres"), (r"\+90|\b0\s?\(?\d{3}\)?\s?\d{3}\s?\d{2}", "telefon"),
    (r"\bconnector\w*|bağlayıcı", "bağlayıcı iddiası"),
    # sayısal iddia: rakam + tek boşluk + birim/nesne; Döngü faz numarası ayrı öğededir (``5</span><strong>Test``)
    (r"%\s?\d|(?<![\w§])\d+(?:[.,]\d+)? ?(%|×|x\b|kat\b|rol|role|faz|phase|kapı|gate|test|kural|rule|ekip|team|"
     r"proje|project|kullanıcı|user|müşteri|customer|saat|hour|gün\b|day)", "sayısal iddia"),
    (r"cloudflare|\bworkers?\b|işbaşı|isbasi", "Worker/Cloudflare/İşbaşı cümlesi"),
    (r"form üzerinden|through the form|iletişim formu|contact form|m\.\s?5/2", "form cümlesi"),
    (r"prototip|prototype", "Xhalfe prototip cümlesi"),
    (r"kendi ortamlarında çalışıyor|own environments", "«Bugün Baios'un kendi ortamlarında» olgusu"),
]


def _metin(html: str) -> str:
    """Görünür metin (etiketler, betik ve yorumlar atılır; varlıklar çözülür)."""
    html = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", " ", html, flags=re.S)
    return unescape(re.sub(r"<[^>]+>", " ", html))


def _sayfa(cikti_: Path, ad: str) -> str:
    return (cikti_ / ad).read_text(encoding="utf-8")


def _taranan(cikti_: Path) -> dict[str, str]:
    """Korunan olmayan HTML sayfaların görünür metni + ``<title>``/meta içerikleri + llms dosyaları."""
    sonuc: dict[str, str] = {}
    for p in sorted(cikti_.rglob("*.html")):
        ad = p.relative_to(cikti_).as_posix()
        if ad not in KORUNAN:
            html = p.read_text(encoding="utf-8")
            sonuc[ad] = _metin(html) + " " + " ".join(unescape(m) for m in re.findall(r'content="([^"]*)"', html))
    for ad in ("llms.txt", "llms-full.txt"):
        sonuc[ad] = _sayfa(cikti_, ad)
    return sonuc


@pytest.mark.parametrize(("desen", "neden"), YASAK, ids=[n for _, n in YASAK])
def test_yasak_sozcuk_yok(cikti: Path, desen: str, neden: str) -> None:
    bulgu = {ad: re.findall(desen, m, flags=re.I) for ad, m in _taranan(cikti).items()}
    assert {ad: b for ad, b in bulgu.items() if b} == {}, neden


@pytest.mark.parametrize("ornek", [
    "Claude ile çalışır", "fiyat listesi", "Download now", "pip install baios", "demo iste", "Kayıt ol",
    "integrations@baios.dev", "18 kapı", "AI agent", "çekirdek mimari", "the core", "Baios AI-OS", "3x faster",
    "%40 daha hızlı", "40% faster", "12 rol", "Cloudflare Worker", "form üzerinden ilettiğiniz", "prototip aşaması",
    "Bugün Baios'un kendi ortamlarında çalışıyor", "xhalfe.com", "Sign up today"])
def test_yasak_tarayici_yakalar(ornek: str) -> None:
    """Desenler boş değil: örnek cümlelerin her biri en az bir deseni tetikler."""
    assert any(re.search(d, ornek, flags=re.I) for d, _ in YASAK), ornek


@pytest.mark.parametrize("ornek", ["no form, no account, no sign-up", "form yok, hesap yok, kayıt yok",
                                   "kural 7 (P9)", "§P40", "Baios · 2026"])
def test_yasak_tarayici_muaf(ornek: str) -> None:
    """Gizlilik metnindeki olumsuz kalıp ve kaynak etiketleri yasak sayılmaz."""
    assert not any(re.search(d, ornek, flags=re.I) for d, _ in YASAK), ornek


# TR ad (İlker 12-02): özel ad «Baios Fabrika»; ek yalnız kesmeyle ve yalnız sitede kullanılan üç ek.
AD_TR = re.compile(r"Baios Fabrika(?:'(?:yı|nın|yla))?(?![\w'])")


def _ad_ihlali(metin: str) -> list[str]:
    """TR ad kuralını bozan geçişler: küçük «fabrika…», kesmesiz ek («Fabrikayı»), «Baios»suz ya da tanımsız ek."""
    ihlal = re.findall(r"fabrika\w*", metin) + re.findall(r"Fabrika\w+", metin)
    if len(re.findall(r"fabrika", metin, re.I)) != len(AD_TR.findall(metin)):
        ihlal.append("«Baios Fabrika['yı|'nın|'yla]» kalıbı dışında «Fabrika»")
    return ihlal


def test_fabrika_yalniz_baios_fabrika(cikti: Path) -> None:
    """TR: «Fabrika» yalnız «Baios Fabrika» özel adında, ek kesmeyle; EN: «factory» yalnız «Baios factory»."""
    for ad, metin in _taranan(cikti).items():
        assert _ad_ihlali(metin) == [], ad
        assert len(re.findall(r"factory", metin, re.I)) == len(re.findall(r"Baios factory", metin)), ad


@pytest.mark.parametrize("ornek", ["Baios fabrika", "Baios fabrikası", "Baios fabrikayı", "Baios Fabrikayı",
                                   "Baios Fabrikanın", "Baios Fabrikayla", "Baios Fabrikası", "Baios Fabrika'sı",
                                   "Fabrika'yı kur", "Fabrika ve Xhalfe", "Baios Fabrika'yıda"])
def test_ad_tarayici_yakalar(ornek: str) -> None:
    assert _ad_ihlali(ornek), ornek


@pytest.mark.parametrize("ornek", ["Baios Fabrika ve Xhalfe", "Neden Baios Fabrika'yı kullanmalısın?",
                                   "Baios Fabrika'nın bir bileşenidir", "Baios Fabrika'yla birlikte.",
                                   "the Baios factory", "Baios Fabrika."])
def test_ad_tarayici_muaf(ornek: str) -> None:
    assert _ad_ihlali(ornek) == [], ornek


@pytest.mark.parametrize("dil", list(DILLER))
def test_harness_dil_basina_bir_kez(cikti: Path, dil: str) -> None:
    toplam = sum(len(re.findall(r"harness", _metin(_sayfa(cikti, ad)), re.I)) for ad in DILLER[dil])
    assert toplam == 1


def test_eposta_yalniz_baios(cikti: Path) -> None:
    adresler = {a for m in _taranan(cikti).values() for a in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", m)}
    assert adresler == {"baios@baios.dev"}


def test_korunan_bayt_bayt(cikti: Path) -> None:
    for y in KORUNAN:
        assert (cikti / y).read_bytes() == (KOK / y).read_bytes(), y


def test_sitemap_ve_llms(cikti: Path) -> None:
    locs = re.findall(r"<loc>([^<]+)</loc>", _sayfa(cikti, "sitemap.xml"))
    beklenen = ["https://baios.dev/", "https://baios.dev/en/", "https://baios.dev/en/privacy/",
                "https://baios.dev/gizlilik/"]
    assert locs == beklenen
    kisa, tam = _sayfa(cikti, "llms.txt"), _sayfa(cikti, "llms-full.txt")
    for url in beklenen:
        assert f"({url})" in kisa and f"URL: {url}\n" in tam, url
    assert "gizlilik.html" not in kisa + tam and "404" not in kisa and "callback" not in kisa + tam
    assert "<!--" not in tam and "<" not in tam
    for dosya in ("ana_tr.json", "ana_en.json"):  # ana sayfa düz metni JSON'dan; boş gövde yorumu değil
        assert _json_h1(dosya) in tam, dosya
    assert "Sitemap: https://baios.dev/sitemap.xml" in _sayfa(cikti, "robots.txt")  # korunan robots → üretilen harita


def _json_h1(dosya: str) -> str:
    """``veri/<dosya>`` içindeki h1 metni (llms-full'de aranır)."""
    return json.loads((KOK / "veri" / dosya).read_text(encoding="utf-8"))["baslik"]["h1"]


@pytest.mark.parametrize(("ad", "hedef"), sorted(YONLENDIRME.items()))
def test_eski_gizlilik_yolu_yonlendirir(cikti: Path, ad: str, hedef: str) -> None:
    html = _sayfa(cikti, ad)
    assert f'<meta http-equiv="refresh" content="0; url={hedef}">' in html
    assert f'<link rel="canonical" href="https://baios.dev{hedef}">' in html
    assert f'href="{hedef}"' in html and '<meta name="robots" content="noindex">' in html
    assert (cikti / hedef.strip("/") / "index.html").is_file()


@pytest.mark.parametrize(("ad", "dil", "es"), [("gizlilik/index.html", "tr", "/en/privacy/"),
                                               ("en/privacy/index.html", "en", "/gizlilik/")])
def test_gizlilik_yolu_ve_hreflang(cikti: Path, ad: str, dil: str, es: str) -> None:
    html = _sayfa(cikti, ad)
    yol = "/" + ad.removesuffix("index.html")
    assert f'<html lang="{dil}">' in html and f'<link rel="canonical" href="https://baios.dev{yol}">' in html
    alternatif = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="https://baios.dev([^"]+)">', html))
    assert alternatif == {dil: yol, ("en" if dil == "tr" else "tr"): es, "x-default": "/gizlilik/"}
    assert html.count("<h1") == 1 and "<form" not in html and "<script" not in html
