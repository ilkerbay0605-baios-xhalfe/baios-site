"""baios.dev içerik ağacı şema denetimi (km-074 iskelet-1; CMS-1 a motorunun ilk taşı, HTML üretmez).

Kullanım: ``python3 araclar/icerik_dogrula.py [KOK]`` — hata yoksa rc=0, varsa her hatayı basar, rc=1.
Denetler: ön bilgi zorunlu alanları · durum/dil değerleri · TR↔EN eşi (``eslesik`` öteki dilde,
karşılıklı, aynı ``kimlik``, yol normalize; yoksa ``durum: istenecek``) · ``kaynak`` boş değil, öğeleri boş olmayan
dizgi · yönlendirme hedefi var · veri/site YAML'leri ayrışır. YAML alt kümesi: ``yaml_alt`` modülü.
"""
from __future__ import annotations

import posixpath
import sys
from pathlib import Path
from typing import Any

from yaml_alt import SemaHatasi, on_bilgi, yaml_oku

ZORUNLU = ("kimlik", "dil", "slug", "baslik", "durum", "kaynak", "eslesik")
DURUMLAR = {"taslak", "istenecek", "onayli", "yayinda"}
DILLER = {"tr", "en"}
BEKLEYEN = {"W1-bekler", "istenecek"}


def sayfa_yolu(goreli: Path) -> str:
    """``tr/gizlilik.md`` → ``/gizlilik/``; ``en/index.md`` → ``/en/``; 404 → ``…/404.html``."""
    onek = "/" if goreli.parts[0] == "tr" else "/en/"
    govde = Path(*goreli.parts[1:]).with_suffix("")
    if govde.name == "404":
        return f"{onek}404.html"
    return onek if govde.name == "index" else f"{onek}{govde.as_posix()}/"


def _bos(deger: Any) -> bool:
    return deger in (None, "", [], {})


def es_yolu(fm: dict[str, Any]) -> str:
    """``eslesik`` normalize (G10): ``en/../tr/404.md`` → ``tr/404.md``; boşsa ``""``."""
    ham = str(fm.get("eslesik") or "")
    return posixpath.normpath(ham) if ham else ""


def _dizgi_listesi(deger: Any) -> bool:
    """Boş olmayan, öğeleri boş olmayan dizgi olan liste mi (sayfa + ürün ``kaynak`` ortak kuralı)."""
    return isinstance(deger, list) and bool(deger) and all(isinstance(x, str) and x.strip() for x in deger)


def denetle(kok: Path) -> tuple[list[str], int]:
    """İçerik ağacını denetler; (hatalar, istenecek öğe sayısı) döner."""
    hatalar: list[str] = []
    istenecek = 0
    sayfalar: dict[str, dict[str, Any]] = {}
    for yol in sorted((kok / "icerik").rglob("*.md")):
        ad = yol.relative_to(kok / "icerik").as_posix()
        try:
            sayfalar[ad] = on_bilgi(yol)
        except (SemaHatasi, UnicodeDecodeError) as hata:
            hatalar.append(f"{ad}: {hata}")
    for ad, fm in sayfalar.items():
        eksik = [a for a in ZORUNLU if a not in fm or (a != "eslesik" and _bos(fm[a]))]
        hatalar += [f"{ad}: zorunlu alan eksik/boş: {a}" for a in eksik]
        if fm.get("dil") not in DILLER or fm.get("dil") != ad.split("/")[0]:
            hatalar.append(f"{ad}: dil {fm.get('dil')!r} dizinle uyumsuz")
        if fm.get("durum") not in DURUMLAR:
            hatalar.append(f"{ad}: geçersiz durum {fm.get('durum')!r}")
        if fm.get("durum") in ("onayli", "yayinda") and _bos(fm.get("onay")):
            hatalar.append(f"{ad}: {fm['durum']} için onay kaynağı yok")
        if str(fm.get("slug")) != Path(ad).stem:
            hatalar.append(f"{ad}: slug {fm.get('slug')!r} dosya adıyla uyumsuz")
        istenecek += len(fm.get("istenecek") or [])
        listeler = [x for a in ("kaynak", "istenecek") for x in (fm.get(a) if isinstance(fm.get(a), list) else [])]
        if any(not isinstance(x, str) for x in listeler):
            hatalar.append(f"{ad}: kaynak/istenecek öğeleri dizgi olmalı ('k: v' değil)")
        if any(isinstance(x, str) and not x.strip() for x in listeler):
            hatalar.append(f"{ad}: kaynak/istenecek listesinde boş öğe")
        if fm.get("durum") == "istenecek" and _bos(fm.get("istenecek")):
            hatalar.append(f"{ad}: durum istenecek ama istenecek listesi boş")
        hatalar += _es_hatalari(ad, fm, sayfalar)
    yollar = {sayfa_yolu(Path(ad)) for ad in sayfalar}
    kimlikler = {fm.get("kimlik") for fm in sayfalar.values()}
    veri_hata, veri_ist = _veri_denetle(kok, yollar, kimlikler)
    return hatalar + veri_hata, istenecek + veri_ist


