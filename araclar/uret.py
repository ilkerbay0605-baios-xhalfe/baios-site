"""baios.dev statik site üreticisi (km-074 motor-1; KARARLAR "CMS-1 a1"). YAYINLAMAZ: yalnız yerel ``_cikti/``.

Kaynak: baios ``scripts/build_site.py`` @ 50bb8125 (KM ``aynalar/baios``; ``git log -1 --format=%h --
scripts/build_site.py``). Kopya + içerik modeline uyarlama:
  korunan — ``build_all`` → ``uret`` (sıralı tarama, eski çıktı temizliği), ``build_page`` → ``_sayfa_html``,
  başlık kuralı (marka adı başlıkta varsa ek yok), dil-duyarlı kabuk (menü/altbilgi/og_locale dile göre);
  değişen — ön bilgi ``yaml_alt`` ile (yalnız title/description değil), kabuk ``tema/temel.html``'den,
  menü/arayüz dizgileri ``site.yaml``'dan, Markdown ``md_alt``, kök-mutlak yollar (``_rel_path`` yok);
  çıkan — ``site_inventory``/``build_seo`` alt süreçleri (baios ürün koduna bağ, AO R6), satır içi TL;DR
  stili (Ş4), gömülü CSS (tek kaynak ``tema/stil.css``), JSON-LD breadcrumb (sonraki dilim).
Kurallar: içerik denetimi (``icerik_dogrula``) RED ise üretim yok · ``durum: istenecek`` → "hazırlanıyor"
iskeleti, metin uydurulmaz · geçerli eşi olmayan sayfaya öteki dilde iskelet eş · ``W1-bekler``
yönlendirme ÜRETİLMEZ · ``.nojekyll`` (O1) · iki dosya aynı yola düşerse RED.

Kullanım: ``python3 araclar/uret.py [KOK] [CIKTI]`` (CIKTI varsayılanı ``KOK/_cikti``).
"""
from __future__ import annotations

import re
import shutil
import sys
from html import escape
from pathlib import Path
from typing import Any

_ARACLAR = str(Path(__file__).resolve().parent)  # build_site.py idiom'u: kardeş modüller paket yolu olmadan
if _ARACLAR not in sys.path:
    sys.path.insert(0, _ARACLAR)

from icerik_dogrula import BEKLEYEN, denetle  # noqa: E402
from md_alt import MdHatasi, cevir  # noqa: E402
from sayfa_model import Sayfa, UretHatasi, dosya_yolu, esleri_kur, sayfalari_oku  # noqa: E402
from yaml_alt import SemaHatasi, yaml_oku  # noqa: E402

OG_LOCALE = {"tr": "tr_TR", "en": "en_US"}
ISARET = ".nojekyll"  # O1: Pages Jekyll'ini kapatır; aynı zamanda "bu dizin üretici çıktısıdır" işareti
_ALAN = re.compile(r"\{\{(\w+)\}\}")


