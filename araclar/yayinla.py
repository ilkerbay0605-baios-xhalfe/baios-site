"""Yayın eşitleyici (km-074 yayın düzeni): ``_cikti/`` → depo kökü (GitHub Pages ``main`` kökünden yayınlar).

Sıra: ``uret`` → ``icerik_dogrula`` → ``cikti_denetle`` → ``kontrast``; dördü de yeşilse çıktı köke eşitlenir.
Kurallar:
  bildirim — ``yayin_bildirim.json`` (yayınlanan göreli yol → sha256; sıralı, zaman damgasız → belirlenimci).
  silme    — önceki bildirimde olup yeni çıktıda olmayan yol kökten silinir (bayat sayfa kalmaz); boşalan dizin de.
  ilk koşu — bildirim yoksa "önceki yayın" = ``ESKI_YAYIN`` + kökteki ``en/`` altı dosyalar (eski statik yayın).
  kaynak   — ``KAYNAK`` yollarına (araclar/, icerik/, tema/, veri/, site.yaml, CNAME …) yazılmaz ve silinmez;
             çıktı bir kaynak yoluna düşerse bayt bayt aynı olmalı (``tema/*``, ``CNAME``), değilse RED.
  eski yol — ``KALDIRILACAK`` adlı listedeki yollar (km-074 denetim Ş4: ``prototip/`` iskelet sayfaları ve hiçbir
             sayfanın bağlamadığı tek renk ``logo.png``) bildirimden bağımsız, varsa kökten silinir; ``--kuru``
             bunları «(kaldırılacak eski yol)» notuyla basar. Liste dışı bilinmeyen dosya SİLİNMEZ (genel temizlik
             yok); çıktı bu yollardan birine düşerse RED. Arşiv git geçmişidir.
  ``.nojekyll`` çıktıda yoksa RED (Pages Jekyll işlemesin: ``icerik/*.md`` ön bilgili dosyalar sayfaya çevrilmez).
Kullanım: ``python3 -m araclar.yayinla [--kuru] [KOK]`` — ``--kuru`` yalnız farkı basar, köke yazmaz.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

_ARACLAR = str(Path(__file__).resolve().parent)
if _ARACLAR not in sys.path:
    sys.path.insert(0, _ARACLAR)

import cikti_denetle  # noqa: E402
import icerik_dogrula  # noqa: E402
import kontrast  # noqa: E402
import uret  # noqa: E402

BILDIRIM = "yayin_bildirim.json"
KAYNAK = ("araclar/", "icerik/", "tema/", "veri/", "_cikti/", ".git/", "site.yaml", "CNAME", ".gitignore", BILDIRIM)
# Kaldırılacak eski yollar (km-074 denetim Ş4). ``logo.png``: 12-02 ölçümü — _cikti'deki hiçbir sayfa (korunan
# callback dahil) ve main'deki hiçbir yayın dosyası bağlamıyor; 512x512 tek renk, içerik yok (site.yaml notu).
KALDIRILACAK = ("prototip/", "logo.png")
ESKI_YAYIN = ("index.html", "gizlilik.html", "style.css", "sitemap.xml", "llms.txt", "llms-full.txt", "robots.txt")
ISARET = uret.ISARET  # .nojekyll


class YayinHatasi(RuntimeError):
    """Denetim kırmızı ya da eşitleme kuralı çiğneniyor; köke yazılmaz."""


@dataclass
class Plan:
    """Eşitleme planı: yeni bildirim + yazılacak/aynı/silinecek yollar (hepsi sıralı)."""

    bildirim: dict[str, str]
    yeni: list[str] = field(default_factory=list)
    degisen: list[str] = field(default_factory=list)
    ayni: list[str] = field(default_factory=list)
    sil: list[str] = field(default_factory=list)
    eski_yol: list[str] = field(default_factory=list)  # ``sil``in KALDIRILACAK listesinden gelen alt kümesi
    ilk_kosu: bool = False


def kaynak_mi(goreli: str) -> bool:
    """Kaynak (yayın dışı) yol mu: dizin önekiyle ya da tam adla."""
    return any(goreli.startswith(k) if k.endswith("/") else goreli == k for k in KAYNAK)


def kaldirilacak_mi(goreli: str) -> bool:
    """``KALDIRILACAK`` listesindeki bir eski yol mu (dizin önekiyle ya da tam adla)."""
    return any(goreli.startswith(k) if k.endswith("/") else goreli == k for k in KALDIRILACAK)


def eski_yollar(kok: Path) -> list[str]:
    """Kökte hâlâ duran ``KALDIRILACAK`` dosyaları (sıralı göreli yollar)."""
    yollar = [kok / k for k in KALDIRILACAK if not k.endswith("/")]
    yollar += [p for k in KALDIRILACAK if k.endswith("/") and (kok / k).is_dir() for p in (kok / k).rglob("*")]
    return sorted(p.relative_to(kok).as_posix() for p in yollar if p.is_file())


def _sha(yol: Path) -> str:
    return hashlib.sha256(yol.read_bytes()).hexdigest()


def _guvenli(goreli: str) -> str:
    if not goreli or goreli.startswith("/") or ".." in goreli.split("/"):
        raise YayinHatasi(f"geçersiz yayın yolu: {goreli!r}")
    return goreli


def onceki_yollar(kok: Path) -> tuple[set[str], bool]:
    """Önceki yayının yolları ve ilk koşu mu (bildirim yoksa eski statik yayın listesi)."""
    try:
        veri = json.loads((kok / BILDIRIM).read_text(encoding="utf-8"))
    except FileNotFoundError:
        eski = {y for y in ESKI_YAYIN if (kok / y).is_file()}
        eski |= {p.relative_to(kok).as_posix() for p in (kok / "en").rglob("*") if p.is_file()}
        return eski, True
    except (OSError, ValueError) as hata:
        raise YayinHatasi(f"{BILDIRIM} okunamadı: {hata}") from hata
    yollar = veri.get("yollar") if isinstance(veri, dict) else None
    if not isinstance(yollar, dict):
        raise YayinHatasi(f"{BILDIRIM}: 'yollar' eşlemesi yok")
    return {_guvenli(str(y)) for y in yollar}, False


def planla(kok: Path, cikti: Path) -> Plan:
    """Çıktı ile kökü karşılaştırır; köke dokunmaz."""
    bildirim = {p.relative_to(cikti).as_posix(): _sha(p) for p in sorted(cikti.rglob("*")) if p.is_file()}
    if ISARET not in bildirim:
        raise YayinHatasi(f"çıktıda {ISARET} yok")
    onceki, ilk = onceki_yollar(kok)
    plan = Plan(bildirim=bildirim, ilk_kosu=ilk)
    for goreli, sha in bildirim.items():
        hedef = kok / _guvenli(goreli)
        if kaldirilacak_mi(goreli):
            raise YayinHatasi(f"çıktı kaldırılacak eski yola düşer: {goreli}")
        if kaynak_mi(goreli):
            if not hedef.is_file() or _sha(hedef) != sha:
                raise YayinHatasi(f"çıktı kaynak yolunu değiştirir: {goreli}")
            plan.ayni.append(goreli)
        elif not hedef.exists():
            plan.yeni.append(goreli)
        else:
            (plan.ayni if hedef.is_file() and _sha(hedef) == sha else plan.degisen).append(goreli)
    plan.eski_yol = eski_yollar(kok)
    bayat = {y for y in onceki - bildirim.keys() if not kaynak_mi(y) and (kok / y).is_file()}
    plan.sil = sorted(bayat | set(plan.eski_yol))
    return plan


def uygula(kok: Path, cikti: Path, plan: Plan) -> None:
    """Planı köke uygular: yaz → sil (boşalan dizinler dahil) → bildirimi yaz."""
    for goreli in plan.yeni + plan.degisen:
        hedef = kok / goreli
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes((cikti / goreli).read_bytes())
    for goreli in plan.sil:
        (kok / goreli).unlink()
        dizin = (kok / goreli).parent
        while dizin != kok and not any(dizin.iterdir()):
            dizin.rmdir()
            dizin = dizin.parent
    metin = json.dumps({"yollar": plan.bildirim}, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    (kok / BILDIRIM).write_text(metin, encoding="utf-8", newline="\n")


def denetle(kok: Path, cikti: Path) -> None:
    """Üret + üç denetçi; biri kırmızıysa ``YayinHatasi``."""
    hatalar, _ = icerik_dogrula.denetle(kok)
    if hatalar:
        raise YayinHatasi("icerik_dogrula RED:\n  " + "\n  ".join(hatalar))
    uret.uret(kok, cikti)
    hatalar = cikti_denetle.denetle(cikti, kok)
    if hatalar:
        raise YayinHatasi("cikti_denetle RED:\n  " + "\n  ".join(hatalar))
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        rc = kontrast.main(["kontrast", str(cikti)])
    if rc:
        raise YayinHatasi("kontrast RED:\n" + tampon.getvalue()[-2000:])


def rapor(plan: Plan) -> str:
    """Fark dökümü (``+`` yeni · ``~`` değişen · ``-`` silinen) + sayım."""
    satirlar = [f"+ {y}" for y in plan.yeni] + [f"~ {y}" for y in plan.degisen]
    satirlar += [f"- {y}" + ("  (kaldırılacak eski yol)" if y in plan.eski_yol else "") for y in plan.sil]
    bas = "ilk koşu (bildirim yok; önceki yayın = eski statik dosyalar)" if plan.ilk_kosu else f"önceki: {BILDIRIM}"
    return "\n".join([bas, *satirlar, f"yeni {len(plan.yeni)} · değişen {len(plan.degisen)} · "
                      f"silinen {len(plan.sil)} · aynı {len(plan.ayni)}"])


def yayinla(kok: Path, kuru: bool = False) -> Plan:
    """Denetle → planla → (kuru değilse) uygula."""
    cikti = kok / "_cikti"
    denetle(kok, cikti)
    plan = planla(kok, cikti)
    if not kuru:
        uygula(kok, cikti, plan)
    return plan


def main(argv: list[str]) -> int:
    """Komut satırı girişi; hata → rc=1."""
    secenek = [a for a in argv[1:] if a.startswith("--")]
    if set(secenek) - {"--kuru"}:
        print(f"HATA bilinmeyen seçenek: {secenek}")
        return 2
    konum = [a for a in argv[1:] if not a.startswith("--")]
    kok = Path(konum[0]).resolve() if konum else Path(__file__).resolve().parent.parent
    try:
        plan = yayinla(kok, kuru="--kuru" in secenek)
    except (YayinHatasi, uret.UretHatasi, uret.SemaHatasi, uret.MdHatasi, uret.DilHatasi, OSError, KeyError) as hata:
        print(f"HATA {hata}")
        return 1
    print(rapor(plan) + ("\n(kuru: köke yazılmadı)" if "--kuru" in secenek else f"\n→ {kok} (push yok)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