def _es_hatalari(ad: str, fm: dict[str, Any], sayfalar: dict[str, dict[str, Any]]) -> list[str]:
    """Eş kuralı: beyanlı eş öteki dilde olmalı (öz-eş / TR↔TR RED, ``durum``dan bağımsız);
    eş karşılıklı (``eşin eslesik`` = bu sayfa) ve aynı ``kimlik``te olmalı — eş yoksa yalnız
    ``durum: istenecek`` tolere edilir."""
    es_ad = es_yolu(fm)
    kendi, es_dil = ad.split("/")[0], es_ad.split("/")[0]
    if es_ad and (es_dil == kendi or es_dil not in DILLER):
        return [f"{ad}: TR↔EN eşi öteki dilde değil: {es_ad!r}"]
    es = sayfalar.get(es_ad)
    if es is None or es_yolu(es) != ad or es.get("kimlik") != fm.get("kimlik"):
        if fm.get("durum") != "istenecek":
            return [f"{ad}: TR↔EN eşi yok/tutarsız: {es_ad!r}"]
    return []


def _yaml(kok: Path, goreli: str, hatalar: list[str]) -> dict[str, Any]:
    try:
        return yaml_oku((kok / goreli).read_text(encoding="utf-8"))
    except (OSError, SemaHatasi, UnicodeDecodeError) as hata:
        hatalar.append(f"{goreli}: {hata}")
        return {}


def _veri_denetle(kok: Path, yollar: set[str], kimlikler: set[Any]) -> tuple[list[str], int]:
    """site.yaml + veri/*.yaml: yönlendirme hedefi, ürün kaynağı, menü kimliği, marka varlıkları."""
    hatalar: list[str] = []
    istenecek = 0
    for y in _yaml(kok, "veri/yonlendirmeler.yaml", hatalar).get("yonlendirmeler") or []:
        hedef, durum, ad = str(y.get("hedef") or ""), y.get("durum"), y.get("kaynak_yol")
        if _bos(ad) or _bos(y.get("gerekce")):
            hatalar.append(f"yönlendirme {ad!r}: kaynak_yol/gerekce boş")
        if not hedef and durum not in BEKLEYEN:
            hatalar.append(f"yönlendirme {ad!r}: hedef boş, durum {durum!r}")
        elif hedef and not hedef.startswith("https://") and hedef not in yollar:
            hatalar.append(f"yönlendirme {ad!r}: hedef sayfa yok: {hedef}")
    for u in _yaml(kok, "veri/urunler.yaml", hatalar).get("urunler") or []:
        if _bos(u.get("ad")) or _bos(u.get("kaynak")):
            hatalar.append(f"ürün {u.get('kimlik')!r}: ad/kaynak boş")
        elif not _dizgi_listesi(u.get("kaynak")):  # G9: [""] / ["  "] / [k: v]
            hatalar.append(f"ürün {u.get('kimlik')!r}: kaynak öğeleri boş olmayan dizgi olmalı")
        istenecek += sum(1 for v in (u.get("tek_cumle") or {}).values() if _bos(v))
    site = _yaml(kok, "site.yaml", hatalar)
    hatalar += [f"site.yaml menü: sayfa yok: {m.get('kimlik')!r}"
                for m in site.get("menu") or [] if m.get("kimlik") not in kimlikler]
    for ad, varlik in (site.get("marka") or {}).items():
        if varlik.get("durum") == "istenecek":
            istenecek += 1
        elif not (kok / str(varlik.get("yol"))).exists():
            hatalar.append(f"site.yaml marka.{ad}: dosya yok: {varlik.get('yol')}")
    return hatalar, istenecek


def main(argv: list[str]) -> int:
    """Komut satırı girişi."""
    kok = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    hatalar, istenecek = denetle(kok)
    for hata in hatalar:
        print(f"HATA {hata}")
    print(f"sayfa denetimi: {len(hatalar)} hata · istenecek öğe: {istenecek}")
    return 1 if hatalar else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