class _Uretici:
    """Tek üretim koşusunun bağlamı (site.yaml, veri, şablon, sayfa eşleri)."""

    def __init__(self, kok: Path) -> None:
        self.site = yaml_oku((kok / "site.yaml").read_text(encoding="utf-8"))
        self.urunler = yaml_oku((kok / "veri/urunler.yaml").read_text(encoding="utf-8")).get("urunler") or []
        self.yonlendirmeler = yaml_oku((kok / "veri/yonlendirmeler.yaml").read_text(encoding="utf-8")
                                       ).get("yonlendirmeler") or []
        ham = (kok / "tema/temel.html").read_text(encoding="utf-8")
        self.sablon = re.sub(r"<!--.*?-->\n?", "", ham, flags=re.S)  # şablon yorumları çıktıya girmez
        self.sayfalar, self.esler = esleri_kur(sayfalari_oku(kok))
        self.yol_sayfa = {s.yol: s for s in self.sayfalar.values()}
        self.kimlik_yol = {(s.fm.get("kimlik"), s.dil): s.yol for s in self.sayfalar.values()}
        self.onek = {d["kod"]: d["onek"] for d in self.site["diller"]}

    def ui(self, anahtar: str, dil: str) -> str:
        try:
            return escape(str(self.site["arayuz"][anahtar][dil]))
        except (KeyError, TypeError) as hata:
            raise UretHatasi(f"site.yaml arayuz.{anahtar}.{dil} yok") from hata

    def _yol(self, kimlik: str, dil: str) -> str:
        if (kimlik, dil) not in self.kimlik_yol:
            raise UretHatasi(f"menü/altbilgi: {kimlik!r} için {dil} sayfası yok")
        return self.kimlik_yol[(kimlik, dil)]

    def _menu(self, dil: str, aktif: str) -> str:
        ogeler = []
        for m in self.site.get("menu") or []:
            yol = self._yol(m["kimlik"], dil)
            akt = ' aria-current="page"' if yol == aktif else ""
            ogeler.append(f'<li><a href="{escape(yol)}"{akt}>{escape(str(m["etiket"][dil]))}</a></li>')
        return "\n".join(ogeler)

    def _istenecek(self, ogeler: list[str], dil: str, ust: str = "") -> str:
        etiket = f'<span class="etiket">{self.ui("etiket", dil)}</span>'
        satir = ([f"<p>{etiket} {ust}</p>"] if ust else []) + [f"<p>{etiket} {escape(o, quote=False)}</p>" for o in ogeler]
        return '<div class="istenecek">\n' + "\n".join(satir) + "\n</div>" if satir else ""

    def _kartlar(self, dil: str) -> str:
        ogeler = []
        for u in self.urunler:
            ad, cumle = escape(str(u["ad"])), str((u.get("tek_cumle") or {}).get(dil) or "")
            metin = escape(cumle, quote=False) if cumle else (f'<span class="etiket">{self.ui("etiket", dil)}</span> '
                                                 f'{self.ui("tek_cumle", dil)}')
            if u.get("baglanti_durum") in BEKLEYEN:
                bag = f'<p>{self.ui("baglanti_bekler", dil)} ({escape(str(u["baglanti_durum"]))})</p>'
            else:
                bag = f'<a href="{escape(str(u["baglanti"][dil]))}">{ad} {self.ui("urun_sayfasi", dil)}</a>'
            ogeler.append(f'<li class="kart">\n<h3>{ad}</h3>\n<p>{metin}</p>\n{bag}\n</li>')
        return '<ul class="kartlar">\n' + "\n".join(ogeler) + "\n</ul>"

    def _kabuk(self, dil: str, yol: str, yol_tr: str, yol_en: str, alanlar: dict[str, str],
               aktif: str | None = None) -> str:
        es_dil = "en" if dil == "tr" else "tr"
        gizlilik = next((m for m in self.site.get("menu") or [] if m.get("kimlik") == "gizlilik"), None)
        if gizlilik is None:
            raise UretHatasi("site.yaml menüsünde gizlilik yok (altbilgi bağlantısı)")
        degerler = {
            "dil": dil, "alan_adi": escape(str(self.site["alan_adi"])), "yol": escape(yol),
            "yol_tr": escape(yol_tr), "yol_en": escape(yol_en), "og_locale": OG_LOCALE[dil],
            "atla_etiketi": self.ui("atla", dil), "menu_etiketi": self.ui("menu", dil),
            "ana_yol": escape(self.onek[dil]), "menu_ogeleri": self._menu(dil, yol if aktif is None else aktif),
            "es_yol": escape(yol_en if dil == "tr" else yol_tr), "es_dil": es_dil,
            "es_dil_adi": self.ui("dil_adi", es_dil), "altbilgi": escape(str(self.site["altbilgi"][dil])),
            "gizlilik_yol": escape(self._yol("gizlilik", dil)), "gizlilik_etiketi": escape(str(gizlilik["etiket"][dil])),
            "ozet_meta": "", "ek_bas": "", **alanlar,
        }

        def koy(m: re.Match[str]) -> str:
            if m.group(1) not in degerler:
                raise UretHatasi(f"tema/temel.html: bilinmeyen alan {{{{{m.group(1)}}}}}")
            return degerler[m.group(1)]
        return re.sub(r"\n[ \t]*(?=\n)", "", _ALAN.sub(koy, self.sablon))  # boş yuvaların satırları

    def _cift(self, s: Sayfa) -> tuple[str, str]:
        es = self.sayfalar[self.esler[s.ad]]
        return (s.yol, es.yol) if s.dil == "tr" else (es.yol, s.yol)

    def _sayfa_html(self, s: Sayfa) -> str:
        fm, dil = s.fm, s.dil
        baslik = str(fm.get("baslik") or "")
        tam = baslik if "baios" in baslik else f"{baslik} — baios"  # build_site.py başlık kuralı
        ozet = str(fm.get("ozet") or "")
        ozet_meta = (f'<meta name="description" content="{escape(ozet)}">\n'
                     f'<meta property="og:description" content="{escape(ozet)}">') if ozet else ""
        ust = self.ui("hazirlaniyor", dil) if fm.get("durum") == "istenecek" else ""
        yerinde = set(re.findall(r"<!--\s*istenecek:\s*(.*?)\s*-->", s.govde))  # gövdede yerinde gösterilir
        blok = self._istenecek([str(x) for x in fm.get("istenecek") or [] if str(x) not in yerinde], dil, ust)

        def kanca(yorum: str) -> str | None:
            if yorum.startswith("istenecek:"):
                return self._istenecek([yorum.split(":", 1)[1].strip()], dil)
            return self._kartlar(dil) if yorum.startswith(("kartlar", "cards")) else None
        ana = fm.get("sablon") == "ana"
        h1 = f'<h1 id="baslik">{escape(baslik)}</h1>'
        bas = (f'<section class="kahraman" aria-labelledby="baslik">\n{h1}\n{blok}\n'
               f'<div class="cekirdek" aria-hidden="true"></div>\n</section>') if ana else f"{h1}\n{blok}"
        govde = bas + "\n" + cevir(s.govde, kanca, bolumle=ana, kullanilan={"icerik", "baslik"})
        yol_tr, yol_en = self._cift(s)
        return self._kabuk(dil, s.yol, yol_tr, yol_en, {
            "tam_baslik": escape(tam), "baslik": escape(baslik), "ozet_meta": ozet_meta, "govde": govde})

    def _yonlendirme_html(self, y: dict[str, Any]) -> str:
        hedef, dil = str(y.get("hedef") or ""), str(y.get("dil") or "tr")
        if hedef.startswith(("http://", "https://")):
            raise UretHatasi(f"yönlendirme {y.get('kaynak_yol')!r}: dış hedef bu dilimde desteklenmez")
        hedef_sayfa = self.yol_sayfa.get(hedef)
        yol_tr, yol_en = self._cift(hedef_sayfa) if hedef_sayfa else (hedef, hedef)
        tasindi, h = self.ui("tasindi", dil), escape(hedef)
        return self._kabuk(dil, hedef, yol_tr, yol_en, {
            "tam_baslik": tasindi, "baslik": tasindi,
            "ek_bas": f'<meta http-equiv="refresh" content="0; url={h}">\n<meta name="robots" content="noindex">',
            "govde": f'<h1 id="baslik">{tasindi}</h1>\n<p><a class="blok" href="{h}">{h}</a></p>'}, aktif="")

    def dosyalar(self, kok: Path) -> dict[str, str]:
        """Çıktı dosyaları (göreli yol → içerik); aynı yola iki dosya → RED."""
        cikti: dict[str, str] = {}

        def ekle(goreli: str, icerik: str) -> None:
            if goreli in cikti:
                raise UretHatasi(f"çıktı yolu çakışması: {goreli}")
            cikti[goreli] = icerik
        for ad in sorted(self.sayfalar):
            ekle(dosya_yolu(self.sayfalar[ad].yol), self._sayfa_html(self.sayfalar[ad]))
        for y in self.yonlendirmeler:
            if y.get("durum") in BEKLEYEN:
                continue  # W1-bekler: karar gelene kadar ÜRETİLMEZ (KR:306)
            ekle(dosya_yolu(str(y["kaynak_yol"])), self._yonlendirme_html(y))
        ekle("tema/stil.css", (kok / "tema/stil.css").read_text(encoding="utf-8"))
        ekle(ISARET, "")
        return cikti


