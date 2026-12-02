"""Kimlik 1.0 ana sayfası (km-074, 2026-12-02): ``veri/ana_<dil>.json`` → HTML gövdesi + llms düz metni.

Bölüm sırası kimlik 1.0 KARAR'ıdır (baios ``design_system_1_0/README.md`` «Site yapısı»; beş başlık yerleşimi
``bes_baslik_yerlesim_2026_12_02.md``): BaslikBlogu (``#baios-nedir`` alt başlığı) → Sorun ``#sorun`` → Düzen
``#duzen`` (``#neden`` · RolListesi · ``#sifirdan-mi`` · KontrolMerkezi ``#kontrol-merkezi``) → Döngü ``#dongu``
→ Kanıt ``#kanit`` → Güven ``#guven`` → ReferansSeridi ``#xhalfe`` → IletisimBlogu ``#iletisim``
(``#nasil-kurarsin``). Sınıf adları bileşen önizlemelerinden (``baios-*``). Görünür bütün metin JSON'dan gelir;
burada metin uydurulmaz. Etiket ``[`` ile başlıyorsa hedef etiketidir (``baios-etiket--hedef``). Çağrılar
``mailto:`` bağlantısıdır (form yok); konu satırı URL-kodlanır.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import quote

BOLUMLER = ("cagrilar", "baslik", "sorun", "duzen", "dongu", "kanit", "guven", "serit", "iletisim")
SIRA = ("sorun", "duzen", "dongu", "kanit", "guven", "xhalfe", "iletisim")  # h2/şerit çapaları, sayfa sırası


class AnaHatasi(ValueError):
    """Ana sayfa verisi eksik ya da biçimsiz."""


@dataclass(frozen=True)
class Baglam:
    """Veri dışı girdiler: iletişim adresi, gizlilik yolu, marka varlık yolları (kök-mutlak)."""

    eposta: str
    gizlilik_yol: str
    isaret: tuple[str, str]  # (açık zemin, koyu zemin)
    xhalfe_logo: str


def oku(yol: Path) -> dict[str, Any]:
    """JSON verisini okur; zorunlu bölümler yoksa ``AnaHatasi``."""
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as hata:
        raise AnaHatasi(f"{yol.name}: okunamadı ({hata})") from hata
    eksik = [b for b in BOLUMLER if not isinstance(veri, dict) or b not in veri]
    if eksik:
        raise AnaHatasi(f"{yol.name}: eksik bölüm {eksik}")
    return veri


def mailto(eposta: str, konu: str) -> str:
    """``mailto:`` bağlantısı; konu URL-kodlu (``'`` dahil)."""
    return f"mailto:{eposta}?subject={quote(konu, safe='')}"


def _t(metin: str) -> str:
    return escape(str(metin), quote=False)


def _etiket(e: str, bag: str | None = None) -> str:
    sinif = "baios-etiket baios-etiket--hedef" if e.startswith("[") else "baios-etiket"
    if bag:
        return f'<a class="{sinif}" href="{escape(bag)}">{_t(e)}</a>'
    return f'<span class="{sinif}">{_t(e)}</span>'


def _resim(acik: str, koyu: str, alt: str, en: int, boy: int) -> str:
    """Tema duyarlı görsel: koyu temada ``<source>``; dış kaynak yok."""
    img = f'<img src="{escape(acik)}" alt="{escape(alt)}" width="{en}" height="{boy}">'
    if not koyu:
        return img
    return f'<picture><source srcset="{escape(koyu)}" media="(prefers-color-scheme: dark)">{img}</picture>'


class _Yazici:
    """HTML ve düz metin satırlarını birlikte biriktirir."""

    def __init__(self, veri: dict[str, Any], b: Baglam) -> None:
        self.v, self.b = veri, b
        self.html: list[str] = []
        self.metin: list[str] = []

    def cagri(self, ad: str, sinif: str = "baios-dugme") -> str:
        c = self.v["cagrilar"][ad]
        return f'<a class="{sinif}" href="{escape(mailto(self.b.eposta, c["konu"]))}">{_t(c["etiket"])}</a>'

    def ust(self, kok: str, b: dict[str, Any], baslik: str = "h2", kimlik: str = "") -> None:
        k = f' id="{kimlik}"' if kimlik else ""
        self.html += [f'<p class="{kok}__ust">{_t(b["ust"])}</p>', f"<{baslik}{k}>{_t(b[baslik])}</{baslik}>"]
        self.metin += [f"{'#' if baslik == 'h1' else '##'} {b[baslik]}"]

    def p(self, metin: str, sinif: str = "", ek: str = "") -> None:
        s = f' class="{sinif}"' if sinif else ""
        self.html.append(f"<p{s}>{_t(metin)}{' ' + ek if ek else ''}</p>")
        self.metin.append(metin)

    def h3(self, kimlik: str, metin: str) -> None:
        self.html.append(f'<h3 id="{kimlik}">{_t(metin)}</h3>')
        self.metin.append(f"### {metin}")

    def satirlar(self, sinif: str, satirlar: list[list[Any]], ilk_bag: str | None = None) -> None:
        """``ul`` satırları: [metin, etiket | [etiketler]]; ``ilk_bag`` verilirse kaynak etiketi bağlantıdır."""
        self.html.append(f'<ul class="{sinif}">')
        for metin, etiket in satirlar:
            etiketler = etiket if isinstance(etiket, list) else [etiket]
            bag = [_etiket(e, None if e.startswith("[") else ilk_bag) for e in etiketler]
            if sinif == "baios-kanit":
                self.html.append(f"<li><p>{_t(metin)}</p><span>{''.join(bag)}</span></li>")
            else:
                self.html.append(f"<li>{_t(metin)} {''.join(bag)}</li>")
            self.metin.append(f"- {metin} ({'; '.join(etiketler)})")
        self.html.append("</ul>")


def _baslik(y: _Yazici) -> None:
    b = y.v["baslik"]
    y.html.append('<section class="baios-baslik" aria-labelledby="baslik">')
    y.ust("baios-baslik", b, "h1", "baslik")
    y.p(b["metin"], "baios-baslik__metin")
    y.h3("baios-nedir", b["alt_baslik"])
    y.satirlar("baios-baslik__kanit", b["kanit"], "#kanit")
    y.html += ['<div class="baios-baslik__cagri">', y.cagri("erken"),
               y.cagri("birlikte", "baios-dugme baios-dugme--ikincil"), "</div>", "</section>"]


def _bolum(y: _Yazici, kimlik: str) -> dict[str, Any]:
    b = y.v[kimlik]
    y.html.append(f'<section class="baios-bolum" id="{kimlik}">')
    y.ust("baios-bolum", b)
    return b


def _duzen(y: _Yazici) -> None:
    b = _bolum(y, "duzen")
    y.h3("neden", b["neden"]["baslik"])
    y.p(b["neden"]["giris"], "baios-bolum__giris", _etiket(b["neden"]["etiket"]))
    y.html.append('<dl class="baios-roller">')
    for ad, gorev in b["roller"]:
        y.html.append(f"<div><dt>{_t(ad)}</dt><dd>{_t(gorev)}</dd></div>")
        y.metin.append(f"- {ad}: {gorev}")
    y.html.append("</dl>")
    y.h3("sifirdan-mi", b["sifirdan"]["baslik"])
    y.p(b["sifirdan"]["aciklama"], "baios-alt-satir")  # baios onayı 86bb8ff5 çelişki 1: «harness» tekrar edilmez
    for p in b["sifirdan"]["paragraflar"]:
        y.p(p)
    vurgu, hedef = b["sifirdan"]["hedef"]  # TEYİT biçimi (posta 51c0bc24): «**Hedef:**» kalın
    y.html.append(f"<p><strong>{_t(vurgu)}</strong> {_t(hedef)}</p>")
    y.metin.append(f"{vurgu} {hedef}")
    k = b["kontrol_merkezi"]
    y.html.append('<div class="baios-km">')
    y.h3("kontrol-merkezi", k["baslik"])
    for p in k["paragraflar"]:
        y.p(p)
    y.p(k["hedef"], ek=_etiket(k["hedef_etiket"]))
    y.html += ["</div>", "</section>"]


def _dongu(y: _Yazici) -> None:
    b = _bolum(y, "dongu")
    y.p(b["giris"], "baios-bolum__giris", _etiket(b["etiket"]))
    y.html.append('<ol class="baios-dongu">')
    for no, ad, rol, metin in b["fazlar"]:
        y.html.append(f'<li><span class="baios-dongu__no">{_t(no)}</span><strong>{_t(ad)}</strong>'
                      f'<span class="baios-dongu__rol">{_t(rol)}</span><p>{_t(metin)}</p></li>')
        y.metin.append(f"{no}. {ad} ({rol}): {metin}")
    acik, koyu = y.b.isaret
    y.html += ['</ol>', '<div class="baios-not baios-not--kapi">', _resim(acik, koyu, "", 48, 48), "<div>"]
    y.html.append(f'<h3>{_t(b["kapi"]["baslik"])}</h3>')
    y.metin.append(f'### {b["kapi"]["baslik"]}')
    for p in b["kapi"]["paragraflar"]:
        y.p(p)
    y.html += ["</div>", "</div>", "</section>"]


def _guven_bag(y: _Yazici, etiket: str) -> str:
    return f'<a href="{escape(y.b.gizlilik_yol)}">{_t(etiket)}</a>'


def _iletisim(y: _Yazici) -> None:
    b = y.v["iletisim"]
    y.html += ['<section class="baios-iletisim" id="iletisim">', f'<h2>{_t(b["h2"])}</h2>']
    y.metin.append(f'## {b["h2"]}')
    y.h3("nasil-kurarsin", b["kurulum"]["baslik"])
    y.p(b["kurulum"]["metin"])
    y.html.append('<div class="baios-iletisim__izgara">')
    for kart in b["kartlar"]:
        sinif = "baios-dugme" if kart["cagri"] == "erken" else "baios-dugme baios-dugme--ikincil"
        etiket = y.v["cagrilar"][kart["cagri"]]["etiket"]
        y.html += ['<div class="baios-iletisim__kart">', f"<h3>{_t(etiket)}</h3>", f'<p>{_t(kart["metin"])}</p>',
                   y.cagri(kart["cagri"], sinif), "</div>"]
        y.metin += [f"### {etiket}", kart["metin"]]
    y.html.append("</div>")
    y.p(y.b.eposta, "baios-iletisim__adres")
    y.p(b["guven"], "baios-iletisim__guven", _guven_bag(y, b["baglanti"]))
    y.html.append("</section>")


def uret(veri: dict[str, Any], b: Baglam) -> tuple[str, str]:
    """(HTML gövdesi, düz metin). Eksik alan → ``AnaHatasi``."""
    y = _Yazici(veri, b)
    try:
        _baslik(y)
        s = _bolum(y, "sorun")
        y.p(s["giris"], "baios-bolum__giris")
        y.satirlar("baios-kanit", s["satirlar"])
        y.html.append("</section>")
        _duzen(y)
        _dongu(y)
        k = _bolum(y, "kanit")
        y.p(k["giris"], "baios-bolum__giris")
        y.satirlar("baios-kanit", k["satirlar"])
        y.p(k["not"], "baios-kanit__not")
        y.html.append("</section>")
        g = _bolum(y, "guven")
        y.p(g["giris"], "baios-bolum__giris")
        y.html += ['<div class="baios-not">', f'<p>{_t(g["not"])}</p>', f"<p>{_guven_bag(y, g['baglanti'])}</p>",
                   "</div>", "</section>"]
        y.metin.append(g["not"])
        r = veri["serit"]
        y.html += ['<section class="baios-serit" id="xhalfe" aria-labelledby="xhalfe-ust">',
                   _resim(b.xhalfe_logo, "", "Xhalfe", 315, 120),
                   f'<div><p class="baios-serit__ust" id="xhalfe-ust">{_t(r["ust"])}</p>',
                   f'<p><strong>{_t(r["guclu"])}</strong> {_t(r["metin"])} <a href="#kanit">{_t(r["baglanti"])}</a></p>',
                   "</div>", "</section>"]
        y.metin += [f'## {r["ust"]}', f'{r["guclu"]} {r["metin"]}']
        _iletisim(y)
    except (KeyError, TypeError, ValueError) as hata:
        raise AnaHatasi(f"ana sayfa verisi biçimsiz: {hata!r}") from hata
    return "\n".join(y.html), "\n\n".join(y.metin)
