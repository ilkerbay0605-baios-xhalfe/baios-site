"""Geçici görsel kimlik bekçisi (İlker 2026-12-02, km-074): bileşen stilleri yalnız belirteç okur.

``tema/stil.css`` iki bölümdür: BELİRTEÇLER (açık ``:root`` + koyu tema bloğu) ve BİLEŞENLER. Kurumsal kimlik
gelince yalnız BELİRTEÇLER değişsin diye BİLEŞENLER'deki renk, yazı, boşluk, köşe, çizgi ve odak değerleri
``var(--…)`` ya da nötr değer (0, auto, none, inherit, transparent, 100%) olmalıdır.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

CSS = (Path(__file__).resolve().parent.parent / "tema" / "stil.css").read_text(encoding="utf-8")
BILESEN_ISARET = "/* ============================ BİLEŞENLER ============================ */"
DENETLENEN = {
    "color", "background", "background-color", "font-family", "font-size", "font-weight", "line-height",
    "letter-spacing", "padding", "padding-top", "padding-bottom", "margin", "margin-top", "margin-bottom",
    "margin-left", "margin-right", "gap", "border", "border-top", "border-bottom", "border-radius", "outline",
    "outline-offset", "min-height", "max-width", "text-underline-offset", "font",
}
NOTR = {"0", "auto", "none", "inherit", "transparent", "100%"}  # 100%: yerleşim, kimlik değeri değil
GRADYAN = re.compile(r"^(radial-gradient|linear-gradient|circle|at|\d+%|\d+deg)$")


def _bolumler(css: str) -> tuple[str, str]:
    """(BELİRTEÇLER, BİLEŞENLER) metinleri; işaret yoksa ValueError."""
    if css.count(BILESEN_ISARET) != 1 or "BELİRTEÇLER" not in css.split(BILESEN_ISARET)[0]:
        raise ValueError("stil.css: BELİRTEÇLER / BİLEŞENLER bölüm işaretleri yok")
    bas, son = css.split(BILESEN_ISARET)
    return bas, son


def ihlaller(css: str) -> list[str]:
    """BİLEŞENLER'de belirteç dışı değer taşıyan bildirimler (``seçici { özellik: değer }``)."""
    _, bilesen = _bolumler(css)
    bilesen = re.sub(r"/\*.*?\*/", "", bilesen, flags=re.S)
    bilesen = re.sub(r"@keyframes[^{]*\{(?:[^{}]*\{[^}]*\})*[^}]*\}", "", bilesen)
    sonuc: list[str] = []
    for secici, govde in re.findall(r"([^{}]+)\{([^{}]*)\}", bilesen):
        for ozellik, deger in re.findall(r"([a-z-]+)\s*:\s*([^;]+)", govde):
            if ozellik not in DENETLENEN:
                continue
            kalan = re.sub(r"var\(--[a-z0-9-]+\)", "", deger.replace("!important", ""))
            yabanci = [p for p in re.findall(r"[^\s,()]+", kalan)
                       if p not in NOTR and not (ozellik.startswith("background") and GRADYAN.match(p))]
            if yabanci:
                sonuc.append(f"{secici.strip()} {{ {ozellik}: {deger.strip()} }}")
    return sonuc


def test_bilesenler_yalniz_belirtec_okur() -> None:
    assert ihlaller(CSS) == []


@pytest.mark.parametrize("ek", [".x { padding: 1rem; }", ".x { color: red; }", ".x { border-radius: 4px; }",
                                ".x { font-family: Georgia, serif; }", ".x { margin: 0 2px; }",
                                ".x { background: linear-gradient(#000, var(--zemin)); }"])
def test_belirtec_disi_deger_yakalanir(ek: str) -> None:
    assert ihlaller(CSS + "\n" + ek + "\n") == [ek.replace(";", "")]


def test_kullanilan_her_belirtec_tanimli() -> None:
    belirtec, bilesen = _bolumler(CSS)
    tanimli = set(re.findall(r"--([a-z0-9-]+)\s*:", belirtec))
    kullanilan = set(re.findall(r"var\(--([a-z0-9-]+)\)", bilesen))
    assert kullanilan <= tanimli, sorted(kullanilan - tanimli)
    assert {"baios-ground", "baios-ink", "baios-patina", "baios-font-govde", "baios-space-4", "baios-radius-md",
            "baios-odak", "baios-logo-boyut"} <= tanimli


def test_bilesenlerde_ozel_ozellik_tanimi_yok() -> None:
    """Belirteç yalnız BELİRTEÇLER'de tanımlanır (bildirim gövdesinde ``--x:`` yok; BEM ``--ikincil:hover`` seçicidir)."""
    govdeler = "".join(re.findall(r"\{([^{}]*)\}", _bolumler(CSS)[1]))
    assert not re.search(r"--[a-z0-9-]+\s*:", govdeler)
    assert re.search(r"--[a-z0-9-]+\s*:", "".join(re.findall(r"\{([^{}]*)\}", ".x { --y: 1px; }")))


def test_bolum_isareti_zorunlu() -> None:
    with pytest.raises(ValueError):
        _bolumler(CSS.replace(BILESEN_ISARET, ""))
