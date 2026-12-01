"""baios.dev Markdown alt kümesi → HTML (km-074 motor-1; stdlib, ``uret.py``'nin parçası).

Desteklenen blok: ``##``–``####`` başlık (``#`` RED: sayfanın tek ``<h1>``'i ön bilgideki ``baslik``; sonda
``{#kimlik}`` açık çapa verir, diller arası sabit çapa için) ·
paragraf (ardışık satırlar) · ``- `` liste (2+ boşluk girintili devam satırı) · ``|`` tablo (1. satır
başlık, 2. satır ayraç) · tek satır ``<!-- … -->`` yorumu (``yorum_kanca`` HTML döndürürse o yazılır,
yoksa atılır). Satır içi: ``[metin](url)`` · ``**kalın**`` · ```kod```. Ham HTML desteklenmez: metin
kaçışlanır (satır içi stil ya da betik içerikten çıktıya sızamaz).
"""
from __future__ import annotations

import re
from collections.abc import Callable
from html import escape

_BASLIK = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_CAPA = re.compile(r"^(.*?)\s*\{#([a-z0-9][a-z0-9-]*)\}$")
_YORUM = re.compile(r"^<!--(.*?)-->$")
_SATIR_ICI = re.compile(r"`([^`]+)`|\[([^\]]+)\]\(([^)\s]+)\)|\*\*(.+?)\*\*", re.S)
_AYRAC = re.compile(r"^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?$")
_TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
YorumKanca = Callable[[str], "str | None"]


class MdHatasi(ValueError):
    """Desteklenen Markdown alt kümesine uymayan girdi."""


def kimlik_uret(metin: str, kullanilan: set[str]) -> str:
    """Başlık metninden ASCII ``id`` üretir; sayfa içinde tekil (çakışmada ``-2``, ``-3`` …)."""
    taban = re.sub(r"[^a-z0-9]+", "-", metin.translate(_TR).lower()).strip("-") or "bolum"
    aday, n = taban, 2
    while aday in kullanilan:
        aday, n = f"{taban}-{n}", n + 1
    kullanilan.add(aday)
    return aday


def satir_ici(metin: str) -> str:
    """Satır içi alt küme: kod, bağlantı, kalın; kalan metin kaçışlanır."""
    parca: list[str] = []
    i = 0
    for m in _SATIR_ICI.finditer(metin):
        parca.append(escape(metin[i:m.start()], quote=False))
        kod, bag_metin, url, kalin = m.groups()
        if kod is not None:
            parca.append(f"<code>{escape(kod, quote=False)}</code>")
        elif url is not None:
            parca.append(f'<a href="{escape(url)}">{satir_ici(bag_metin)}</a>')
        else:
            parca.append(f"<strong>{satir_ici(kalin)}</strong>")
        i = m.end()
    parca.append(escape(metin[i:], quote=False))
    return "".join(parca)


def _blok_basi(satir: str) -> bool:
    s = satir.strip()
    return bool(_BASLIK.match(s) or s.startswith(("- ", "|")) or _YORUM.match(s))


def _tablo(satirlar: list[str]) -> str:
    def hucre(s: str) -> list[str]:
        return [h.strip() for h in s.strip().strip("|").split("|")]
    if len(satirlar) < 2 or not _AYRAC.match(satirlar[1].strip()):
        raise MdHatasi(f"tablo ayraç satırı yok: {satirlar[0]!r}")
    bas = "".join(f'<th scope="col">{satir_ici(h)}</th>' for h in hucre(satirlar[0]))
    govde = "\n".join("<tr>" + "".join(f"<td>{satir_ici(h)}</td>" for h in hucre(s)) + "</tr>"
                      for s in satirlar[2:])
    return f"<table>\n<thead><tr>{bas}</tr></thead>\n<tbody>\n{govde}\n</tbody>\n</table>"


def _paragraf(metin: str) -> str:
    ic = satir_ici(metin)
    if re.fullmatch(r'<a href="[^"]*">[^<]*</a>', ic):  # tek başına bağlantı → ≥24px hedef (M3)
        ic = ic.replace("<a ", '<a class="blok" ', 1)
    return f"<p>{ic}</p>"


def cevir(metin: str, yorum_kanca: YorumKanca | None = None, bolumle: bool = False,
          kullanilan: set[str] | None = None) -> str:
    """Markdown alt kümesini HTML'e çevirir.

    ``bolumle``: her ``##`` bir ``<section aria-labelledby>`` açar (ana sayfa düzeni).
    ``kullanilan``: sayfada önceden alınmış ``id``'ler (çakışma önlenir).
    """
    kullanilan = set() if kullanilan is None else kullanilan
    satirlar = metin.splitlines()
    cikti: list[str] = []
    bolum_acik = False
    i = 0
    while i < len(satirlar):
        s = satirlar[i].strip()
        if not s:
            i += 1
            continue
        if m := _YORUM.match(s):
            html = yorum_kanca(m.group(1).strip()) if yorum_kanca else None
            if html:
                cikti.append(html)
            i += 1
        elif m := _BASLIK.match(s):
            seviye = len(m.group(1))
            if not 2 <= seviye <= 4:
                raise MdHatasi(f"başlık seviyesi {seviye} desteklenmez (h1 ön bilgiden): {s!r}")
            metin_b = m.group(2)
            if capa := _CAPA.match(metin_b):
                metin_b, kimlik = capa.group(1), capa.group(2)
                if kimlik in kullanilan:
                    raise MdHatasi(f"çapa sayfada zaten var: #{kimlik}")
                kullanilan.add(kimlik)
            else:
                kimlik = kimlik_uret(metin_b, kullanilan)
            if bolumle and seviye == 2:
                cikti.append("</section>" if bolum_acik else "")
                cikti.append(f'<section aria-labelledby="{kimlik}">')
                bolum_acik = True
            cikti.append(f'<h{seviye} id="{kimlik}">{satir_ici(metin_b)}</h{seviye}>')
            i += 1
        elif s.startswith("|"):
            j = i
            while j < len(satirlar) and satirlar[j].strip().startswith("|"):
                j += 1
            cikti.append(_tablo([x.strip() for x in satirlar[i:j]]))
            i = j
        elif s.startswith("- "):
            ogeler: list[str] = []
            while i < len(satirlar) and (satirlar[i].startswith("- ") or (
                    ogeler and satirlar[i].startswith("  ") and satirlar[i].strip())):
                if satirlar[i].startswith("- "):
                    ogeler.append(satirlar[i][2:].strip())
                elif satirlar[i].strip().startswith("- "):
                    raise MdHatasi(f"iç içe liste desteklenmez: {satirlar[i]!r}")
                else:
                    ogeler[-1] += "\n" + satirlar[i].strip()
                i += 1
            cikti.append("<ul>\n" + "\n".join(f"<li>{satir_ici(o)}</li>" for o in ogeler) + "\n</ul>")
        else:
            j = i + 1
            while j < len(satirlar) and satirlar[j].strip() and not _blok_basi(satirlar[j]):
                j += 1
            cikti.append(_paragraf("\n".join(x.strip() for x in satirlar[i:j])))
            i = j
    if bolum_acik:
        cikti.append("</section>")
    return "\n".join(c for c in cikti if c)
