"""Üretilen ``_cikti/`` ağacının yapı denetimi (km-074 motor-1; yayın öncesi bekçi, stdlib).

Kullanım: ``python3 araclar/cikti_denetle.py [CIKTI] [KOK]`` — hata yoksa rc=0, varsa her hatayı basar, rc=1.
Site bilgisi ``KOK/site.yaml``'dan (km-075 w2a): ``alan_adi`` · ``diller[]`` (``dil.py``).
Her HTML sayfası: ``<html lang>`` = sayfanın dili (en uzun eşleşen dil öneki; Ş2) · ``hreflang`` tam
olarak beyanlı diller + x-default, dil öbeği karşılıklı (A'nın en'i B ise B'nin tr'si A) · tek ``<h1>``
· header/nav/main/footer birer kez · ilk odaklanabilir öğe ``a.atla → #icerik`` ve ``main#icerik`` · tek stil bağı ``/tema/stil.css`` · satır içi
stil yok (Ş4, ``test_sayfa_erisim.SATIR_ICI`` ile aynı desen). Bütün iç bağlantılar (``href``/``src``,
``https://<alan_adi>/…`` canonical/alternate, meta-refresh ``url=``, ``#parça``) çıktıda bir dosyaya ve
varsa kimliğe çözülür; boş ``href`` kırıktır. Ağaç: ``.nojekyll`` var · ``W1-bekler`` yönlendirme yolu YOK.
km-074 site dönüşü: ``site.yaml korunan[]`` dosyaları sayfa denetimine girmez; çıktıdaki baytları kaynaktakiyle
AYNI olmalı (eksik ya da farklı → "korunan" hatası) · ``sitemap.xml`` varsa her ``<loc>`` çıktıda bir dosyaya çözülür.
"""
from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from dil import DilHatasi, Diller
from ek_dosyalar import EkHatasi, korunan_yollar
from icerik_dogrula import BEKLEYEN
from yaml_alt import SemaHatasi, yaml_oku

SATIR_ICI = re.compile(r"<style\b|(?<![\w-])style\s*=", re.I)
ODAKLANIR = {"a", "button", "input", "select", "textarea"}
BOLGELER = ("header", "nav", "main", "footer")
_YENILE = re.compile(r"^\s*\d+\s*;\s*url=(.+)$", re.I)