def _temizle(kok: Path, cikti: Path) -> None:
    """Eski çıktıyı siler — yalnız işaretli (``.nojekyll``) üretici dizini ve kökün dışında."""
    if kok.resolve().is_relative_to(cikti.resolve()):
        raise UretHatasi(f"çıktı dizini kökü kapsıyor: {cikti}")
    if cikti.exists() and any(cikti.iterdir()) and not (cikti / ISARET).is_file():
        raise UretHatasi(f"{cikti} üretici çıktısı değil ({ISARET} yok); silinmez")
    if cikti.exists():
        shutil.rmtree(cikti)


def uret(kok: Path, cikti: Path) -> list[str]:
    """İçeriği denetler, ``cikti``yı sıfırdan yazar; yazılan göreli yolları (sıralı) döner."""
    hatalar, _ = denetle(kok)
    if hatalar:
        raise UretHatasi("içerik denetimi RED:\n  " + "\n  ".join(hatalar))
    dosyalar = _Uretici(kok).dosyalar(kok)
    _temizle(kok, cikti)
    for goreli in sorted(dosyalar):
        hedef = cikti / goreli
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(dosyalar[goreli], encoding="utf-8", newline="\n")
    return sorted(dosyalar)


def main(argv: list[str]) -> int:
    """Komut satırı girişi; hata → rc=1."""
    kok = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parent.parent
    cikti = Path(argv[2]).resolve() if len(argv) > 2 else kok / "_cikti"
    try:
        yazilan = uret(kok, cikti)
    except (UretHatasi, SemaHatasi, MdHatasi, OSError, KeyError) as hata:
        print(f"HATA {hata}")
        return 1
    print("\n".join(f"  ✓ {g}" for g in yazilan) + f"\n{len(yazilan)} dosya → {cikti} (yayın yok)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
