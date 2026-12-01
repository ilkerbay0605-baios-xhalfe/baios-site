"""Site dil kümesi (km-075 w2a; Karar 3): ``site.yaml diller[]`` tek kaynak — dil sayısı serbest (1..n).

Her öğe: ``kod`` (``icerik/<kod>/`` dizini, ``html lang``, ``hreflang``) · ``onek`` (URL öneki, ``/`` ile
başlar ve biter) · ``varsayilan`` (tam bir dil; ``x-default`` hedefi) · ``locale`` (``og:locale``). Motor dil
adı, sayısı ya da öneki bilmez; hepsi buradan okunur. Eksik/çelişkili beyan → ``DilHatasi`` (geri dönüş yok).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


class DilHatasi(ValueError):
    """``site.yaml diller[]`` beyanı eksik ya da çelişkili."""


@dataclass(frozen=True)
class Diller:
    """Beyanlı diller, ``site.yaml`` sırasıyla (hreflang ve dil seçici bu sırayı izler)."""

    kodlar: tuple[str, ...]
    onek: dict[str, str]
    varsayilan: str
    locale: dict[str, str]

    @classmethod
    def site(cls, site: dict[str, Any]) -> Diller:
        """``site.yaml`` sözlüğünden kurar; kod tekrarı, varsayılan sayısı ≠ 1, eksik alan → ``DilHatasi``."""
        ham = site.get("diller")
        if not isinstance(ham, list) or not ham:
            raise DilHatasi("site.yaml diller boş ya da liste değil")
        if any(not isinstance(d, dict) for d in ham):
            raise DilHatasi("site.yaml diller öğeleri eşleme olmalı")
        for d in ham:
            eksik = [a for a in ("kod", "onek", "locale") if not str(d.get(a) or "").strip()]
            if eksik:
                raise DilHatasi(f"site.yaml diller {d.get('kod')!r}: eksik {', '.join(eksik)}")
            if not (str(d["onek"]).startswith("/") and str(d["onek"]).endswith("/")):
                raise DilHatasi(f"site.yaml diller {d['kod']!r}: onek '/' ile başlayıp bitmeli: {d['onek']!r}")
        kodlar = tuple(str(d["kod"]) for d in ham)
        if len(set(kodlar)) != len(kodlar):
            raise DilHatasi(f"site.yaml diller kod tekrarı: {list(kodlar)}")
        varsayilan = [str(d["kod"]) for d in ham if d.get("varsayilan") is True]
        if len(varsayilan) != 1:
            raise DilHatasi(f"site.yaml diller: tam bir varsayilan: true gerekir (bulunan {varsayilan})")
        return cls(kodlar, {str(d["kod"]): str(d["onek"]) for d in ham}, varsayilan[0],
                   {str(d["kod"]): str(d["locale"]) for d in ham})

    @property
    def cok(self) -> bool:
        """Birden fazla dil var mı (eş/``eslesik`` ve dil seçici yalnız o zaman anlamlı)."""
        return len(self.kodlar) > 1

    def sayfa_yolu(self, goreli: Path) -> str:
        """``tr/x.md`` → ``/x/``; ``en/index.md`` → ``/en/``; 404 → ``<önek>404.html``; ``tr/x.html.md`` → ``/x.html``."""
        onek = self.onek[goreli.parts[0]]
        govde = Path(*goreli.parts[1:]).with_suffix("")
        if govde.name == "404":
            return f"{onek}404.html"
        if govde.suffix == ".html":  # ``tr/gizlilik.html.md`` → ``/gizlilik.html`` (canlıdaki yol korunur, km-074)
            return f"{onek}{govde.as_posix()}"
        return onek if govde.name == "index" else f"{onek}{govde.as_posix()}/"

    def yol_dili(self, goreli: str) -> str:
        """Çıktı dosyasının dili, yolundan: öneki yolun başı olan en uzun önekli dil (yönlendirme de yolunun dili);
        hiçbir öneke düşmüyorsa ``""`` (denetçi ``html lang`` uyumsuzluğu olarak raporlar)."""
        yol = "/" + goreli.lstrip("/")
        uyan = [k for k in self.kodlar if yol.startswith(self.onek[k])]
        return max(uyan, key=lambda k: len(self.onek[k])) if uyan else ""
