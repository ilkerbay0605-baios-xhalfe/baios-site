"""km-074 hukuk hükmü bekçileri: gizlilik cümleleri iki dilde kelimesi kelimesine, dayanak maddesi (m.9) yok.

Kaynak: baios posta 20261201T2231Z-baios-a45286a7 (madde 1, 2, 3, 5, 7 «Yazılacak cümle»; Xhalfe teyidi).
TR cümleler postadan aynen; EN karşılıklar hukuki anlam korunarak çevrildi. Madde 4, 6, 8, 9 bu dilimde yazılmaz.
Üretim ``test_uret.cikti`` fikstüründen (tmp).
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from test_site_donusu import _metin, _sayfa
from test_uret import cikti  # noqa: F401 (pytest fikstürü adıyla kaydedilir)

HUKUK = {
    "gizlilik.html": (
        "Form üzerinden ilettiğiniz ad, e-posta, konu ve ileti, yalnız talebinize yanıt vermek amacıyla ve KVKK "
        "m.5/2-f (veri sorumlusunun meşru menfaati) hukuki sebebine dayanarak işlenir; pazarlama için kullanılmaz.",
        "Form iletileri, talebiniz sonuçlandıktan sonra en çok 2 yıl saklanır ve sonra silinir.",
        "Form iletileri Cloudflare (ABD) altyapısı üzerinden iletilir ve e-posta barındırıcımız Migadu-Mail GmbH "
        "(İsviçre) sunucularında saklanır.",
        "İşbaşı yetkilendirme dönüşü, GitHub Pages (ABD) üzerinden sunulan statik bir sayfadan geçer; yetkilendirme "
        "kodu bu sayfadan yalnız kendi tarayıcınıza iletilir, Baios bu kodu kaydetmez; GitHub'ın kendi erişim "
        "kayıtları GitHub gizlilik politikasına tabidir.",
        "Baios fabrikasını kendi ortamınıza kurduğunuzda orada işlenen kişisel verilerin veri sorumlusu sizsiniz. "
        "Baios Teknoloji bu verilere erişmez, bu veriler bakımından veri sorumlusu ya da veri işleyen değildir. "
        "Kurduğunuz dil modeli sağlayıcısına giden veriyi siz seçersiniz; yurt dışı sağlayıcı seçerseniz veri yurt "
        "dışına gider.",
    ),
    "en/gizlilik.html": (
        "The name, e-mail, topic and message you send through the form are processed only to respond to your request "
        "and on the legal basis of KVKK Art. 5(2)(f) (legitimate interest of the data controller); they are not used "
        "for marketing.",
        "Form messages are kept for at most 2 years after your request is concluded and are then deleted.",
        "Form messages are transmitted through Cloudflare (USA) infrastructure and stored on the servers of our "
        "e-mail host, Migadu-Mail GmbH (Switzerland).",
        "The İşbaşı authorisation return passes through a static page served via GitHub Pages (USA); the "
        "authorisation code is passed from this page only to your own browser, Baios does not record this code; "
        "GitHub's own access logs are subject to GitHub's privacy policy.",
        "When you install the Baios factory in your own environment, you are the data controller of the personal "
        "data processed there. Baios Teknoloji does not access this data and is neither a data controller nor a "
        "data processor with respect to it. You choose the data that goes to the language model provider you set "
        "up; if you choose a provider abroad, the data goes abroad.",
    ),
}
XHALFE = {
    "index.html": "Xhalfe, Baios fabrikasıyla geliştirilen referans projedir; bugün prototip aşamasındadır, düzenli "
                  "kullanıcısı ve geliri yoktur.",
    "en/index.html": "Xhalfe is the reference project developed with the Baios factory; today it is at the prototype "
                     "stage and has no regular users or revenue.",
}
# Dayanak maddesi (m.9) İlker kararı + avukat görüşü bekler; eski alıcı/akış ifadeleri hükümle çelişir.
YASAK_GIZLILIK = (
    r"\bm\.\s?9\b|\bmadde\s+9\b|\bArt(icle|\.)\s?9\b|standart sözleşme|standard contract|yeterlilik kararı|adequacy",
    r"VERBİS|VERBIS|avukat|lawyer",
    r"açık rıza|explicit consent",
    r"saklamaz ve kaydetmez|does not store or record",
    r"form arka ucu olarak|as the form back end",
)


def _duz(metin: str) -> str:
    return re.sub(r"\s+", " ", metin)


@pytest.mark.parametrize("ad", sorted(HUKUK))
def test_hukuk_cumleleri_kelimesi_kelimesine(cikti: Path, ad: str) -> None:
    metin = _duz(_metin(_sayfa(cikti, ad)))
    for cumle in HUKUK[ad]:
        assert metin.count(cumle) == 1, cumle[:60]


@pytest.mark.parametrize("ad", sorted(HUKUK))
def test_gizlilikte_dayanak_ve_eski_ifade_yok(cikti: Path, ad: str) -> None:
    metin = _duz(_metin(_sayfa(cikti, ad)))
    for desen in YASAK_GIZLILIK:
        assert not re.search(desen, metin, re.I), desen


@pytest.mark.parametrize("ad", sorted(XHALFE))
def test_xhalfe_teyitli_cumle(cikti: Path, ad: str) -> None:
    metin = _duz(_metin(_sayfa(cikti, ad)))
    assert metin.count(XHALFE[ad]) == 1
    assert not re.search(r"\b(kullanıcı|user)s?\s+sayısı|\d+\s*(kullanıcı|users?)\b", metin, re.I)


def test_llms_tam_metinde_hukuk_ve_xhalfe(cikti: Path) -> None:
    """llms-full gövdeleri sayfalardan türer; teyitli cümleler orada da aynen geçer."""
    dosyalar = sorted(cikti.glob("**/llms-full.txt"))
    assert dosyalar
    tum = _duz(" ".join(p.read_text(encoding="utf-8") for p in dosyalar))
    for cumle in (*HUKUK["gizlilik.html"], *HUKUK["en/gizlilik.html"], *XHALFE.values()):
        assert cumle in tum, cumle[:60]
