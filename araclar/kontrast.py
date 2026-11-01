"""tema/stil.css belirteçlerinden metin/zemin kontrast tablosu (km-074 iskelet-1; E1, WCAG 2.2 AA).

Kullanım: ``python3 araclar/kontrast.py [stil.css]`` — Markdown tablo basar; eşik altı çift varsa rc=1.
Renkler ``:root`` içindeki ``--ad: #rrggbb`` belirteçlerinden okunur (tablo CSS'ten kayamaz).
Eşikler: metin 4.5:1 · büyük metin 3:1 · arayüz bileşeni/odak (1.4.11) 3:1.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ESIK = {"metin": 4.5, "buyuk": 3.0, "arayuz": 3.0}
DEKORATIF = {"cekirdek-1", "cekirdek-2"}  # üstünde metin yok (aria-hidden)

# (ön plan, zemin, tür, kullanım) — stil.css'teki her renkli kural buradaki bir çifte düşer.
CIFTLER: tuple[tuple[str, str, str, str], ...] = (
    ("metin", "zemin", "metin", "gövde, başlık, bağlantı üstüne gelme, marka"),
    ("metin", "yuzey", "metin", "kod, tablo başlığı/hücresi"),
    ("metin-ikincil", "zemin", "metin", "menü, dil seçici, altbilgi"),
    ("metin-ikincil", "yuzey", "metin", "kart metni, istenecek yer tutucusu"),
    ("vurgu", "zemin", "metin", "bağlantı; düğme üstüne gelme"),
    ("vurgu", "yuzey", "metin", "kart/yer tutucu içi bağlantı"),
    ("vurgu-uzeri", "vurgu", "metin", "düğme, atlama bağlantısı (yeşil zemin)"),
    ("uyari-uzeri", "uyari", "metin", "İSTENECEK etiketi"),
    ("vurgu", "zemin", "arayuz", "odak halkası"),
    ("vurgu", "yuzey", "arayuz", "odak halkası (kart içi)"),
    ("cizgi", "zemin", "arayuz", "kabuk çizgisi, yer tutucu kesik çizgisi"),
    ("cizgi", "yuzey", "arayuz", "tablo/kart çizgisi"),
)
# Yalnız karşılaştırma için (karar dışı): analizdeki sorunlu çiftler — geçme/kalma rc'yi etkilemez.
ESKI: tuple[tuple[str, str, str], ...] = (
    ("#5b6473", "#070b12", "eski altbilgi (style.css)"),
    ("#8b94a7", "#070b12", "eski menü (style.css)"),
    ("#ffffff", "#00ff66", "T2 yeşil düğme üstü beyaz"),
)
_BELIRTEC = re.compile(r"--([\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\b")


def _kanal(c: float) -> float:
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def parlaklik(hex_renk: str) -> float:
    """WCAG bağıl parlaklık (#rrggbb)."""
    h = hex_renk.lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError(f"#rrggbb bekleniyordu: {hex_renk!r}")
    r, g, b = (_kanal(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def oran(on: str, zemin: str) -> float:
    """Kontrast oranı (büyük/küçük parlaklık + 0.05 oranı)."""
    a, b = sorted((parlaklik(on), parlaklik(zemin)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def belirtecler(css: str) -> dict[str, str]:
    """``:root { … }`` bloğundaki renk belirteçleri."""
    m = re.search(r":root\s*\{(.*?)\}", css, re.S)
    if not m:
        raise ValueError(":root bloğu yok")
    return {ad: deger.lower() for ad, deger in _BELIRTEC.findall(m.group(1))}


def tablo(css: str) -> tuple[list[str], bool]:
    """Markdown tablo satırları ve tüm çiftlerin eşiği geçip geçmediği."""
    renk = belirtecler(css)
    satirlar = ["| Ön plan | Zemin | Tür | Oran | Eşik | Sonuç | Kullanım |", "|---|---|---|---|---|---|---|"]
    hepsi = True
    for on, zemin, tur, kullanim in CIFTLER:
        o = oran(renk[on], renk[zemin])
        gecti = o >= ESIK[tur]
        hepsi &= gecti
        satirlar.append(f"| `{on}` {renk[on]} | `{zemin}` {renk[zemin]} | {tur} | {o:.2f} | "
                        f"{ESIK[tur]} | {'✓' if gecti else '✗'} | {kullanim} |")
    for on, zemin, kullanim in ESKI:
        satirlar.append(f"| {on} | {zemin} | (eski) | {oran(on, zemin):.2f} | 4.5 | "
                        f"{'✓' if oran(on, zemin) >= 4.5 else '✗'} | {kullanim} — karşılaştırma |")
    return satirlar, hepsi


def main(argv: list[str]) -> int:
    """Komut satırı girişi."""
    yol = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent / "tema" / "stil.css"
    satirlar, hepsi = tablo(yol.read_text(encoding="utf-8"))
    print("\n".join(satirlar))
    print(f"\nSonuç: {'tüm çiftler eşikte ya da üstünde' if hepsi else 'EŞİK ALTI ÇİFT VAR'}")
    return 0 if hepsi else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
