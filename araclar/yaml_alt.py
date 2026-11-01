"""baios.dev içerik ağacı için stdlib YAML alt kümesi ayrıştırıcısı (km-074; PyYAML bilinçli olarak yok).

Desteklenen alt küme:
  ``anahtar: değer`` · ``anahtar:`` + girintili blok (eşleme ya da ``- öğe`` listesi; ``- k: v`` eşleme
  öğeleri) · tek satırlık ``[a, b]`` ve ``{k: v, k2: v2}`` · ``"…"``/``'…'`` tırnak · yalnız tam satır
  ``#`` yorumu · ``true``/``false``. Ön bilgi ``.md`` başında ``---`` satırları arasındadır.
Alt küme dışı girdi (çok satırlı dizgi, çapa, satır sonu yorumu, iç içe akış) desteklenmez.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

_ANAHTAR = re.compile(r"^([A-Za-z_][\w-]*):(?:\s+(.*))?$")


class SemaHatasi(ValueError):
    """Desteklenen YAML alt kümesine uymayan girdi."""


def _skaler(ham: str) -> Any:
    s = ham.strip()
    if s.startswith("[") and s.endswith("]"):
        return [_skaler(p) for p in s[1:-1].split(",") if p.strip()]
    if s.startswith("{") and s.endswith("}"):
        cift = (p.partition(":") for p in s[1:-1].split(",") if p.strip())
        return {k.strip(): _skaler(v) for k, _, v in cift}
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        return s[1:-1]
    if ": " in s or " #" in s or s.endswith(":"):
        raise SemaHatasi(f"tırnaksız değerde ': '/' #' (YAML belirsiz): {s!r}")
    if s.isdigit():
        return int(s)
    return {"true": True, "false": False}.get(s, s)


def _blok(satir: list[list[Any]], i: int, girinti: int) -> tuple[Any, int]:
    if satir[i][1].startswith("- ") or satir[i][1] == "-":
        liste: list[Any] = []
        while i < len(satir) and satir[i][0] == girinti and satir[i][1].startswith("-"):
            govde = satir[i][1][1:].strip()
            if _ANAHTAR.match(govde):
                satir[i] = [girinti + 2, govde]
                deger, i = _blok(satir, i, girinti + 2)
            else:
                deger, i = _skaler(govde), i + 1
            liste.append(deger)
        return liste, i
    esle: dict[str, Any] = {}
    while i < len(satir) and satir[i][0] == girinti:
        m = _ANAHTAR.match(satir[i][1])
        if not m:
            raise SemaHatasi(f"anahtar beklenirdi: {satir[i][1]!r}")
        anahtar, ham = m.group(1), m.group(2) or ""
        i += 1
        if not ham.strip() and i < len(satir) and satir[i][0] > girinti:
            esle[anahtar], i = _blok(satir, i, satir[i][0])
        else:
            esle[anahtar] = _skaler(ham)
    if i < len(satir) and satir[i][0] > girinti:
        raise SemaHatasi(f"beklenmeyen girinti: {satir[i][1]!r}")
    return esle, i


def yaml_oku(metin: str) -> dict[str, Any]:
    """Alt küme YAML metnini sözlüğe çevirir; uymayan girdide SemaHatasi."""
    satir = [[len(s) - len(s.lstrip(" ")), s.strip()] for s in metin.splitlines()
             if s.strip() and not s.lstrip().startswith("#")]
    if not satir:
        return {}
    sonuc, i = _blok(satir, 0, satir[0][0])
    if i != len(satir) or not isinstance(sonuc, dict):
        raise SemaHatasi("kök bir eşleme olmalı")
    return sonuc


def on_bilgi(yol: Path) -> dict[str, Any]:
    """``.md`` dosyasının ön bilgisini okur."""
    parca = yol.read_text(encoding="utf-8").split("\n---\n", 1)
    if not parca[0].startswith("---\n") or len(parca) < 2:
        raise SemaHatasi("ön bilgi (--- … ---) yok")
    return yaml_oku(parca[0][4:])
