"""tema/stil.css belirteçlerinden metin/zemin kontrast tablosu (km-074 iskelet-1; E1, WCAG 2.2 AA).

Kullanım: ``python3 araclar/kontrast.py [stil.css]`` — Markdown tablo basar; eşik altı çift varsa rc=1.
Renk DEĞERLERİ ``:root`` içindeki ``--ad: #rrggbb`` belirteçlerinden okunur. Çift listesi (CIFTLER)
elle yazılır; KULLANIM ise CSS'ten okunup listeye bağlanır (``kullanim_hatalari``): her ``color:
var(--X)`` bir ``metin`` çiftinde ön plan, her düz ``background(-color): var(--Y)`` bir çiftte zemin,
aynı kuraldaki color+background bir ``metin`` çifti; DEKORATIF belirteç yalnız gradyan/
``background-image`` içinde geçer; her kenarlık/outline rengi (``--cerceve`` gibi takma belirteç açılır)
bir ``arayuz`` çiftinde ön plan (R4). Eşlenmemiş kullanım ya da eşik altı çift → rc=1.
DİZİN verilirse (``python3 araclar/kontrast.py _cikti``): ``DİZİN/tema/stil.css`` tablosu + ``kaskad``
ile çıktı HTML'inde kalıtılan renk / gerçek ata zemini denetimi (R1/R2; ``araclar/kaskad.py``).
Eşikler: metin 4.5:1 · büyük metin 3:1 · arayüz bileşeni/odak (1.4.11) 3:1.
İki tema (km-074 site dönüşü): ilk ``:root`` koyu temadır; ``@media (prefers-color-scheme: light) { :root { … } }``
açık tema bloğu YALNIZ renk belirteçlerini yeniden tanımlar (küme koyu temayla aynı olmalı, ``temalar``). Tablo,
kullanım eşlemesi ve kaskad her tema için ayrı koşar. Kaskad yalnız ``/tema/stil.css`` bağlayan HTML'e uygulanır
(korunan eski sayfalar kendi stilini taşır, bayt bayt korunur; ``cikti_denetle``).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ESIK = {"metin": 4.5, "buyuk": 3.0, "arayuz": 3.0}
DEKORATIF = {"isik-1", "isik-2"}  # yalnız gradyanda; üstünde metin yok (aria-hidden)

# (ön plan, zemin, tür, kullanım) — color/background kullanımının bu listeye düştüğünü
# kullanim_hatalari() stil.css'ten okuyarak denetler; kenarlık/outline eşlemesi elle.
CIFTLER: tuple[tuple[str, str, str, str], ...] = (
    ("metin", "zemin", "metin", "gövde, başlık, bağlantı üstüne gelme, marka"),
    ("metin", "yuzey", "metin", "kod, tablo, form etiketleri ve durum iletisi"),
    ("metin-ikincil", "zemin", "metin", "menü, dil seçici, altbilgi, açıklama satırı"),
    ("metin-ikincil", "yuzey", "metin", "KVKK satırı (form), istenecek yer tutucusu"),
    ("vurgu", "zemin", "metin", "bağlantı; düğme üstüne gelme"),
    ("vurgu", "yuzey", "metin", "form/yer tutucu içi bağlantı"),
    ("vurgu-uzeri", "vurgu", "metin", "düğme, atlama bağlantısı (vurgu zemin)"),
    ("uyari-uzeri", "uyari", "metin", "İSTENECEK etiketi"),
    ("vurgu", "zemin", "arayuz", "odak halkası"),
    ("vurgu", "yuzey", "arayuz", "odak halkası (form içi)"),
    ("cizgi", "zemin", "arayuz", "kabuk çizgisi, görsel yer tutucusu kesik çizgisi"),
    ("cizgi", "yuzey", "arayuz", "tablo çizgisi, form alanı kenarlığı"),
)
# Yalnız karşılaştırma için (karar dışı): analizdeki sorunlu çiftler — geçme/kalma rc'yi etkilemez.
ESKI: tuple[tuple[str, str, str], ...] = (
    ("#5b6473", "#070b12", "eski altbilgi (style.css)"),
    ("#8b94a7", "#070b12", "eski menü (style.css)"),
    ("#ffffff", "#00ff66", "T2 yeşil düğme üstü beyaz"),
)
_BELIRTEC = re.compile(r"--([\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\b")
_KURAL = re.compile(r"([^{}]+)\{([^{}]*)\}")
_VAR = re.compile(r"var\(--([\w-]+)\)")
_GRADYAN = re.compile(r"[\w-]*gradient\(")
_HAM_RENK = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(")
_ZEMIN_OZ = ("background", "background-color")
_ACIK = re.compile(r"@media\s*\(\s*prefers-color-scheme\s*:\s*light\s*\)\s*\{\s*:root\s*\{([^{}]*)\}\s*\}", re.S)
STIL_BAG = 'href="/tema/stil.css"'
_KENAR_OZ = re.compile(r"^(border(-(top|right|bottom|left))?(-color)?|outline(-color)?)$")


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


def temalar(css: str) -> dict[str, str]:
    """Tema adı → o temanın belirteçleri ilk ``:root``'a yazılmış CSS (``koyu`` hep; ``acik`` blok varsa)."""
    sonuc = {"koyu": css}
    m = _ACIK.search(css)
    if m is None:
        return sonuc
    koyu, acik = belirtecler(css), {a: d.lower() for a, d in _BELIRTEC.findall(m.group(1))}
    if set(acik) != set(koyu):
        raise ValueError(f"açık tema belirteç kümesi farklı: eksik {sorted(set(koyu) - set(acik))}, "
                         f"fazla {sorted(set(acik) - set(koyu))}")
    kok = re.search(r":root\s*\{(.*?)\}", css, re.S)
    assert kok is not None  # belirtecler() :root'u buldu
    yeni = _BELIRTEC.sub(lambda b: f"--{b.group(1)}: {acik[b.group(1)]}", kok.group(1))
    sonuc["acik"] = css[:kok.start(1)] + yeni + css[kok.end(1):]
    return sonuc


