"""kontrast testleri: formül çapası, gerçek tema eşikte, belirteç disiplini (km-074 iskelet-1; E1)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

import kontrast as k

CSS = (Path(__file__).resolve().parent.parent / "tema" / "stil.css").read_text(encoding="utf-8")


@pytest.mark.parametrize(("on", "zemin", "beklenen"), [
    ("#5b6473", "#070b12", 3.30),  # analiz §5 E1: eski altbilgi
    ("#8b94a7", "#070b12", 6.47),  # eski menü
    ("#00ff66", "#0d0d0d", 14.34),  # T2 yeşil / obsidyen
    ("#ffffff", "#00ff66", 1.36),  # yeşil üstü beyaz
    ("#000000", "#ffffff", 21.0),
])
def test_formul_capasi(on: str, zemin: str, beklenen: float) -> None:
    assert round(k.oran(on, zemin), 2) == beklenen


def test_gecersiz_renk() -> None:
    with pytest.raises(ValueError):
        k.parlaklik("#fff")


def test_tema_tum_ciftler_esikte() -> None:
    satirlar, hepsi = k.tablo(CSS)
    assert hepsi, "\n".join(satirlar)


def test_esik_alti_cift_rc1(tmp_path: Path) -> None:
    bozuk = tmp_path / "stil.css"
    bozuk.write_text(CSS.replace("--metin-ikincil: #a3a3a3", "--metin-ikincil: #5b6473"), encoding="utf-8")
    assert k.main(["kontrast", str(bozuk)]) == 1


def test_renk_yalniz_belirtecte() -> None:
    govde = CSS[CSS.index("}", CSS.index(":root")) + 1:]
    govde = re.sub(r"/\*.*?\*/", "", govde, flags=re.S)
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", govde)


def test_her_renk_belirteci_bir_ciftte() -> None:
    kullanilan = {ad for cift in k.CIFTLER for ad in cift[:2]} | k.DEKORATIF
    assert set(k.belirtecler(CSS)) <= kullanilan
