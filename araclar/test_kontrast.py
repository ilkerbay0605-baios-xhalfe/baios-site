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


@pytest.mark.parametrize(("eski", "yeni"), [
    ("--metin-ikincil: #8b949e", "--metin-ikincil: #5b6473"),  # koyu tema
    ("--metin-ikincil: #596069", "--metin-ikincil: #8b949e"),  # açık tema (beyaz üstünde 3:1 civarı)
])
def test_esik_alti_cift_rc1(tmp_path: Path, eski: str, yeni: str) -> None:
    assert CSS.count(eski) == 1
    bozuk = tmp_path / "stil.css"
    bozuk.write_text(CSS.replace(eski, yeni), encoding="utf-8")
    assert k.main(["kontrast", str(bozuk)]) == 1


def test_iki_tema_ayni_belirtec_kumesi(tmp_path: Path) -> None:
    """Açık tema bloğu koyu temanın bütün renk belirteçlerini yeniden tanımlar; eksik → rc=1."""
    temalar = k.temalar(CSS)
    assert set(temalar) == {"koyu", "acik"}
    assert k.belirtecler(temalar["acik"])["zemin"] == "#ffffff" and k.belirtecler(CSS)["zemin"] != "#ffffff"
    eksik = CSS.replace("    --isik-2: #e1e8f5;\n", "", 1)
    with pytest.raises(ValueError, match="isik-2"):
        k.temalar(eksik)
    yol = tmp_path / "stil.css"
    yol.write_text(eksik, encoding="utf-8")
    assert k.main(["kontrast", str(yol)]) == 1


def test_renk_yalniz_belirtecte() -> None:
    """Renk değeri yalnız BELİRTEÇLER bölümünde (koyu ``:root`` + açık tema bloğu)."""
    govde = CSS[CSS.index("}", CSS.index(":root")) + 1:]
    govde = re.sub(r"@media\s*\(prefers-color-scheme: light\)\s*\{\s*:root\s*\{[^}]*\}\s*\}", "", govde)
    govde = re.sub(r"/\*.*?\*/", "", govde, flags=re.S)
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", govde)


def test_her_renk_belirteci_bir_ciftte() -> None:
    kullanilan = {ad for cift in k.CIFTLER for ad in cift[:2]} | k.DEKORATIF
    assert set(k.belirtecler(CSS)) <= kullanilan


def test_tema_kullanim_eslenmis() -> None:
    assert k.kullanim_hatalari(CSS) == []
    assert k.main(["kontrast", str(Path(k.__file__).resolve().parent.parent / "tema" / "stil.css")]) == 0


@pytest.mark.parametrize(("eski", "yeni", "beklenen"), [
    (".not { color: var(--metin-ikincil);", ".not { color: var(--cizgi);",
     ".not { color }: --cizgi hiçbir metin çiftinde ön plan değil"),  # M12
    (".alt { border-top: var(--cerceve); color: var(--metin-ikincil);", ".alt { border-top: var(--cerceve); color: var(--cizgi);",
     ".alt { color }: --cizgi hiçbir metin çiftinde ön plan değil"),  # M14
    ("background: var(--uyari);", "background: var(--cizgi);", ".etiket { background }: --cizgi hiçbir çiftte zemin değil"),
    ("background: var(--uyari);", "background: var(--isik-1);", ".etiket { background }: DEKORATIF --isik-1 gradyan dışında"),
    ("var(--isik-2), transparent", "var(--cizgi), transparent", ".isik { background }: gradyanda çiftsiz/dekoratif olmayan --cizgi"),
    (".kvkk { color: var(--metin-ikincil);", ".kvkk { color: #737373;", ".kvkk { color }: renk tek belirteç değil"),
    ("background: var(--yuzey); font-size", "background: #171717; font-size", "table { background }: belirteç dışı renk"),
    ("background: var(--yuzey); color: var(--metin-ikincil); padding", "background: var(--yuzey); color: var(--vurgu-uzeri); padding",
     ".istenecek: aynı kuralda --vurgu-uzeri / --yuzey metin çifti yok"),
])
def test_eslenmemis_kullanim_rc1(tmp_path: Path, eski: str, yeni: str, beklenen: str) -> None:
    """Ş2: kullanım CSS'ten okunur; eşlenmemiş kullanım hem listede hem rc'de görünür."""
    assert CSS.count(eski) == 1
    bozuk = CSS.replace(eski, yeni)
    assert any(beklenen in h for h in k.kullanim_hatalari(bozuk)), k.kullanim_hatalari(bozuk)
    yol = tmp_path / "stil.css"
    yol.write_text(bozuk, encoding="utf-8")
    assert k.main(["kontrast", str(yol)]) == 1


def test_dekoratif_yalniz_gradyanda(monkeypatch: pytest.MonkeyPatch) -> None:
    """M18: DEKORATIF çift belirteçleriyle kesişmez; genişletilirse düz kullanım RED olur."""
    assert k.DEKORATIF.isdisjoint({ad for cift in k.CIFTLER for ad in cift[:2]})
    monkeypatch.setattr(k, "DEKORATIF", k.DEKORATIF | {"cizgi", "uyari"})
    assert ".etiket { background }: DEKORATIF --uyari gradyan dışında" in k.kullanim_hatalari(CSS)
