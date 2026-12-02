"""ana_sayfa.py ve marka.py birim bekçileri (km-074 kimlik 1.0): mailto kodlama · eksik bölüm · biçimsiz veri ·
PNG boyutu · ``istenecek`` varlık · logo geri düşüşü · varlık okunamazsa açık hata."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

import ana_sayfa
import marka
from test_uret import KOK

BAG = ana_sayfa.Baglam(eposta="baios@baios.dev", gizlilik_yol="/gizlilik/",
                       isaret=("/tema/marka/a.svg", "/tema/marka/k.svg"), xhalfe_logo="/tema/marka/x.svg")


@pytest.mark.parametrize(("konu", "beklenen"), [
    ("Erken erişim listesi", "mailto:baios@baios.dev?subject=Erken%20eri%C5%9Fim%20listesi"),
    ("Birlikte kuralım", "mailto:baios@baios.dev?subject=Birlikte%20kural%C4%B1m"),
    ("Early access list", "mailto:baios@baios.dev?subject=Early%20access%20list"),
    ("Let's build it together", "mailto:baios@baios.dev?subject=Let%27s%20build%20it%20together"),
])
def test_mailto_konu_kodlanir(konu: str, beklenen: str) -> None:
    assert ana_sayfa.mailto("baios@baios.dev", konu) == beklenen


def test_gercek_veri_iki_dilde_uretilir() -> None:
    for dil in ("tr", "en"):
        html, metin = ana_sayfa.uret(ana_sayfa.oku(KOK / "veri" / f"ana_{dil}.json"), BAG)
        assert html.count("<h1") == 1 and "<form" not in html and "style=" not in html, dil
        assert "<" not in metin, dil


@pytest.mark.parametrize("bolum", ana_sayfa.BOLUMLER)
def test_eksik_bolum_red(tmp_path: Path, bolum: str) -> None:
    veri = json.loads((KOK / "veri" / "ana_tr.json").read_text(encoding="utf-8"))
    del veri[bolum]
    yol = tmp_path / "v.json"
    yol.write_text(json.dumps(veri), encoding="utf-8")
    with pytest.raises(ana_sayfa.AnaHatasi, match="eksik bölüm"):
        ana_sayfa.oku(yol)


def test_bicimsiz_veri_ve_okunamayan_dosya_red(tmp_path: Path) -> None:
    veri = json.loads((KOK / "veri" / "ana_en.json").read_text(encoding="utf-8"))
    del veri["serit"]["guclu"]
    with pytest.raises(ana_sayfa.AnaHatasi, match="biçimsiz"):
        ana_sayfa.uret(veri, BAG)
    (tmp_path / "bozuk.json").write_text("{", encoding="utf-8")
    with pytest.raises(ana_sayfa.AnaHatasi, match="okunamadı"):
        ana_sayfa.oku(tmp_path / "bozuk.json")


def test_png_boyut() -> None:
    veri = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 1200, 630) + b"\x08\x06\x00\x00\x00"
    assert marka.png_boyut(veri) == (1200, 630)
    assert marka.png_boyut((KOK / "tema" / "marka" / "og-1200x630.png").read_bytes()) == (1200, 630)
    with pytest.raises(marka.MarkaHatasi):
        marka.png_boyut(b"<svg/>")


def test_istenecek_varlik_yok_sayilir_ve_logo_geri_duser() -> None:
    site = {"marka": {"ad": "ornek", "logo": {"yol": "tema/marka/l.svg", "durum": "istenecek"},
                      "favicon": {"yol": "tema/marka/f.svg", "durum": "taslak"}}}
    assert marka.varliklar(site) == {"favicon": "tema/marka/f.svg"}
    assert marka.logo(site, "/", "x", "ornek") == '<a class="baios-ustbant__logo" href="/">ornek</a>'
    assert marka.yol(site, "logo") == "" and marka.yol(site, "favicon") == "/tema/marka/f.svg"
    assert marka.bas(KOK, site, "ornek.test", "") == '<link rel="icon" href="/tema/marka/f.svg" type="image/svg+xml">'


def test_varlik_okunamazsa_acik_hata(tmp_path: Path) -> None:
    site = {"marka": {"logo": {"yol": "tema/marka/yok.svg", "durum": "taslak"}}}
    with pytest.raises(marka.MarkaHatasi, match="okunamadı"):
        marka.kopyalar(tmp_path, site)
