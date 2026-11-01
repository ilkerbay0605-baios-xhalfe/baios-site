"""baios.dev sayfa modeli (km-074 motor-1): içerik dosyası → URL yolu → çıktı dosyası; TR↔EN eşleri.

``uret.py``'den ayrıldı (≤250 tavanı). Eş kuralı ``icerik_dogrula._es_hatalari`` ile aynı: öteki dil,
karşılıklı (normalize ``eslesik``, G10), aynı ``kimlik``. Geçerli eşi olmayan sayfa (denetim yalnız
``durum: istenecek`` iken izin verir) öteki dilde ``istenecek`` iskeletiyle eşlenir; metin uydurulmaz.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from icerik_dogrula import es_yolu, sayfa_yolu
from yaml_alt import on_bilgi


class UretHatasi(RuntimeError):
    """Üretim durduruldu (içerik RED, çakışan yol, eksik alan, güvensiz çıktı dizini)."""


@dataclass(frozen=True)
class Sayfa:
    """Bir içerik sayfası: ``ad`` = ``icerik/`` altı göreli yol (``tr/gizlilik.md``)."""

    ad: str
    fm: dict[str, Any]
    govde: str

    @property
    def dil(self) -> str:
        return self.ad.split("/")[0]

    @property
    def yol(self) -> str:
        return sayfa_yolu(Path(self.ad))


def dosya_yolu(url_yolu: str) -> str:
    """``/`` → ``index.html`` · ``/x/`` → ``x/index.html`` · ``/404.html`` → ``404.html``."""
    goreli = url_yolu.lstrip("/")
    if not url_yolu.startswith("/") or ".." in goreli.split("/"):
        raise UretHatasi(f"kök-mutlak, '..'sız yol bekleniyordu: {url_yolu!r}")
    return goreli + "index.html" if not goreli or goreli.endswith("/") else goreli


def sayfalari_oku(kok: Path) -> dict[str, Sayfa]:
    """``icerik/**/*.md`` → ad sıralı sayfalar."""
    sayfalar: dict[str, Sayfa] = {}
    for yol in sorted((kok / "icerik").rglob("*.md")):
        ad = yol.relative_to(kok / "icerik").as_posix()
        sayfalar[ad] = Sayfa(ad, on_bilgi(yol), yol.read_text(encoding="utf-8").split("\n---\n", 1)[1])
    return sayfalar


def esleri_kur(sayfalar: dict[str, Sayfa]) -> tuple[dict[str, Sayfa], dict[str, str]]:
    """Karşılıklı eşleri bağlar; geçerli eşi olmayana öteki dilde ``istenecek`` iskeleti üretir."""
    tum, esler = dict(sayfalar), {}
    for ad, s in sayfalar.items():
        es = sayfalar.get(es_yolu(s.fm))
        if es is not None and es.dil != s.dil and es_yolu(es.fm) == ad and es.fm.get("kimlik") == s.fm.get("kimlik"):
            esler[ad] = es.ad
            continue
        diger = "en" if s.dil == "tr" else "tr"
        es_ad = f"{diger}/{ad.split('/', 1)[1]}"
        if es_ad in sayfalar:
            raise UretHatasi(f"{ad}: iskelet eş yolu dolu: {es_ad}")
        tum[es_ad] = Sayfa(es_ad, {"kimlik": s.fm.get("kimlik"), "dil": diger, "baslik": s.fm.get("baslik"),
                                   "durum": "istenecek", "sablon": "metin",
                                   "istenecek": [f"{diger.upper()} eşi yok (kaynak sayfa {ad})"]}, "")
        esler[ad], esler[es_ad] = es_ad, ad
    return tum, esler
