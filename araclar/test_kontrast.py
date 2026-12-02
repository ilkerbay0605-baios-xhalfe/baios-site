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
    ("--baios-ink-muted: #5e5a51", "--baios-ink-muted: #8b8579"),  # açık tema (zeminde 3:1 civarı)
    ("--baios-ink-muted: #bab7af", "--baios-ink-muted: #7a766c"),  # koyu tema
])
def test_esik_alti_cift_rc1(tmp_path: Path, eski: str, yeni: str) -> None:
    assert CSS.count(eski) == 1
    bozuk = tmp_path / "stil.css"
    bozuk.write_text(CSS.replace(eski, yeni), encoding="utf-8")
    assert k.main(["kontrast", str(bozuk)]) == 1


def test_iki_tema_ayni_belirtec_kumesi(tmp_path: Path) -> None:
    """Koyu tema bloğu açık tabanın bütün renk belirteçlerini yeniden tanımlar; eksik → rc=1."""
    temalar = k.temalar(CSS)
    assert set(temalar) == {"koyu", "acik"}
    assert k.belirtecler(temalar["koyu"])["baios-ground"] == "#17181a"
    assert k.belirtecler(CSS)["baios-ground"] == "#f4f1ec"
    eksik = CSS.replace("        --baios-xhalfe-edge: #d08a55;\n", "", 1)
    with pytest.raises(ValueError, match="xhalfe-edge"):
        k.temalar(eksik)
    yol = tmp_path / "stil.css"
    yol.write_text(eksik, encoding="utf-8")
    assert k.main(["kontrast", str(yol)]) == 1


def test_renk_yalniz_belirtecte() -> None:
    """Renk değeri yalnız BELİRTEÇLER bölümünde (açık ``:root`` + koyu tema bloğu)."""
    govde = CSS[CSS.index("}", CSS.index(":root")) + 1:]
    govde = re.sub(r"@media\s*\(prefers-color-scheme: dark\)\s*\{\s*:root\s*\{[^}]*\}\s*\}", "", govde)
    govde = re.sub(r"/\*.*?\*/", "", govde, flags=re.S)
    assert "prefers-color-scheme" not in govde
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", govde)


def test_her_renk_belirteci_bir_ciftte() -> None:
    kullanilan = {ad for cift in k.CIFTLER for ad in cift[:2]} | k.DEKORATIF
    assert set(k.belirtecler(CSS)) <= kullanilan


def test_tema_kullanim_eslenmis() -> None:
    assert k.kullanim_hatalari(CSS) == []
    assert k.main(["kontrast", str(Path(k.__file__).resolve().parent.parent / "tema" / "stil.css")]) == 0


_NOT = ".baios-kanit__not { color: var(--baios-ink-muted); }"


@pytest.mark.parametrize(("eski", "yeni", "beklenen"), [
    (_NOT, _NOT.replace("ink-muted", "border"), ".baios-kanit__not { color }: --baios-border hiçbir metin çiftinde ön plan değil"),
    (".baios-serit__ust { color: var(--baios-xhalfe-ink-muted);", ".baios-serit__ust { color: var(--baios-xhalfe-edge);",
     ".baios-serit__ust { color }: --baios-xhalfe-edge hiçbir metin çiftinde ön plan değil"),
    (".baios-etiket--hedef { background: var(--baios-surface-raised);", ".baios-etiket--hedef { background: var(--baios-border);",
     ".baios-etiket--hedef { background }: --baios-border hiçbir çiftte zemin değil"),
    (_NOT, _NOT.replace("var(--baios-ink-muted)", "#737373"), ".baios-kanit__not { color }: renk tek belirteç değil"),
    ("table { background: var(--baios-surface);", "table { background: #171717;", "table { background }: belirteç dışı renk"),
    ("background: var(--baios-surface); color: var(--baios-ink-muted); }",
     "background: var(--baios-surface); color: var(--baios-on-patina); }",
     ".istenecek: aynı kuralda --baios-on-patina / --baios-surface metin çifti yok"),
    ("--baios-cerceve-serit: 1px solid var(--baios-xhalfe-edge);", "--baios-cerceve-serit: 1px solid var(--baios-ink-muted);",
     ".baios-serit { border }: --baios-ink-muted hiçbir arayüz çiftinde ön plan değil"),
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
    monkeypatch.setattr(k, "DEKORATIF", k.DEKORATIF | {"baios-surface-raised"})
    assert ".etiket { background }: DEKORATIF --baios-surface-raised gradyan dışında" in k.kullanim_hatalari(CSS)