def _takmalar(css: str) -> dict[str, str]:
    """``:root`` içindeki renk dışı belirteçler (``--cerceve: 2px solid var(--cizgi)``) → ham değer."""
    kok = re.search(r":root\s*\{(.*?)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S), re.S)
    renk = belirtecler(css)
    return {a: d.strip() for a, d in re.findall(r"--([\w-]+)\s*:\s*([^;]+);", kok.group(1) if kok else "")
            if a not in renk}


def _gradyan_ayir(deger: str) -> tuple[str, str]:
    """Bildirim değerini (gradyan dışı, gradyan içi) metne ayırır; parantezler dengeli izlenir."""
    dis, ic, i = [], [], 0
    while (m := _GRADYAN.search(deger, i)) is not None:
        dis.append(deger[i:m.start()])
        derinlik, j = 0, m.end() - 1
        while j < len(deger):
            derinlik += {"(": 1, ")": -1}.get(deger[j], 0)
            if derinlik == 0:
                break
            j += 1
        ic.append(deger[m.start():j + 1])
        i = j + 1
    dis.append(deger[i:])
    return "".join(dis), "".join(ic)


def kullanimlar(css: str) -> list[tuple[str, str, str, str]]:
    """``:root`` dışı her bildirim: (seçici, özellik, gradyan dışı değer, gradyan içi değer)."""
    govde = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    sonuc = []
    for secici, bildirimler in _KURAL.findall(govde):
        secici = " ".join(secici.split())
        if secici == ":root":
            continue
        for bildirim in bildirimler.split(";"):
            ozellik, _, deger = bildirim.partition(":")
            ozellik = ozellik.strip().lower()
            if not ozellik or ozellik.startswith("--"):
                continue
            dis, ic = ("", deger) if ozellik == "background-image" else _gradyan_ayir(deger)
            sonuc.append((secici, ozellik, dis.strip(), ic))
    return sonuc


def kullanim_hatalari(css: str) -> list[str]:
    """CSS'teki renk kullanımı CIFTLER/DEKORATIF'e eşlenmiyorsa hata satırları (boş = eşlendi)."""
    on_metin = {on for on, _, tur, _ in CIFTLER if tur == "metin"}
    zeminler = {zemin for _, zemin, _, _ in CIFTLER}
    metin_ciftleri = {(on, zemin) for on, zemin, tur, _ in CIFTLER if tur == "metin"}
    on_arayuz = {on for on, _, tur, _ in CIFTLER if tur == "arayuz"}
    takma = _takmalar(css)
    hatalar: list[str] = []
    kural_renk: dict[str, dict[str, str]] = {}
    for secici, ozellik, dis, ic in kullanimlar(css):
        yer = f"{secici} {{ {ozellik} }}"
        dis_var = _VAR.findall(dis)
        hatalar += [f"{yer}: DEKORATIF --{b} gradyan dışında" for b in dis_var if b in DEKORATIF]
        hatalar += [f"{yer}: gradyanda çiftsiz/dekoratif olmayan --{b}" for b in _VAR.findall(ic)
                    if b not in DEKORATIF | zeminler]
        if ozellik == "color":
            if not (dis_var and dis == f"var(--{dis_var[0]})") and dis.lower() not in ("inherit", "currentcolor"):
                hatalar.append(f"{yer}: renk tek belirteç değil: {dis!r}")
            hatalar += [f"{yer}: --{b} hiçbir metin çiftinde ön plan değil" for b in dis_var if b not in on_metin]
            if dis_var:
                kural_renk.setdefault(secici, {})["on"] = dis_var[-1]
        elif ozellik in _ZEMIN_OZ or ozellik == "background-image":
            if _HAM_RENK.search(dis):
                hatalar.append(f"{yer}: belirteç dışı renk: {dis!r}")
            hatalar += [f"{yer}: --{b} hiçbir çiftte zemin değil" for b in dis_var
                        if b not in zeminler and b not in DEKORATIF]
            if dis_var:
                kural_renk.setdefault(secici, {})["zemin"] = dis_var[-1]
        elif _KENAR_OZ.match(ozellik):
            acik = _VAR.sub(lambda m: takma.get(m.group(1), m.group(0)), dis)  # --cerceve → 2px solid var(--cizgi)
            if _HAM_RENK.search(acik):
                hatalar.append(f"{yer}: belirteç dışı kenarlık rengi: {acik!r}")
            hatalar += [f"{yer}: --{b} hiçbir arayüz çiftinde ön plan değil (R4)" for b in _VAR.findall(acik)
                        if b not in on_arayuz]
    for secici, r in kural_renk.items():
        if "on" in r and "zemin" in r and (r["on"], r["zemin"]) not in metin_ciftleri:
            hatalar.append(f"{secici}: aynı kuralda --{r['on']} / --{r['zemin']} metin çifti yok")
    return hatalar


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
    """Komut satırı girişi: ``[stil.css | çıktı dizini]``."""
    yol = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent / "tema" / "stil.css"
    dizin = yol if yol.is_dir() else None
    ham = ((dizin / "tema" / "stil.css") if dizin else yol).read_text(encoding="utf-8")
    try:
        temalar_ = temalar(ham)
    except ValueError as hata:
        print(f"KULLANIM HATASI {hata}")
        return 1
    satirlar: list[str] = []
    hepsi, hatalar = True, kullanim_hatalari(ham)
    belgeler: dict[str, str] = {}
    if dizin is not None:
        belgeler = {p.relative_to(dizin).as_posix(): h for p in sorted(dizin.rglob("*.html"))
                    if STIL_BAG in (h := p.read_text(encoding="utf-8"))}
        if not belgeler:
            hatalar.append(f"{dizin}: denetlenecek HTML yok")
    for ad, css in temalar_.items():
        t_satir, t_hepsi = tablo(css)
        satirlar += [f"\n## Tema: {ad}\n", *t_satir]
        hepsi &= t_hepsi
        if belgeler:
            from kaskad import KaskadHatasi, kaskad_hatalari  # döngüsel içe aktarım: kaskad kontrast'ı kullanır
            try:
                hatalar += [f"KASKAD [{ad}] {h}" for h in kaskad_hatalari(css, belgeler)]
            except KaskadHatasi as hata:
                hatalar.append(f"KASKAD [{ad}] {hata}")
    print("\n".join(satirlar + [f"KULLANIM HATASI {h}" for h in hatalar]))
    print(f"\nSonuç: {'tüm çiftler eşikte ya da üstünde' if hepsi else 'EŞİK ALTI ÇİFT VAR'}"
          f" · eşlenmemiş kullanım: {len(hatalar)}")
    return 0 if hepsi and not hatalar else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
