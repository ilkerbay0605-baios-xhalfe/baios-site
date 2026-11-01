"""Bekçi mutantları: kopya ağaçta tek değişiklik → üret → denetçi KIRMIZI mı (km-074 motor-1).

Kullanım: ``python3 araclar/mutant_kos.py [ÇALIŞMA_DİZİNİ]`` — her mutant için ağaç (araclar, icerik, veri,
tema, site.yaml) ``ÇALIŞMA_DİZİNİ/<ad>/kok``'a kopyalanır (varsayılan: geçici dizin), tek dizgi değişikliği
uygulanır, ``uret.py`` koşar, sonra beklenen denetçi koşar. Durum: ÖLDÜ (denetçi rc≠0 ve beklenen iz
çıktıda) · YAŞADI (denetçi geçti — bekçi açığı) · ÇÖKTÜ (beklenmeyen üretim hatası) · UYGULANAMADI (eski
dizgi kaynakta tam 1 kez yok). Önce değişikliksiz taban koşulur; taban yeşil değilse sonuç geçersiz.
Asıl çalışma ağacına yazılmaz. Tüm mutantlar ÖLDÜ ise rc=0.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KOPYA = ("araclar", "icerik", "veri", "tema", "site.yaml")
DENETCI = {
    "cikti": ("araclar/cikti_denetle.py", "{cikti}", "{kok}"),
    "kontrast": ("araclar/kontrast.py", "{cikti}"),
    "icerik": ("araclar/icerik_dogrula.py", "{kok}"),
}


@dataclass(frozen=True)
class Mutant:
    """Tek mutasyon: ``dosya`` içinde ``eski`` → ``yeni``; ``denetci`` ``iz`` ile kırmızı olmalı.

    ``denetci == "uret"``: üretimin kendisi reddetmeli (rc≠0, ``iz`` çıktıda)."""

    ad: str
    dosya: str
    eski: str
    yeni: str
    denetci: str
    iz: str


MUTANTLAR: tuple[Mutant, ...] = (
    Mutant("hreflang-sil", "tema/temel.html",
           '<link rel="alternate" hreflang="en" href="https://{{alan_adi}}{{yol_en}}">\n', "", "cikti", "hreflang"),
    Mutant("nojekyll-sil", "araclar/uret.py", '        ekle(ISARET, "")\n', "", "cikti", ".nojekyll"),
    Mutant("w1-uret", "araclar/uret.py", '            if y.get("durum") in BEKLEYEN:\n'
           "                continue  # W1-bekler: karar gelene kadar ÜRETİLMEZ (KR:306)\n", "", "cikti", "KR:306"),
    Mutant("kirik-menu", "araclar/uret.py", '<li><a href="{escape(yol)}"', '<li><a href="{escape(yol)}x"',
           "cikti", "kırık bağlantı"),
    Mutant("kirik-icerik", "icerik/tr/404.md", "[Ana sayfaya dön](/)", "[Ana sayfaya dön](/yok/)",
           "cikti", "kırık bağlantı"),
    Mutant("s4-satir-ici", "araclar/uret.py", "<li class=\"kart\">", "<li class=\"kart\" style=\"x\">",
           "cikti", "Ş4"),
    Mutant("r1-kalitilan-renk", "tema/stil.css", ".kart p { color: var(--metin-ikincil); }",
           ".kart p { color: var(--uyari-uzeri); }", "kontrast", "KASKAD"),
    Mutant("r2-ata-zemin", "tema/stil.css", ".kart { background: var(--yuzey);",
           ".kart { background: var(--vurgu);", "kontrast", "KASKAD"),
    Mutant("r4-kenarlik", "tema/stil.css", ".istenecek { border: 2px dashed var(--cizgi);",
           ".istenecek { border: 2px dashed var(--yuzey);", "kontrast", "R4"),
    Mutant("g9-bos-kaynak", "veri/urunler.yaml", "    kaynak:\n      - KR:291 (ürün listesi)\n"
           "      - KR:298 S1 (v1 = kişisel asistan) + S3 b (kur-kullan paketi; satış sonra) + S5 a\n",
           '    kaynak: [""]\n', "uret", "kaynak öğeleri"),
)


def _kos(komut: list[str], cwd: Path) -> tuple[int, str]:
    sonuc = subprocess.run([sys.executable, *komut], cwd=cwd, capture_output=True, text=True, check=False)
    return sonuc.returncode, sonuc.stdout + sonuc.stderr


def _kopyala(hedef: Path) -> Path:
    kok = hedef / "kok"
    for ad in KOPYA:
        kaynak = KOK / ad
        if kaynak.is_dir():
            shutil.copytree(kaynak, kok / ad, ignore=shutil.ignore_patterns("__pycache__", "_cikti"))
        else:
            kok.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, kok / ad)
    return kok


def denetciler(kok: Path, cikti: Path, adlar: tuple[str, ...] = tuple(DENETCI)) -> dict[str, tuple[int, str]]:
    """Seçili denetçileri koşar: ad → (rc, çıktı)."""
    alan = {"kok": str(kok), "cikti": str(cikti)}
    return {ad: _kos([str(kok / DENETCI[ad][0]), *(a.format(**alan) for a in DENETCI[ad][1:])], kok)
            for ad in adlar}


def mutant_kos(m: Mutant | None, calisma: Path) -> tuple[str, str]:
    """Bir mutantı (None = taban) koşar; (durum, ayrıntı)."""
    kok = _kopyala(calisma / (m.ad if m else "taban"))
    if m is not None:
        dosya = kok / m.dosya
        metin = dosya.read_text(encoding="utf-8")
        if metin.count(m.eski) != 1:
            return "UYGULANAMADI", f"{m.dosya}: eski dizgi {metin.count(m.eski)} kez"
        dosya.write_text(metin.replace(m.eski, m.yeni), encoding="utf-8")
    cikti = kok / "_cikti"
    rc, cik = _kos([str(kok / "araclar/uret.py"), str(kok), str(cikti)], kok)
    if m is not None and m.denetci == "uret":
        return ("ÖLDÜ", f"uret rc={rc}") if rc and m.iz in cik else ("YAŞADI", f"uret rc={rc}")
    if rc:
        return "ÇÖKTÜ", cik.strip().splitlines()[-1] if cik.strip() else f"uret rc={rc}"
    sonuc = denetciler(kok, cikti, (m.denetci,) if m else tuple(DENETCI))
    if m is None:
        kirmizi = [f"{ad} rc={r}" for ad, (r, _) in sonuc.items() if r]
        return ("YEŞİL", "tüm denetçiler rc=0") if not kirmizi else ("KIRMIZI", ", ".join(kirmizi))
    rc, cik = sonuc[m.denetci]
    satir = next((s for s in cik.splitlines() if m.iz in s), "")
    return ("ÖLDÜ", satir.strip()[:120]) if rc and satir else ("YAŞADI", f"{m.denetci} rc={rc}")


def hepsi(calisma: Path) -> list[tuple[str, str, str]]:
    """Taban + tüm mutantlar: (ad, durum, ayrıntı) listesi."""
    return [("taban", *mutant_kos(None, calisma))] + [(m.ad, *mutant_kos(m, calisma)) for m in MUTANTLAR]


def main(argv: list[str]) -> int:
    """Komut satırı girişi: Markdown tablo basar."""
    with tempfile.TemporaryDirectory(prefix="km074_mutant_") as gecici:
        calisma = Path(argv[1]) if len(argv) > 1 else Path(gecici)
        if (calisma / "taban").exists():
            print(f"HATA {calisma}: önceki koşu var; boş dizin verin")
            return 2
        sonuc = hepsi(calisma)
    print("| Mutant | Durum | Ayrıntı |\n|---|---|---|")
    print("\n".join(f"| {a} | {d} | {x.replace('|', '/')} |" for a, d, x in sonuc))
    taban_yesil = sonuc[0][1] == "YEŞİL"
    return 0 if taban_yesil and all(d == "ÖLDÜ" for _, d, _ in sonuc[1:]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
