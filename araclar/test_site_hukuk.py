"""km-074 kimlik 1.0 gizlilik bekçileri: P-2 (TR) ve P-3 (EN) cümleleri kelimesi kelimesine, düşen hükümler yok.

Kaynak: baios ``site_2026_12_01/kimlik_patron_doldurur_2026_12_02.md`` P-2 / P-3 «Gizlilik (EN, /en/privacy)»
(5481d636 + posta 9ffc84f6: adres iki dilde de Başvuru / Requests paragrafının son cümlesi).
Form yok ⇒ km-074 hukuk hükmündeki form cümleleri (m.5/2-f, Cloudflare ABD aktarımı, Worker) ve İşbaşı dönüş
sayfası cümlesi düşer; yalnız saklama (iki yıl) ve Migadu alıcı cümlesi kalır. Analitik ve çerez: yok (KM ölçer,
``test_site_yapi``). Xhalfe şeridi teyitli cümleyi taşır; eski «prototip» cümlesi yoktur. Üretim ``test_uret.cikti``.
"""
from __future__ import annotations

import re
from html import unescape
from pathlib import Path

import pytest

from test_site_donusu import _metin, _sayfa
from test_uret import KOK, cikti  # noqa: F401 (pytest fikstürü adıyla kaydedilir)

GIZLILIK = {
    "gizlilik/index.html": (
        "Baios Fabrika ve Xhalfe senin ortamında çalışır; Baios'un sunucusu yoktur. Kurduğun kanallar verini o "
        "sağlayıcıya senin anahtarınla taşır. Baios yalnız bu siteyi ziyaretinde ve bizimle iletişiminde oluşan "
        "veriden sorumludur.",
        "Veri sorumlusu. Bu site ve bizimle kurduğun iletişim bakımından veri sorumlusu Baios Teknoloji Limited "
        "Şirketi'dir. Baios Fabrika'yı ya da Xhalfe'yi kendi ortamına kurduğunda orada işlenen verinin sorumlusu "
        "sensin; Baios bu veriye erişmez.",
        "Sitede oluşan veri. Bu sitede form yok, hesap yok, kayıt yok. Bize ulaşmanın tek yolu e-posta "
        "bağlantılarıdır. Yazdığında e-posta adresin, adın (yazdıysan) ve iletinin içeriği bize ulaşır; yalnız sana "
        "yanıt vermek için kullanılır, pazarlama için kullanılmaz. Analitik ve çerez: yok.",
        "Saklama. E-posta yazışması, talebin sonuçlandıktan sonra en çok iki yıl saklanır ve sonra silinir. Posta "
        "kutumuz Migadu-Mail GmbH (İsviçre) sunucularında barınır.",
        "Başvuru. Verin hakkında bilgi almak, düzeltme ya da silme istemek için: baios@baios.dev. Başvurun en geç "
        "otuz gün içinde yanıtlanır. Adres: Gaziantep, Türkiye.",
    ),
    "en/privacy/index.html": (
        "The Baios factory and Xhalfe run in your environment; Baios has no server. The channels you set up carry "
        "your data to that provider with your own key. Baios is responsible only for the data that arises when you "
        "visit this site and when you contact us.",
        "Data controller. For this site and your contact with us, the data controller is Baios Teknoloji Limited "
        "Şirketi (Türkiye).",
        "Data that arises on this site. No form, no account, no sign-up; the only way to reach us is the e-mail "
        "links. When you write, your e-mail address, your name if you give it and the content of your message reach "
        "us; they are used only to answer you, never for marketing. Analytics and cookies: none.",
        "Retention. E-mail correspondence is kept at most two years after your request is settled, then deleted. "
        "Our mailbox is hosted on Migadu-Mail GmbH (Switzerland) servers.",
        "Requests. To access, correct or delete your data write to baios@baios.dev; you receive an answer within "
        "thirty days at the latest. Address: Gaziantep, Türkiye.",
    ),
}
XHALFE = {
    "index.html": "Xhalfe, dil modelinden bağımsız semantik kabuk. Baios Fabrika üzerinde geliştirildi. Bu sayfada "
                  "anlatılan düzenin her gün çalıştığı yer burası.",
    "en/index.html": "Xhalfe, a semantic shell independent of the language model. Developed on the Baios factory. "
                     "This is where the order described on this page runs every day.",
}
# Düşen hükümler (form yok) ve dayanak maddesi (m.9, avukat görüşü bekler); eski alıcı/akış ifadeleri.
YASAK_GIZLILIK = (
    r"\bm\.\s?9\b|\bmadde\s+9\b|\bArt(icle|\.)\s?9\b|standart sözleşme|standard contract|yeterlilik kararı|adequacy",
    r"VERBİS|VERBIS|avukat|lawyer", r"açık rıza|explicit consent", r"m\.\s?5/2|meşru menfaat|legitimate interest",
    r"Cloudflare|Worker|GitHub|İşbaşı|Isbasi|authoris|yetkilendirme", r"form üzerinden|through the form|form ileti",
    r"\b2 yıl|\b2 years|KVKK'?(ya|ye)? (göre|uyumlu)|comply with KVKK",
)


