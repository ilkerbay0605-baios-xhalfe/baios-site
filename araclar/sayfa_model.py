"""baios.dev sayfa modeli (km-074 motor-1; km-075 w2a n-dil): içerik dosyası → URL yolu → çıktı dosyası; dil eşleri.

``uret.py``'den ayrıldı (≤250 tavanı). Eş kuralı ``icerik_dogrula._es_hatalari`` ile aynı: başka beyanlı dil,
karşılıklı (normalize ``eslesik``, G10), aynı ``kimlik``. Bir eş grubunda olmayan her beyanlı dil (denetim yalnız
``durum: istenecek`` iken izin verir) ``istenecek`` iskeletiyle tamamlanır; metin uydurulmaz. Dil kümesi
``site.yaml diller[]`` (``dil.Diller``); tek dilli sitede eş/iskelet yoktur.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dil import Diller
from icerik_dogrula import es_yollari
from yaml_alt import on_bilgi


class UretHatasi(RuntimeError):
    """Üretim durduruldu (içerik RED, çakışan yol, eksik alan, güvensiz çıktı dizini)."""


@dataclass(frozen=True)
class Sayfa:
    """Bir içerik sayfası: ``ad`` = ``icerik/`` altı göreli yol (``tr/gizlilik.md``); ``yol`` = URL yolu."""

    ad: str
    fm: dict[str, Any]
    govde: str
    yol: str

    @property
    def dil(self) -> str:
        return self.ad.split("/")[0]


def dosya_yolu(url_yolu: str) -> str:
    """``/`` → ``index.html`` · ``/x/`` → ``x/index.html`` · ``/404.html`` → ``404.html``."""
    goreli = url_yolu.lstrip("/")
    if not url_yolu.startswith("/") or ".." in goreli.split("/"):
        raise UretHatasi(f"kök-mutlak, '..'sız yol bekleniyordu: {url_yolu!r}")
    return goreli + "index.html" if not goreli or goreli.endswith("/") else goreli


def sayfalari_oku(kok: Path, diller: Diller) -> dict[str, Sayfa]:
    """``icerik/**/*.md`` → ad sıralı sayfalar."""
    sayfalar: dict[str, Sayfa] = {}
    for yol in sorted((kok / "icerik").rglob("*.md")):
        ad = yol.relative_to(kok / "icerik").as_posix()
        sayfalar[ad] = Sayfa(ad, on_bilgi(yol), yol.read_text(encoding="utf-8").split("\n---\n", 1)[1],
                             diller.sayfa_yolu(Path(ad)))
    return sayfalar


def _gecerli_es(s: Sayfa, es: Sayfa) -> bool:
    return (es.dil != s.dil and s.ad in es_yollari(es.fm)
            and es.fm.get("kimlik") == s.fm.get("kimlik"))


def esleri_kur(sayfalar: dict[str, Sayfa], diller: Diller) -> tuple[dict[str, Sayfa], dict[str, dict[str, str]]]:
    """Karşılıklı eşleri gruplar (ad → {dil: ad}); grupta eksik her beyanlı dile ``istenecek`` iskeleti üretir."""
    tum, gruplar = dict(sayfalar), {}
    for ad, s in sayfalar.items():
        if ad in gruplar:
            continue
        grup = {s.dil: ad}
        for es in (sayfalar.get(h) for h in (es_yollari(s.fm) if diller.cok else [])):
            if es is not None and es.dil in diller.onek and es.dil not in grup and _gecerli_es(s, es):
                grup[es.dil] = es.ad
        for diger in (d for d in diller.kodlar if d not in grup):
            es_ad = f"{diger}/{ad.split('/', 1)[1]}"
            if es_ad in sayfalar:
                raise UretHatasi(f"{ad}: iskelet eş yolu dolu: {es_ad}")
            tum[es_ad] = Sayfa(es_ad, {"kimlik": s.fm.get("kimlik"), "dil": diger, "baslik": s.fm.get("baslik"),
                                       "durum": "istenecek", "sablon": "metin",
                                       "istenecek": [f"{diger.upper()} eşi yok (kaynak sayfa {ad})"]}, "",
                               diller.sayfa_yolu(Path(es_ad)))
            grup[diger] = es_ad
        gruplar.update({uye: grup for uye in grup.values()})
    return tum, gruplar
