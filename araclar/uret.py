"""baios.dev statik site üreticisi (km-074 motor-1; KARARLAR "CMS-1 a1"). YAYINLAMAZ: yalnız yerel ``_cikti/``.

Kaynak: baios ``scripts/build_site.py`` @ 50bb8125 (KM ``aynalar/baios``; ``git log -1 --format=%h --
scripts/build_site.py``). Kopya + içerik modeline uyarlama:
  korunan — ``build_all`` → ``uret`` (sıralı tarama, eski çıktı temizliği), ``build_page`` → ``_sayfa_html``,
  başlık kuralı (marka adı başlıkta varsa ek yok), dil-duyarlı kabuk (menü/altbilgi/og_locale dile göre);
  değişen — ön bilgi ``yaml_alt`` ile (yalnız title/description değil), kabuk ``tema/temel.html``'den,
  menü/arayüz dizgileri ``site.yaml``'dan, Markdown ``md_alt``, kök-mutlak yollar (``_rel_path`` yok);
  çıkan — ``site_inventory``/``build_seo`` alt süreçleri (baios ürün koduna bağ, AO R6), satır içi TL;DR
  stili (Ş4), gömülü CSS (tek kaynak ``tema/stil.css``), JSON-LD breadcrumb (sonraki dilim).
  km-075 w2a — site bilgisi yalnız ``site.yaml``: ``marka.ad`` (başlık eki + ``{{marka_ad}}``), ``diller[]``
  (``dil.py``; 1..n dil, ``{{alternatifler}}``/``{{dil_secici}}``, ``locale``), ``altbilgi.baglanti_kimlik``.
Kurallar: içerik denetimi (``icerik_dogrula``) RED ise üretim yok · ``durum: istenecek`` → "hazırlanıyor"
iskeleti, metin uydurulmaz · geçerli eşi olmayan her beyanlı dilde iskelet eş · ``W1-bekler``
yönlendirme ÜRETİLMEZ · ``.nojekyll`` (O1) · iki dosya aynı yola düşerse RED · ``veri/*.yaml`` isteğe bağlı.
  km-074 kimlik 1.0 (2026-12-02) — ana sayfa (``sablon: ana``) ön bilgideki ``veri:`` JSON'undan ``ana_sayfa.py``
  ile kurulur (bölüm sırası + çapalar orada); form ve yorum kancaları çıktı (``mailto:`` çağrılar); menü öğesi
  ``bolum`` ile sayfa içi çapaya gider; marka varlıkları ``marka.py`` (``site.yaml marka:``) ile kopyalanır;
  ``site.yaml korunan[]`` bayt bayt kopyalanır; ``sitemap.xml``, ``llms.txt``, ``llms-full.txt`` (``ek_dosyalar.py``).
  Yazı tipleri (İlker 12-02 «yazı a»): ``stil.css`` ``@font-face`` dosyaları + OFL lisansları ``yazi_tipi.py`` ile.

Kullanım: ``python3 araclar/uret.py [KOK] [CIKTI]`` (CIKTI varsayılanı ``KOK/_cikti``).
"""
from __future__ import annotations

import dataclasses
import re
import shutil
import sys
from html import escape
from pathlib import Path
from typing import Any

_ARACLAR = str(Path(__file__).resolve().parent)  # build_site.py idiom'u: kardeş modüller paket yolu olmadan
if _ARACLAR not in sys.path:
    sys.path.insert(0, _ARACLAR)

import ana_sayfa  # noqa: E402
import ek_dosyalar  # noqa: E402
import marka  # noqa: E402
import yazi_tipi  # noqa: E402
from dil import DilHatasi, Diller  # noqa: E402
from icerik_dogrula import BEKLEYEN, denetle  # noqa: E402
from md_alt import MdHatasi, cevir  # noqa: E402
from sayfa_model import Sayfa, UretHatasi, dosya_yolu, esleri_kur, sayfalari_oku  # noqa: E402
from yaml_alt import SemaHatasi, yaml_oku  # noqa: E402

ISARET = ".nojekyll"  # O1: Pages Jekyll'ini kapatır; aynı zamanda "bu dizin üretici çıktısıdır" işareti
_ALAN = re.compile(r"\{\{(\w+)\}\}")


