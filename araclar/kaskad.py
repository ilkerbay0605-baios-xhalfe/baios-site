"""Üretilen HTML'de kalıtılan renk + gerçek ata zemini ile kontrast (km-074 motor-1; R1/R2/R4).

``kontrast.kullanim_hatalari`` CSS'i kural kural okur: ``.kart p`` rengini ``.kart`` zeminine bağlamaz (R1),
``.kart`` zemini değişince içindeki kalıtılan metni görmez (R2). Burada ``tema/stil.css`` kuralları çıktı
HTML ağacına uygulanır (mini kaskad): ``color`` kalıtılır, zemin = öğenin ya da en yakın zeminli atasının
zemini. Ölçüt: her metin düğümü ≥4.5:1 (büyük metin 3:1 istisnası kullanılmaz, daha sıkı); her kenarlık/
outline dış (ata) zemine ≥3:1 (1.4.11, R4).
Seçici alt kümesi: bileşik = [etiket|*] + ``.sınıf`` + ``[öz]``/``[öz="d"]`` + ``:hover``/``:focus``/
``:focus-visible``; birleştirici yalnız boşluk (soy). Başka biçim → hata (sessiz atlama yok). ``::before``/
``::after`` renk taşıyorsa hata. Durum (``:hover`` vb.) yalnız o öğeye uygulanır; ``@media`` koşulları yok
sayılır (kural koşulsuz). Renk değeri yalnız ``:root`` belirteci (``kontrast.belirtecler``).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

from kontrast import _KURAL, _VAR, _gradyan_ayir, _takmalar, belirtecler, oran

ESIK_METIN, ESIK_ARAYUZ = 4.5, 3.0
KENAR = ("border", "border-top", "border-right", "border-bottom", "border-left", "border-color",
         "outline", "outline-color")
_ILGILI = ("color", "background", "background-color", *KENAR)
DURUMLAR = {"hover", "focus", "focus-visible"}
BOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
GIZLI = {"head", "title", "script", "style"}
_PARCA = re.compile(r'\.[\w-]+|\[[\w-]+(?:="[^"]*")?\]|::?[\w-]+|[a-z][a-z0-9]*|\*')
KALIT = "kalıt"


class KaskadHatasi(ValueError):
    """Desteklenmeyen seçici ya da belirteç dışı renk."""


@dataclass(frozen=True)
class Bilesik:
    """Tek bileşik seçici (``a.blok:hover``)."""

    etiket: str | None
    siniflar: frozenset[str]
    oznitelik: tuple[tuple[str, str | None], ...]
    durum: frozenset[str]


@dataclass
class Dugum:
    """HTML öğesi (yalnız kaskad için gereken alanlar)."""

    etiket: str
    oz: dict[str, str]
    ebeveyn: Dugum | None
    cocuklar: list[Dugum] = field(default_factory=list)
    metin: str = ""


def _bilesik(metin: str) -> Bilesik:
    parcalar = _PARCA.findall(metin)
    if "".join(parcalar) != metin:
        raise KaskadHatasi(f"desteklenmeyen seçici: {metin!r}")
    etiket, siniflar, oznitelik, durum = None, set(), [], set()
    for p in parcalar:
        if p.startswith("."):
            siniflar.add(p[1:])
        elif p.startswith("["):
            ad, _, deger = p[1:-1].partition("=")
            oznitelik.append((ad, deger.strip('"') if deger else None))
        elif p.startswith(":"):
            if p[1:] not in DURUMLAR:
                raise KaskadHatasi(f"desteklenmeyen sözde sınıf: {metin!r}")
            durum.add(p[1:])
        else:
            etiket = None if p == "*" else p
    return Bilesik(etiket, frozenset(siniflar), tuple(oznitelik), frozenset(durum))


def kurallar(css: str) -> list[tuple[tuple[Bilesik, ...], tuple[int, int, int], dict[str, str]]]:
    """Renk/zemin/kenarlık taşıyan kurallar: (bileşikler, (özgüllük, sıra), bildirimler)."""
    govde = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    sonuc = []
    for sira, (grup, metin) in enumerate(_KURAL.findall(govde)):
        grup = " ".join(grup.split())
        bildirim = {o.strip().lower(): d.strip() for o, _, d in (b.partition(":") for b in metin.split(";"))
                    if o.strip().lower() in _ILGILI}
        if grup == ":root" or not bildirim:
            continue
        for secici in (s.strip() for s in grup.split(",")):
            if "::" in secici:
                raise KaskadHatasi(f"sözde öğe renk kuralı denetlenemez: {secici!r}")
            b = tuple(_bilesik(p) for p in secici.split())
            ozg = sum(len(x.siniflar) + len(x.oznitelik) + len(x.durum) for x in b)
            sonuc.append((b, (ozg, sum(x.etiket is not None for x in b), sira), bildirim))
    return sonuc


class _Agac(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.kok = Dugum("#belge", {}, None)
        self.yigin = [self.kok]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = Dugum(tag, {k: v or "" for k, v in attrs}, self.yigin[-1])
        self.yigin[-1].cocuklar.append(d)
        if tag not in BOS:
            self.yigin.append(d)

    def handle_endtag(self, tag: str) -> None:
        if any(d.etiket == tag for d in self.yigin[1:]):
            while self.yigin.pop().etiket != tag:
                pass

    def handle_data(self, data: str) -> None:
        ust = self.yigin[-1]
        if data.strip() and not any(d.etiket in GIZLI for d in self.yigin):
            ust.metin = ust.metin or " ".join(data.split())[:40]


def _eslesir(b: Bilesik, d: Dugum, durum: dict[int, frozenset[str]]) -> bool:
    return ((b.etiket is None or b.etiket == d.etiket) and b.siniflar <= set(d.oz.get("class", "").split())
            and all(a in d.oz and (v is None or d.oz[a] == v) for a, v in b.oznitelik)
            and b.durum <= durum.get(id(d), frozenset()))


def _secici(bilesikler: tuple[Bilesik, ...], d: Dugum, durum: dict[int, frozenset[str]]) -> bool:
    if not _eslesir(bilesikler[-1], d, durum):
        return False
    ata = d.ebeveyn
    for b in reversed(bilesikler[:-1]):
        while ata is not None and not _eslesir(b, ata, durum):
            ata = ata.ebeveyn
        if ata is None:
            return False
        ata = ata.ebeveyn
    return True


class Kaskad:
    """Bir CSS'in kurallarını HTML belgelerine uygular, kontrast hatalarını toplar."""

    def __init__(self, css: str) -> None:
        self.renk = belirtecler(css)
        self.kurallar = kurallar(css)
        self.takma = _takmalar(css)
        self.hatalar: set[str] = set()

    def _deger(self, ham: str, tur: str) -> str | None:
        """``var(--x)`` → #rrggbb; ``KALIT`` (inherit) ya da None (saydam/yok)."""
        for _ in range(5):  # takma belirteç (--cerceve: 2px solid var(--cizgi)) açılır
            ham = _VAR.sub(lambda m: self.takma.get(m.group(1), m.group(0)), ham)
        dis = _gradyan_ayir(ham)[0] if tur == "zemin" else ham
        adlar = [a for a in _VAR.findall(dis) if a in self.renk]
        if adlar:
            return self.renk[adlar[-1]]
        if dis.strip().lower() in ("inherit", "currentcolor"):
            return KALIT
        if re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", dis):
            raise KaskadHatasi(f"belirteç dışı renk: {ham!r}")
        return None

    def _bildirim(self, d: Dugum, durum: dict[int, frozenset[str]]) -> dict[str, str]:
        son: dict[str, str] = {}
        for b, _, bildirim in sorted((k for k in self.kurallar if _secici(k[0], d, durum)), key=lambda k: k[1]):
            for oz, deger in bildirim.items():
                son["zemin" if oz.startswith("background") else oz] = deger
        return son

    def gez(self, d: Dugum, renk: str | None, zemin: str | None, durum: dict[int, frozenset[str]],
            yer: str, taban: dict[int, tuple[str | None, str | None]] | None = None) -> None:
        """Alt ağacı hesaplar; ``taban`` verilirse her öğenin (ata rengi, ata zemini) kaydedilir."""
        if taban is not None:
            taban[id(d)] = (renk, zemin)
        b = self._bildirim(d, durum) if d.etiket != "#belge" else {}
        on = self._deger(b["color"], "renk") if "color" in b else KALIT
        kendi_renk = renk if on in (KALIT, None) else on
        kendi_zemin = (self._deger(b["zemin"], "zemin") if "zemin" in b else None) or zemin
        etiket = f"<{d.etiket} class={d.oz.get('class', '')!r}>{yer}"
        if d.metin:
            if kendi_renk is None or kendi_zemin is None:
                self.hatalar.add(f"{etiket}: renk/zemin belirsiz ({d.metin!r})")
            elif (o := oran(kendi_renk, kendi_zemin)) < ESIK_METIN:
                self.hatalar.add(f"{etiket}: metin {kendi_renk}/{kendi_zemin} = {o:.2f} < {ESIK_METIN} ({d.metin!r})")
        for oz in KENAR:
            kenar = self._deger(b[oz], "kenar") if oz in b else None
            if kenar not in (None, KALIT) and zemin and (o := oran(kenar, zemin)) < ESIK_ARAYUZ:
                self.hatalar.add(f"{etiket}: {oz} {kenar}/dış zemin {zemin} = {o:.2f} < {ESIK_ARAYUZ}")
        for c in d.cocuklar:
            self.gez(c, kendi_renk, kendi_zemin, durum, yer, taban)

    def belge(self, ad: str, html: str) -> None:
        """Belgeyi taban durumda, sonra her :hover/odak adayı için yeniden hesaplar."""
        agac = _Agac()
        agac.feed(html)
        taban: dict[int, tuple[str | None, str | None]] = {}
        self.gez(agac.kok, None, None, {}, f" [{ad}]", taban)
        yigin = list(agac.kok.cocuklar)
        while yigin:
            d = yigin.pop()
            yigin.extend(d.cocuklar)
            odak = d.etiket in ("a", "button", "input", "select", "textarea") or "tabindex" in d.oz
            for durum in ({"hover"}, {"focus", "focus-visible"} if odak else set()):
                if durum:
                    renk, zemin = taban[id(d)]
                    self.gez(d, renk, zemin, {id(d): frozenset(durum)}, f":{'+'.join(sorted(durum))} [{ad}]")


def kaskad_hatalari(css: str, belgeler: dict[str, str]) -> list[str]:
    """Tüm belgeler için sıralı hata listesi (boş = geçti)."""
    k = Kaskad(css)
    for ad in sorted(belgeler):
        k.belge(ad, belgeler[ad])
    return sorted(k.hatalar)