def _duz(metin: str) -> str:
    """Boşlukları tekler; bağlantı sınırında kalan boşluğu noktalamadan önce siler."""
    return re.sub(r"\s+([.,;:])", r"\1", re.sub(r"\s+", " ", metin))


@pytest.mark.parametrize("ad", sorted(GIZLILIK))
def test_gizlilik_cumleleri_kelimesi_kelimesine(cikti: Path, ad: str) -> None:
    metin = _duz(_metin(_sayfa(cikti, ad)))
    for cumle in GIZLILIK[ad]:
        assert metin.count(cumle) == 1, cumle[:60]


# Adresin yeri (P-2 / P-3, baios 5481d636, posta 9ffc84f6): iki dilde aynı yapı, son paragraf tam bu metin.
SON_PARAGRAF = {
    "gizlilik/index.html": "Başvuru. Verin hakkında bilgi almak, düzeltme ya da silme istemek için: baios@baios.dev. "
                           "Başvurun en geç otuz gün içinde yanıtlanır. Adres: Gaziantep, Türkiye.",
    "en/privacy/index.html": "Requests. To access, correct or delete your data write to baios@baios.dev; you "
                             "receive an answer within thirty days at the latest. Address: Gaziantep, Türkiye.",
}


@pytest.mark.parametrize("ad", sorted(SON_PARAGRAF))
def test_adres_kaynaktaki_yerinde(cikti: Path, ad: str) -> None:
    """Adres ayrı paragraf değildir; Başvuru / Requests paragrafının son cümlesi olarak bir kez geçer."""
    govde = re.search(r"<main\b.*?>(.*?)</main>", _sayfa(cikti, ad), re.S)
    assert govde is not None
    paragraflar = [_duz(_metin(p)).strip() for p in re.findall(r"<p\b.*?>(.*?)</p>", govde.group(1), re.S)]
    assert paragraflar[-1] == SON_PARAGRAF[ad]
    assert sum("Gaziantep" in p for p in paragraflar) == 1


@pytest.mark.parametrize("ad", sorted(GIZLILIK))
def test_gizlilikte_dusen_hukum_ve_eski_ifade_yok(cikti: Path, ad: str) -> None:
    metin = _duz(_metin(_sayfa(cikti, ad)))
    for desen in YASAK_GIZLILIK:
        assert not re.search(desen, metin, re.I), desen


@pytest.mark.parametrize("ad", sorted(XHALFE))
def test_xhalfe_teyitli_cumle(cikti: Path, ad: str) -> None:
    metin = _duz(_metin(_sayfa(cikti, ad)))
    assert metin.count(XHALFE[ad]) == 1
    assert not re.search(r"prototip|prototype|geliri|revenue", metin, re.I)
    assert not re.search(r"\b(kullanıcı|user)s?\s+sayısı|\d+\s*(kullanıcı|users?)\b", metin, re.I)


def test_llms_tam_metinde_gizlilik_ve_xhalfe(cikti: Path) -> None:
    """llms-full gövdeleri sayfalardan ve ana sayfa verisinden türer; teyitli cümleler orada da aynen geçer."""
    tum = _duz(_sayfa(cikti, "llms-full.txt").replace("**", ""))
    tum = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", tum)  # markdown bağlantısı → metni
    for cumle in (*GIZLILIK["gizlilik/index.html"][1:], *GIZLILIK["en/privacy/index.html"][1:], *XHALFE.values()):
        assert cumle in tum, cumle[:60]


# Denetim Ş1 (km-074 ad, 98cca86; A4/A5 yaşadı): gizlilik ``ozet`` = açılış paragrafı; kaynak satırı, meta
# description, og:description ve llms.txt satırı aynı metne sabit.
OZET = {"gizlilik/index.html": ("icerik/tr/gizlilik.md", "Gizlilik", "https://baios.dev/gizlilik/"),
        "en/privacy/index.html": ("icerik/en/privacy.md", "Privacy", "https://baios.dev/en/privacy/")}


@pytest.mark.parametrize("ad", sorted(OZET))
def test_gizlilik_ozeti_kaynak_meta_llms(cikti: Path, ad: str) -> None:
    """``ozet`` dört yerde de açılış paragrafının kendisi (eski «Xhalfe … çalışır» özeti kırmızı)."""
    kaynak, etiket, url = OZET[ad]
    acilis, html = GIZLILIK[ad][0], _sayfa(cikti, ad)
    assert f"\nozet: {acilis}\n" in (KOK / kaynak).read_text(encoding="utf-8")
    for ozellik in ('name="description"', 'property="og:description"'):
        icerik = [unescape(c) for c in re.findall(rf'<meta {ozellik} content="([^"]*)">', html)]
        assert icerik == [acilis], ozellik
    assert f"- [{etiket}]({url}): {acilis}\n" in _sayfa(cikti, "llms.txt")