class _Uretici:
    """Tek üretim koşusunun bağlamı (site.yaml, veri, şablon, sayfa eşleri)."""

    def __init__(self, kok: Path) -> None:
        self.site = yaml_oku((kok / "site.yaml").read_text(encoding="utf-8"))
        self.diller = Diller.site(self.site)
        marka = self.site.get("marka") or {}
        self.marka = str(marka.get("ad") or "") if isinstance(marka, dict) else ""
        if not self.marka:
            raise UretHatasi("site.yaml marka.ad yok (başlık eki ve üst bilgi marka metni)")
        self.yonlendirmeler = (_veri(kok, "veri/yonlendirmeler.yaml") or {}).get("yonlendirmeler") or []
        ham = (kok / "tema/temel.html").read_text(encoding="utf-8")
        self.sablon = re.sub(r"<!--.*?-->\n?", "", ham, flags=re.S)  # şablon yorumları çıktıya girmez
        self.sayfalar, self.gruplar = esleri_kur(sayfalari_oku(kok, self.diller), self.diller)
        self.yol_sayfa = {s.yol: s for s in self.sayfalar.values()}
        self.kimlik_yol = {(s.fm.get("kimlik"), s.dil): s.yol for s in self.sayfalar.values()}
        self.kok = kok
        self.ana: dict[str, tuple[str, str]] = {}  # sayfa adı → (HTML gövdesi, düz metin); llms bunu okur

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
        """Menü öğeleri; ``bolum`` verilen öğe ``<yol>#<bolum>`` çapasına gider ve ``aria-current`` almaz."""
        ogeler = []
        for m in self.site.get("menu") or []:
            yol = self._yol(m["kimlik"], dil)
            akt = ' aria-current="page"' if yol == aktif and not m.get("bolum") else ""
            yol += f'#{m["bolum"]}' if m.get("bolum") else ""
            ogeler.append(f'<li><a href="{escape(yol)}"{akt}>{escape(str(m["etiket"][dil]))}</a></li>')
        return "\n".join(ogeler)

    def _istenecek(self, ogeler: list[str], dil: str, ust: str = "") -> str:
        etiket = f'<span class="etiket">{self.ui("etiket", dil)}</span>'
        satir = ([f"<p>{etiket} {ust}</p>"] if ust else []) + [f"<p>{etiket} {escape(o, quote=False)}</p>" for o in ogeler]
        return '<div class="istenecek">\n' + "\n".join(satir) + "\n</div>" if satir else ""

    def _var(self, anahtar: str) -> bool:
        return anahtar in (self.site.get("arayuz") or {})

    def _altbilgi_etiketi(self, kimlik: str, dil: str) -> str:
        """Altbilgi bağlantı etiketi: menü öğesinin etiketi, menüde yoksa ``arayuz.altbilgi_bag``."""
        bag = next((m for m in self.site.get("menu") or [] if m.get("kimlik") == kimlik), None)
        if bag is not None:
            return escape(str(bag["etiket"][dil]))
        if self._var("altbilgi_bag"):
            return self.ui("altbilgi_bag", dil)
        raise UretHatasi(f"site.yaml menüsünde {kimlik} yok (altbilgi bağlantısı; arayuz.altbilgi_bag da yok)")

    def _marka_alanlari(self, dil: str, alan: str) -> dict[str, str]:
        """Üst bant logosu, küçük çağrı düğmesi, slogan, ``<head>`` marka satırları (beyan yoksa boş)."""
        etiket = self.ui("logo_etiketi", dil) if marka.yol(self.site, "logo") else ""
        eposta = str((self.site.get("iletisim") or {}).get("genel") or "")
        cagri = ""
        if self._var("ust_cagri") and eposta:
            href = escape(ana_sayfa.mailto(eposta, str(self.site["arayuz"]["ust_cagri"][dil])))
            cagri = f'<a class="baios-dugme baios-dugme--kucuk" href="{href}">{self.ui("ust_cagri", dil)}</a>'
        og_alt = self.ui("og_alt", dil) if marka.yol(self.site, "og_gorsel") else ""
        try:
            bas = marka.bas(self.kok, self.site, alan, og_alt)
        except (OSError, marka.MarkaHatasi) as hata:
            raise UretHatasi(f"marka: {hata}") from hata
        return {"logo": marka.logo(self.site, self.diller.onek[dil], etiket, self.marka), "ust_cagri": cagri,
                "slogan": f"<p>{self.ui('slogan', dil)}</p>" if self._var("slogan") else "", "marka_bas": bas}

    def _kabuk(self, dil: str, yol: str, yollar: dict[str, str], alanlar: dict[str, str],
               aktif: str | None = None) -> str:
        altbilgi = self.site.get("altbilgi") or {}
        bag_kimlik = str(altbilgi.get("baglanti_kimlik") or "gizlilik")  # Karar 4: varsayılan geriye uyum
        bag_etiket = self._altbilgi_etiketi(bag_kimlik, dil)
        alan = escape(str(self.site["alan_adi"]))
        degerler = {
            "dil": dil, "alan_adi": alan, "yol": escape(yol), "marka_ad": escape(self.marka),
            "alternatifler": alternatifler(alan, yollar, self.diller), "og_locale": escape(self.diller.locale[dil]),
            "atla_etiketi": self.ui("atla", dil), "menu_etiketi": self.ui("menu", dil),
            "ana_yol": escape(self.diller.onek[dil]), "menu_ogeleri": self._menu(dil, yol if aktif is None else aktif),
            "dil_secici": "\n    ".join(
                f'<a class="baios-dil" href="{escape(yollar[d])}" hreflang="{d}" lang="{d}" '
                f'aria-label="{self.ui("dil_adi", d)}">{escape(d.upper())}</a>'
                for d in self.diller.kodlar if d != dil),
            "altbilgi": escape(str(altbilgi[dil])), "altbilgi_yol": escape(self._yol(bag_kimlik, dil)),
            "altbilgi_etiketi": bag_etiket, "ozet_meta": "", "ek_bas": "", **self._marka_alanlari(dil, alan),
            **alanlar,
        }

        def koy(m: re.Match[str]) -> str:
            if m.group(1) not in degerler:
                raise UretHatasi(f"tema/temel.html: bilinmeyen alan {{{{{m.group(1)}}}}}")
            return degerler[m.group(1)]
        return re.sub(r"\n[ \t]*(?=\n)", "", _ALAN.sub(koy, self.sablon))  # boş yuvaların satırları

    def _yollar(self, s: Sayfa) -> dict[str, str]:
        """Sayfanın eş grubu: beyanlı her dil → URL yolu (eksik dil iskeletle tamamlanmıştır)."""
        return {d: self.sayfalar[ad].yol for d, ad in self.gruplar[s.ad].items()}

    def _sayfa_html(self, s: Sayfa) -> str:
        fm, dil = s.fm, s.dil
        baslik = str(fm.get("baslik") or "")
        tam = baslik if self.marka in baslik else f"{baslik} — {self.marka}"  # build_site.py başlık kuralı
        ozet = str(fm.get("ozet") or "")
        ozet_meta = (f'<meta name="description" content="{escape(ozet)}">\n'
                     f'<meta property="og:description" content="{escape(ozet)}">') if ozet else ""
        ust = self.ui("hazirlaniyor", dil) if fm.get("durum") == "istenecek" else ""
        yerinde = set(re.findall(r"<!--\s*istenecek:\s*(.*?)\s*-->", s.govde))  # gövdede yerinde gösterilir
        blok = self._istenecek([str(x) for x in fm.get("istenecek") or [] if str(x) not in yerinde], dil, ust)

        def kanca(yorum: str) -> str | None:  # tek kanca: yerinde istenecek; bilinmeyen yorumu md_alt reddeder
            if yorum.startswith("istenecek:"):
                return self._istenecek([yorum.split(":", 1)[1].strip()], dil)
            return None
        if fm.get("sablon") == "ana":  # h1 ve bütün görünür metin veri JSON'undan (ana_sayfa.py)
            govde = f"{blok}\n{self._ana_govde(s)[0]}"
        else:
            h1 = f'<h1 id="baslik">{escape(baslik)}</h1>'
            govde = f"{h1}\n{blok}\n" + cevir(s.govde, kanca, kullanilan={"icerik", "baslik"})
        return self._kabuk(dil, s.yol, self._yollar(s), {
            "tam_baslik": escape(tam), "baslik": escape(baslik), "ozet_meta": ozet_meta, "govde": govde})

    def _ana_govde(self, s: Sayfa) -> tuple[str, str]:
        """``sablon: ana`` sayfası: ön bilgideki ``veri:`` JSON'u → (HTML, düz metin); sonuç önbellekte."""
        if s.ad not in self.ana:
            veri, dil = str(s.fm.get("veri") or ""), s.dil
            xhalfe = marka.yol(self.site, "xhalfe_logo")
            if not veri or not xhalfe:
                raise UretHatasi(f"{s.ad}: sablon ana için ön bilgi veri: ve site.yaml marka.xhalfe_logo gerekir")
            bag = ana_sayfa.Baglam(
                eposta=str((self.site.get("iletisim") or {}).get("genel") or ""),
                gizlilik_yol=self._yol("gizlilik", dil),
                isaret=(marka.yol(self.site, "isaret"), marka.yol(self.site, "isaret_koyu")), xhalfe_logo=xhalfe)
            try:
                self.ana[s.ad] = ana_sayfa.uret(ana_sayfa.oku(self.kok / veri), bag)
            except ana_sayfa.AnaHatasi as hata:
                raise UretHatasi(f"{s.ad}: {hata}") from hata
        return self.ana[s.ad]

    def _yonlendirme_html(self, y: dict[str, Any]) -> str:
        hedef, dil = str(y.get("hedef") or ""), str(y.get("dil") or self.diller.varsayilan)
        if hedef.startswith(("http://", "https://")):
            raise UretHatasi(f"yönlendirme {y.get('kaynak_yol')!r}: dış hedef bu dilimde desteklenmez")
        hedef_sayfa = self.yol_sayfa.get(hedef)
        yollar = self._yollar(hedef_sayfa) if hedef_sayfa else {d: hedef for d in self.diller.kodlar}
        tasindi, h = self.ui("tasindi", dil), escape(hedef)
        return self._kabuk(dil, hedef, yollar, {
            "tam_baslik": tasindi, "baslik": tasindi,
            "ek_bas": f'<meta http-equiv="refresh" content="0; url={h}">\n<meta name="robots" content="noindex">',
            "govde": f'<h1 id="baslik">{tasindi}</h1>\n<p><a class="blok" href="{h}">{h}</a></p>'}, aktif="")

    def dosyalar(self, kok: Path) -> dict[str, str | bytes]:
        """Çıktı dosyaları (göreli yol → içerik; korunanlar bayt); aynı yola iki dosya → RED."""
        cikti: dict[str, str | bytes] = {}

        def ekle(goreli: str, icerik: str | bytes) -> None:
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
        try:
            for goreli, bayt in {**marka.kopyalar(kok, self.site), **ek_dosyalar.korunanlar(kok, self.site),
                                 **yazi_tipi.kopyalar(kok)}.items():  # yazı tipleri + OFL lisansları (yerel)
                ekle(goreli, bayt)
        except (ek_dosyalar.EkHatasi, marka.MarkaHatasi, yazi_tipi.YaziHatasi) as hata:
            raise UretHatasi(str(hata)) from hata
        alan = str(self.site["alan_adi"])
        sayfalar = [dataclasses.replace(s, govde=self.ana[s.ad][1]) if s.ad in self.ana else s
                    for s in self.sayfalar.values()]  # ana sayfanın llms metni veri JSON'undan
        ekle("sitemap.xml", ek_dosyalar.sitemap(alan, sayfalar))
        kisa, tam = ek_dosyalar.llms(alan, self.marka, str((self.site.get("iletisim") or {}).get("genel") or ""), sayfalar)
        ekle("llms.txt", kisa)
        ekle("llms-full.txt", tam)
        ekle(ISARET, "")
        return cikti


