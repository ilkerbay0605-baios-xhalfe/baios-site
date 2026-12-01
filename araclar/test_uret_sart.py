"""uret.py şart bekçileri (km-075 w2a denetim Ş1-Ş3): fikstürlerin rastlantısal eşitliklerini kıran testler.

Denetim §4: "ilk dil = varsayılan dil = tr" ve "marka = başlıkta geçen ad" eşitlikleri M4/M5/M9/M15/M16 sabitlerinin
testsiz geri gelmesine izin veriyordu. Fikstür/ağaç yardımcıları ``test_uret``'ten adıyla alınır (``*`` değil:
test işlevleri iki kez toplanmasın). Üretim hep ``tmp_path``'e.
"""
from __future__ import annotations

from pathlib import Path

import cikti_denetle
import uret
from test_uret import agac, cikti, tek_dil  # noqa: F401 (pytest fikstürleri adıyla kaydedilir)


def _degistir(yol: Path, eski: str, yeni: str) -> None:
    """``eski`` dosyada tam bir kez geçmeli (sessiz no-op değişiklik testi boşa çıkarmasın)."""
    metin = yol.read_text(encoding="utf-8")
    assert metin.count(eski) == 1, f"{eski!r} {yol} içinde {metin.count(eski)} kez"
    yol.write_text(metin.replace(eski, yeni, 1), encoding="utf-8")


def _locale(html: str) -> str:
    bas = html.index('<meta property="og:locale" content="') + len('<meta property="og:locale" content="')
    return html[bas:html.index('"', bas)]


def test_s1_og_locale_sayfanin_dilinden(cikti: Path) -> None:
    """Ş1 (M4): 2 dilli ağaçta og:locale sayfanın dilinin ``locale``'i — varsayılan dilinki değil."""
    for ad, beklenen in (("index.html", "tr_TR"), ("gizlilik.html", "tr_TR"),
                         ("en/index.html", "en_US"), ("en/gizlilik.html", "en_US")):
        assert _locale((cikti / ad).read_text(encoding="utf-8")) == beklenen, ad


def _varsayilan_en(kok: Path) -> None:
    """site.yaml: ``en`` varsayılan (ilk dil ``tr`` kalır); ``dil``siz fikstür yönlendirmesi ``/en/eski.html`` →
    ``/en/gizlilik.html`` yazılır (gerçek liste km-074'te boş)."""
    site = kok / "site.yaml"
    _degistir(site, "    onek: /\n    varsayilan: true\n", "    onek: /\n    varsayilan: false\n")
    _degistir(site, "    onek: /en/\n    varsayilan: false\n", "    onek: /en/\n    varsayilan: true\n")
    (kok / "veri" / "yonlendirmeler.yaml").write_text(
        "yonlendirmeler:\n  - kaynak_yol: /en/eski.html\n    hedef: /en/gizlilik.html\n    sorgu_koru: false\n"
        "    durum: taslak\n    gerekce: test fikstürü\n", encoding="utf-8")


def test_s2_varsayilan_ilk_dil_degil(agac: Path, tmp_path: Path) -> None:
    """Ş2 (M5, M15): x-default = varsayılan dilin yolu; ``dil``siz yönlendirme varsayılan dilde; denetçi temiz."""
    _varsayilan_en(agac)
    hedef = tmp_path / "c"
    uret.uret(agac, hedef)
    for ad, x_default in (("index.html", "/en/"), ("gizlilik.html", "/en/gizlilik.html"),
                          ("en/gizlilik.html", "/en/gizlilik.html")):
        html = (hedef / ad).read_text(encoding="utf-8")
        assert f'<link rel="alternate" hreflang="x-default" href="https://baios.dev{x_default}">' in html, ad
    yon = (hedef / "en" / "eski.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in yon and "<title>This page has moved</title>" in yon
    assert cikti_denetle.denetle(hedef, agac) == []


def test_s2_denetci_yonlendirme_varsayilan_dilden(agac: Path, tmp_path: Path) -> None:
    """Ş2 (M16): denetçi yönlendirme öbeğini varsayılan dilin hreflang'inden tanır; o bağ bozulunca RED.

    Olumlu yolda ``tr`` bağı da var olan sayfaya gider (``/gizlilik.html``) — sabit ``tr`` ancak varsayılan ``en``
    bağı bozulduğunda yanlış "geçti" der; bu yüzden bekçi olumsuzdur.
    """
    _varsayilan_en(agac)
    hedef = tmp_path / "c"
    uret.uret(agac, hedef)
    bag = '<link rel="alternate" hreflang="en" href="https://baios.dev/en/{}.html">'
    _degistir(hedef / "en" / "eski.html", bag.format("gizlilik"), bag.format("yok"))
    hatalar = cikti_denetle.denetle(hedef, agac)
    assert any("en/eski.html: hreflang öbeği sayfanın kendisini içermiyor" in h for h in hatalar), hatalar


def test_s3_baslik_eki_markaya_gore(tek_dil: Path, tmp_path: Path) -> None:
    """Ş3 (M9): marka adı başlıkta varsa ek yok; "baios" içeren başlık başka markada ek alır."""
    _degistir(tek_dil / "icerik" / "tr" / "index.md", "baslik: Ana sayfa\n", "baslik: ornek Ana sayfa\n")
    _degistir(tek_dil / "icerik" / "tr" / "kunye.md", "baslik: Künye\n", "baslik: baios ile Künye\n")
    uret.uret(tek_dil, tmp_path / "c")
    ana = (tmp_path / "c" / "index.html").read_text(encoding="utf-8")
    kunye = (tmp_path / "c" / "kunye" / "index.html").read_text(encoding="utf-8")
    assert "<title>ornek Ana sayfa</title>" in ana
    assert "<title>baios ile Künye — ornek</title>" in kunye
