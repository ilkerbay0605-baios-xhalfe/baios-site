"""Ana sayfa yorum kancaları (km-074 site dönüşü): ``cta`` · ``not:`` · ``xhalfe-gorsel`` · ``form``.

Markdown gövdesinde tek satırlık ``<!-- ad -->`` yorumu bu modülün ürettiği HTML ile değişir. Bütün görünür
dizgiler ``site.yaml arayuz``'dan gelir (dil başına; burada metin uydurulmaz). Biçim kuralları:
  cta  — tam iki çağrı bağlantısı (``Erken erişim listesi``, ``Birlikte kuralım``); ikisi de ``#iletisim``
         formuna gider, ``data-konu`` formdaki konu seçimini doldurur (``tema/form.js``).
  form — ``hidden`` başlar (JS açar); JS yoksa ``<noscript>`` e-posta yolunu gösterir. Alanlar: ad, eposta,
         konu, ileti (hepsi ``required``) + tuzak alanı ``web_sitesi`` (ekran dışı, ``tabindex=-1``).
         İstemci sözleşmesi ``tema/form.js`` docstring'inde.
"""
from __future__ import annotations

from collections.abc import Callable
from html import escape

Ui = Callable[[str, str], str]
KONULAR = (("erken-erisim", "konu_erken"), ("birlikte-kuralim", "konu_birlikte"), ("diger", "konu_diger"))
FORM_BETIK = "/tema/form.js"
_DURUMLAR = ("basari", "alan", "cok", "hata", "bekle")


def cta(ui: Ui, dil: str) -> str:
    """Kahramandaki iki çağrı düğmesi."""
    return ('<p class="cagrilar">'
            f'<a class="dugme" href="#iletisim" data-konu="erken-erisim">{ui("cta_erken", dil)}</a> '
            f'<a class="dugme ikincil" href="#iletisim" data-konu="birlikte-kuralim">{ui("cta_birlikte", dil)}</a>'
            "</p>")


def not_satiri(metin: str) -> str:
    """``<!-- not: … -->`` → açıklayıcı alt satır (kaçışlanmış düz metin)."""
    return f'<p class="not">{escape(metin, quote=False)}</p>'


def gorsel(ui: Ui, dil: str) -> str:
    """Xhalfe görseli için yer tutucu kutu (görsel gelene kadar; ``role=img`` + açıklama)."""
    return ('<figure class="gorsel-yer">\n'
            f'<div class="gorsel-kutu" role="img" aria-label="{ui("gorsel_alt", dil)}"></div>\n'
            f'<figcaption>{ui("gorsel_not", dil)}</figcaption>\n</figure>')


def _alan(kimlik: str, etiket: str, girdi: str) -> str:
    return f'<p class="alan"><label for="{kimlik}">{etiket}</label>\n{girdi}</p>'


def form(ui: Ui, dil: str, uc: str, gizlilik_yol: str, eposta: str) -> str:
    """İletişim formu + JS'siz e-posta yolu + betik bağı."""
    if not uc.startswith("https://"):
        raise ValueError(f"site.yaml form.uc https:// ile başlamalı: {uc!r}")
    veri = " ".join(f'data-{d}="{ui("form_" + d, dil)}"' for d in _DURUMLAR)
    secenek = "\n".join(f'<option value="{d}">{ui(a, dil)}</option>' for d, a in KONULAR)
    e = escape(eposta)
    alanlar = [
        _alan("f-ad", ui("form_ad", dil),
              '<input id="f-ad" name="ad" type="text" autocomplete="name" maxlength="100" required>'),
        _alan("f-eposta", ui("form_eposta", dil),
              '<input id="f-eposta" name="eposta" type="email" autocomplete="email" maxlength="254" required>'),
        _alan("f-konu", ui("form_konu", dil), f'<select id="f-konu" name="konu" required>\n{secenek}\n</select>'),
        _alan("f-ileti", ui("form_ileti", dil),
              '<textarea id="f-ileti" name="ileti" rows="6" maxlength="4000" required></textarea>'),
    ]
    return "\n".join([
        f'<form class="form" hidden data-uc="{escape(uc)}" data-dil="{escape(dil)}" {veri}>',
        *alanlar,
        '<div class="tuzak" aria-hidden="true"><label for="f-web">' + ui("form_tuzak", dil) + "</label>\n"
        '<input id="f-web" name="web_sitesi" type="text" tabindex="-1" autocomplete="off"></div>',
        f'<p class="kvkk">{ui("form_kvkk", dil)} <a href="{escape(gizlilik_yol)}">{ui("form_kvkk_bag", dil)}</a></p>',
        f'<p><button class="dugme" type="submit">{ui("form_gonder", dil)}</button></p>',
        '<p class="durum" role="status" aria-live="polite"></p>',
        "</form>",
        f'<noscript><p>{ui("form_noscript", dil)} <a href="mailto:{e}">{e}</a></p></noscript>',
        f'<script src="{FORM_BETIK}" defer></script>',
    ])
