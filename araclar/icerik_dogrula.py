"""baios.dev içerik ağacı şema denetimi (km-074 iskelet-1; CMS-1 a motorunun ilk taşı, HTML üretmez).

Kullanım: ``python3 araclar/icerik_dogrula.py [KOK]`` — hata yoksa rc=0, varsa her hatayı basar, rc=1.
Denetler: ön bilgi zorunlu alanları · durum/dil değerleri (dil kümesi ``site.yaml diller[]``, ``dil.py``) ·
diller arası eş (``eslesik`` öteki beyanlı dilde, karşılıklı, aynı ``kimlik``, yol normalize; yoksa ``durum:
istenecek``; tek dilli sitede ``eslesik`` istenmez) · ``kaynak`` boş değil, öğeleri boş olmayan dizgi ·
yönlendirme hedefi var · veri/site YAML'leri ayrışır (``veri/*.yaml`` yoksa boş). YAML alt kümesi: ``yaml_alt``.
"""
from __future__ import annotations

import posixpath
import sys
from pathlib import Path
from typing import Any

from dil import DilHatasi, Diller
from yaml_alt import SemaHatasi, on_bilgi, yaml_oku

ZORUNLU = ("kimlik", "dil", "slug", "baslik", "durum", "kaynak", "eslesik")  # eslesik yalnız ≥2 dilde
DURUMLAR = {"taslak", "istenecek", "onayli", "yayinda"}
BEKLEYEN = {"W1-bekler", "istenecek"}
VERI_YOKSA_BOS = ("veri/urunler.yaml", "veri/yonlendirmeler.yaml")  # Karar 5: kart/yönlendirme verisi isteğe bağlı


def _bos(deger: Any) -> bool:
    return deger in (None, "", [], {})


def es_yollari(fm: dict[str, Any]) -> list[str]:
    """``eslesik`` normalize (G10): ``en/../tr/404.md`` → ``tr/404.md``; dizgi ya da (≥3 dilde) liste; boşsa ``[]``."""
    ham = fm.get("eslesik")
    return [posixpath.normpath(str(x)) for x in (ham if isinstance(ham, list) else [ham]) if x]


def es_yolu(fm: dict[str, Any]) -> str:
    """İlk normalize eş yolu; boşsa ``""`` (iki dilli sitenin tek eşi)."""
    return (es_yollari(fm) or [""])[0]


def _dizgi_listesi(deger: Any) -> bool:
    """Boş olmayan, öğeleri boş olmayan dizgi olan liste mi (sayfa + ürün ``kaynak`` ortak kuralı)."""
    return isinstance(deger, list) and bool(deger) and all(isinstance(x, str) and x.strip() for x in deger)


def denetle(kok: Path) -> tuple[list[str], int]:
    """İçerik ağacını denetler; (hatalar, istenecek öğe sayısı) döner."""
    hatalar: list[str] = []
    istenecek = 0
    site = _yaml(kok, "site.yaml", hatalar)
    try:
        diller = Diller.site(site)
    except DilHatasi as hata:
        return hatalar + [str(hata)], 0
    zorunlu = ZORUNLU if diller.cok else tuple(a for a in ZORUNLU if a != "eslesik")
    sayfalar: dict[str, dict[str, Any]] = {}
    for yol in sorted((kok / "icerik").rglob("*.md")):
        ad = yol.relative_to(kok / "icerik").as_posix()
        try:
            sayfalar[ad] = on_bilgi(yol)
        except (SemaHatasi, UnicodeDecodeError) as hata:
            hatalar.append(f"{ad}: {hata}")
    for ad, fm in sayfalar.items():
        eksik = [a for a in zorunlu if a not in fm or (a != "eslesik" and _bos(fm[a]))]
        hatalar += [f"{ad}: zorunlu alan eksik/boş: {a}" for a in eksik]
        if fm.get("dil") not in diller.kodlar or fm.get("dil") != ad.split("/")[0]:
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
        hatalar += _es_hatalari(ad, fm, sayfalar, diller) if diller.cok else []
    yollar = {diller.sayfa_yolu(Path(ad)) for ad in sayfalar if ad.split("/")[0] in diller.onek}
    kimlikler = {fm.get("kimlik") for fm in sayfalar.values()}
    veri_hata, veri_ist = _veri_denetle(kok, site, yollar, kimlikler)
    return hatalar + veri_hata, istenecek + veri_ist


def _es_hatalari(ad: str, fm: dict[str, Any], sayfalar: dict[str, dict[str, Any]], diller: Diller) -> list[str]:
    """Eş kuralı (≥2 dil): her beyanlı eş başka beyanlı dilde, diller tekrarsız (öz-eş / TR↔TR RED, ``durum``dan
    bağımsız); eş karşılıklı (eşin ``eslesik``i bu sayfayı içerir) ve aynı ``kimlik``te — öteki her dilde geçerli
    eş yoksa yalnız ``durum: istenecek`` tolere edilir."""
    hedefler = es_yollari(fm)
    kendi, es_dilleri = ad.split("/")[0], [h.split("/")[0] for h in hedefler]
    if any(d == kendi or d not in diller.kodlar for d in es_dilleri) or len(set(es_dilleri)) != len(es_dilleri):
        return [f"{ad}: TR↔EN eşi öteki dilde değil: {', '.join(hedefler)!r}"]
    gecerli = {h.split("/")[0] for h in hedefler if (es := sayfalar.get(h)) is not None
               and ad in es_yollari(es) and es.get("kimlik") == fm.get("kimlik")}
    if gecerli != set(diller.kodlar) - {kendi} and fm.get("durum") != "istenecek":
        return [f"{ad}: TR↔EN eşi yok/tutarsız: {', '.join(hedefler)!r}"]
    return []


def _yaml(kok: Path, goreli: str, hatalar: list[str]) -> dict[str, Any]:
    try:
        return yaml_oku((kok / goreli).read_text(encoding="utf-8"))
    except FileNotFoundError as hata:
        if goreli not in VERI_YOKSA_BOS:
            hatalar.append(f"{goreli}: {hata}")
        return {}
    except (OSError, SemaHatasi, UnicodeDecodeError) as hata:
        hatalar.append(f"{goreli}: {hata}")
        return {}


def _veri_denetle(kok: Path, site: dict[str, Any], yollar: set[str], kimlikler: set[Any]) -> tuple[list[str], int]:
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
    hatalar += [f"site.yaml menü: sayfa yok: {m.get('kimlik')!r}"
                for m in site.get("menu") or [] if m.get("kimlik") not in kimlikler]
    for ad, varlik in (site.get("marka") or {}).items():
        if not isinstance(varlik, dict):
            continue  # marka.ad (Karar 1) dizgidir; varlık değil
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