def _veri(kok: Path, goreli: str) -> dict[str, Any] | None:
    """İsteğe bağlı veri dosyası (Karar 5): yoksa ``None``; varsa ayrıştırılmış eşleme."""
    try:
        return yaml_oku((kok / goreli).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def alternatifler(alan: str, yollar: dict[str, str], diller: Diller) -> str:
    """``hreflang`` satırları: beyanlı diller ``site.yaml`` sırasıyla + ``x-default`` (varsayılan dil)."""
    hedefler = [(d, yollar[d]) for d in diller.kodlar] + [("x-default", yollar[diller.varsayilan])]
    return "\n".join(f'<link rel="alternate" hreflang="{d}" href="https://{alan}{escape(y)}">' for d, y in hedefler)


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
        icerik = dosyalar[goreli]
        if isinstance(icerik, bytes):
            hedef.write_bytes(icerik)  # korunan dosya: bayt bayt
        else:
            hedef.write_text(icerik, encoding="utf-8", newline="\n")
    return sorted(dosyalar)


def main(argv: list[str]) -> int:
    """Komut satırı girişi; hata → rc=1."""
    kok = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parent.parent
    cikti = Path(argv[2]).resolve() if len(argv) > 2 else kok / "_cikti"
    try:
        yazilan = uret(kok, cikti)
    except (UretHatasi, SemaHatasi, MdHatasi, DilHatasi, OSError, KeyError) as hata:
        print(f"HATA {hata}")
        return 1
    print("\n".join(f"  ✓ {g}" for g in yazilan) + f"\n{len(yazilan)} dosya → {cikti} (yayın yok)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