class _Toplayici(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.etiketler: list[tuple[str, dict[str, str]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.etiketler.append((tag, {k: v or "" for k, v in attrs}))


def _etiketler(html: str) -> list[tuple[str, dict[str, str]]]:
    t = _Toplayici()
    t.feed(html)
    return t.etiketler


def yol_dosyasi(cikti: Path, yol: str) -> Path:
    """Kök-mutlak URL yolu → çıktıdaki dosya (``/x/`` → ``x/index.html``)."""
    goreli = yol.lstrip("/")
    return cikti / (goreli + "index.html" if goreli.endswith("/") or not goreli else goreli)


def _baglantilar(etiket: list[tuple[str, dict[str, str]]]) -> list[str]:
    sonuc = []
    for t, o in etiket:
        for oz in ("href", "src"):
            if oz in o:
                sonuc.append(o[oz])
        if t == "meta" and o.get("http-equiv", "").lower() == "refresh":
            m = _YENILE.match(o.get("content", ""))
            sonuc.append(m.group(1).strip() if m else "")
    return sonuc


def _sayfa_yolu(goreli: str) -> str:
    """``x/index.html`` → ``/x/``; ``404.html`` → ``/404.html``."""
    if goreli == "index.html" or goreli.endswith("/index.html"):
        return "/" + goreli[: -len("index.html")]
    return "/" + goreli


def denetle(cikti: Path, kok: Path) -> list[str]:
    """Çıktı ağacını ``kok/site.yaml`` beyanına göre denetler; hata satırları döner (boş = geçti)."""
    try:
        site = yaml_oku((kok / "site.yaml").read_text(encoding="utf-8"))
        diller = Diller.site(site)
        alan = f"https://{site['alan_adi']}"
        korunan = korunan_yollar(site)
    except (OSError, SemaHatasi, DilHatasi, KeyError, EkHatasi) as hata:
        return [f"site.yaml okunamadı: {hata}"]
    hatalar: list[str] = _korunan_ayni(cikti, kok, korunan) + _sitemap_cozulur(cikti, alan)
    if not (cikti / ".nojekyll").is_file():
        hatalar.append(".nojekyll yok (O1: Pages Jekyll işlemesi kapatılmalı)")
    sayfalar = {p.relative_to(cikti).as_posix(): p.read_text(encoding="utf-8")
                for p in sorted(cikti.rglob("*.html")) if p.relative_to(cikti).as_posix() not in korunan}
    if not sayfalar:
        return hatalar + ["çıktıda HTML yok"]
    kimlikler = {ad: {o["id"] for _, o in _etiketler(h) if "id" in o} for ad, h in sayfalar.items()}
    alternatif: dict[str, dict[str, str]] = {}
    for ad, html in sayfalar.items():
        etiket = _etiketler(html)
        yer = f"{ad}:"
        if SATIR_ICI.search(html):
            hatalar.append(f"{yer} satır içi stil (Ş4)")
        dil = next((o.get("lang") for t, o in etiket if t == "html"), None)
        if dil != (beklenen := diller.yol_dili(ad)):
            hatalar.append(f"{yer} html lang {dil!r} (sayfanın dili {beklenen!r})")
        alt = {o.get("hreflang", ""): o.get("href", "") for t, o in etiket
               if t == "link" and o.get("rel") == "alternate"}
        if sorted(alt) != (kume := sorted([*diller.kodlar, "x-default"])) or len(alt) != sum(
                1 for t, o in etiket if t == "link" and o.get("rel") == "alternate"):
            hatalar.append(f"{yer} hreflang kümesi {sorted(alt)} (beklenen {', '.join(kume)})")
        alternatif[ad] = alt
        adlar = [t for t, _ in etiket]
        if adlar.count("h1") != 1:
            hatalar.append(f"{yer} h1 sayısı {adlar.count('h1')}")
        hatalar += [f"{yer} <{b}> sayısı {adlar.count(b)}" for b in BOLGELER if adlar.count(b) != 1]
        ilk = next((o for t, o in etiket if t in ODAKLANIR), {})
        if ilk.get("class") != "atla" or ilk.get("href") != "#icerik" or "icerik" not in kimlikler[ad]:
            hatalar.append(f"{yer} atlama bağlantısı ilk odak değil ya da #icerik yok")
        stiller = [o.get("href") for t, o in etiket if t == "link" and o.get("rel") == "stylesheet"]
        if stiller != ["/tema/stil.css"]:
            hatalar.append(f"{yer} stil bağları {stiller}")
        for url in _baglantilar(etiket):
            if (h := _kirik(cikti, ad, url, kimlikler, alan)) is not None:
                hatalar.append(f"{yer} kırık bağlantı {url!r} ({h})")
    hatalar += _karsilikli(alternatif, alan, diller)
    return hatalar + _w1_yok(cikti, kok)


def _kirik(cikti: Path, ad: str, url: str, kimlikler: dict[str, set[str]], alan: str) -> str | None:
    """İç bağlantı çözülmüyorsa neden; dış bağlantı ya da çözülürse None."""
    if not url.strip():
        return "boş"
    if url.startswith(alan):
        url = url[len(alan):] or "/"
    parca = urlsplit(url)
    if parca.scheme or parca.netloc:
        return None if parca.scheme in ("https", "mailto") else f"şema {parca.scheme!r}"
    if parca.path and not parca.path.startswith("/"):
        return "göreli yol (kök-mutlak beklenir)"
    hedef = ad if not parca.path else yol_dosyasi(cikti, parca.path).relative_to(cikti).as_posix()
    if parca.path and not (cikti / hedef).is_file():
        return "dosya yok"
    if parca.fragment and parca.fragment not in kimlikler.get(hedef, set()):
        return f"#{parca.fragment} kimliği yok"
    return None


def _karsilikli(alternatif: dict[str, dict[str, str]], alan: str, diller: Diller) -> list[str]:
    """``hreflang`` öbeği: her sayfanın dil hedefleri, o hedeflerde aynı öbeği göstermeli."""
    hatalar = []
    for ad, alt in sorted(alternatif.items()):
        kendi = _sayfa_yolu(ad)
        oz = {d: u.removeprefix(alan) for d, u in alt.items()}
        if kendi not in (oz.get(d) for d in diller.kodlar) and not _yonlendirme(ad, alternatif, alan, diller):
            hatalar.append(f"{ad}: hreflang öbeği sayfanın kendisini içermiyor")
        for dil in diller.kodlar:
            es = alternatif.get(yol_dosyasi(Path(), oz.get(dil, "")).as_posix())
            if es is not None and {d: u.removeprefix(alan) for d, u in es.items() if d != "x-default"} != {
                    d: u for d, u in oz.items() if d != "x-default"}:
                hatalar.append(f"{ad}: hreflang {dil} eşi karşılıklı değil ({oz.get(dil)})")
    return hatalar


def _yonlendirme(ad: str, alternatif: dict[str, dict[str, str]], alan: str, diller: Diller) -> bool:
    """Yönlendirme sayfası öbeği hedefinkini taşır (kendini değil); hedef öbekte kayıtlı mı."""
    hedef = alternatif[ad].get(diller.varsayilan, "").removeprefix(alan)
    return yol_dosyasi(Path(), hedef).as_posix() in alternatif and hedef != _sayfa_yolu(ad)


def _korunan_ayni(cikti: Path, kok: Path, korunan: list[str]) -> list[str]:
    """Korunan dosya çıktıda var ve kaynaktakiyle bayt bayt aynı."""
    hatalar = []
    for y in korunan:
        try:
            if (cikti / y).read_bytes() != (kok / y).read_bytes():
                hatalar.append(f"{y}: korunan dosya kaynaktan farklı (bayt eşitliği)")
        except FileNotFoundError:
            hatalar.append(f"{y}: korunan dosya çıktıda ya da kaynakta yok")
    return hatalar


def _sitemap_cozulur(cikti: Path, alan: str) -> list[str]:
    """``sitemap.xml`` her ``<loc>``'u bu alanda ve çıktıda bir dosya."""
    try:
        xml = (cikti / "sitemap.xml").read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    return [f"sitemap.xml: çözülmeyen loc {loc!r}" for loc in re.findall(r"<loc>(.*?)</loc>", xml)
            if not loc.startswith(alan + "/") or not yol_dosyasi(cikti, loc[len(alan):]).is_file()]


def _w1_yok(cikti: Path, kok: Path) -> list[str]:
    try:
        veri = yaml_oku((kok / "veri" / "yonlendirmeler.yaml").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []  # Karar 5: yönlendirme verisi isteğe bağlı
    except (OSError, SemaHatasi) as hata:
        return [f"veri/yonlendirmeler.yaml okunamadı: {hata}"]
    return [f"{y['kaynak_yol']}: durum {y.get('durum')} ama çıktıda üretilmiş (KR:306)"
            for y in veri.get("yonlendirmeler") or []
            if y.get("durum") in BEKLEYEN and yol_dosyasi(cikti, str(y["kaynak_yol"])).exists()]


def main(argv: list[str]) -> int:
    """Komut satırı girişi."""
    kok = Path(__file__).resolve().parent.parent
    cikti = Path(argv[1]) if len(argv) > 1 else kok / "_cikti"
    hatalar = denetle(cikti, Path(argv[2]) if len(argv) > 2 else kok)
    for hata in hatalar:
        print(f"HATA {hata}")
    print(f"çıktı denetimi: {len(hatalar)} hata")
    return 1 if hatalar else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
