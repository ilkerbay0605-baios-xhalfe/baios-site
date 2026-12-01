"""uret.py bekçisi (km-074 motor-1): determinizm · eş/iskelet · kırık bağlantı 0 · denetçiler rc=0 · mutantlar.

Üretim hep ``tmp_path``'e yapılır; deponun ``_cikti/``'sına ve kaynak ağacına yazılmaz.
"""
from __future__ import annotations

import dataclasses
import re
import shutil
from html import escape
from pathlib import Path

import pytest

import cikti_denetle
import icerik_dogrula
import kontrast
import mutant_kos
import uret
from kaskad import KaskadHatasi, kaskad_hatalari
from dil import Diller
from md_alt import MdHatasi, cevir
from sayfa_model import Sayfa, UretHatasi, dosya_yolu, esleri_kur
from yaml_alt import yaml_oku

KOK = Path(__file__).resolve().parent.parent
FIKSTUR = Path(__file__).resolve().parent / "test_fikstur" / "tek_dil"  # Karar 6: tek dil, başka marka, veri yok
SAYFALAR = {  # km-074 site dönüşü: 6 içerik sayfası + korunan callback (bayt kopyası, sayfa değil)
    "404.html", "index.html", "gizlilik.html", "en/404.html", "en/index.html", "en/gizlilik.html",
    "entegrasyon/isbasi/callback/index.html",
}
KORUNAN = ("entegrasyon", "style.css", "robots.txt", "CNAME")  # site.yaml korunan[] kaynakları


@pytest.fixture(scope="module")
def cikti(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Gerçek ağacın bir kez üretilmiş çıktısı (modül boyu paylaşılır, salt okunur)."""
    hedef = tmp_path_factory.mktemp("uret") / "_cikti"
    uret.uret(KOK, hedef)
    return hedef


@pytest.fixture
def agac(tmp_path: Path) -> Path:
    """Üretici girdilerinin tmp kopyası."""
    for ad in ("icerik", "veri", "tema", "entegrasyon"):
        shutil.copytree(KOK / ad, tmp_path / ad)
    for ad in ("site.yaml", "style.css", "robots.txt", "CNAME"):
        shutil.copy(KOK / ad, tmp_path / ad)
    return tmp_path


def _hazirlaniyor(kok: Path, dil: str) -> str:
    """İskelet metni ``site.yaml arayuz.hazirlaniyor``'dan (G1: TASLAK metin değişince bekçi kırılmasın)."""
    return escape(str(yaml_oku((kok / "site.yaml").read_text(encoding="utf-8"))["arayuz"]["hazirlaniyor"][dil]))


def _diller(kok: Path) -> Diller:
    return Diller.site(yaml_oku((kok / "site.yaml").read_text(encoding="utf-8")))


def _agac_baytlari(kok: Path) -> dict[str, bytes]:
    return {p.relative_to(kok).as_posix(): p.read_bytes() for p in sorted(kok.rglob("*")) if p.is_file()}


def test_determinizm(tmp_path: Path) -> None:
    """İki ayrı koşu bayt bayt aynı ağaç; aynı dizine yeniden üretim de aynı."""
    uret.uret(KOK, tmp_path / "a")
    uret.uret(KOK, tmp_path / "b")
    ilk = _agac_baytlari(tmp_path / "a")
    assert ilk == _agac_baytlari(tmp_path / "b")
    uret.uret(KOK, tmp_path / "a")
    assert ilk == _agac_baytlari(tmp_path / "a")


def test_sayfa_listesi(cikti: Path) -> None:
    html = {p.relative_to(cikti).as_posix() for p in cikti.rglob("*.html")}
    assert html == SAYFALAR
    assert (cikti / ".nojekyll").read_bytes() == b""
    assert (cikti / "tema" / "stil.css").read_bytes() == (KOK / "tema" / "stil.css").read_bytes()
    for y in ("entegrasyon/isbasi/callback/index.html", "style.css", "robots.txt", "CNAME"):
        assert (cikti / y).read_bytes() == (KOK / y).read_bytes(), y  # korunan: bayt bayt


def test_her_tr_sayfasinin_en_esi_var(cikti: Path) -> None:
    for md in sorted((KOK / "icerik" / "tr").rglob("*.md")):
        fm = icerik_dogrula.on_bilgi(md)
        es = icerik_dogrula.es_yolu(fm) or f"en/{md.relative_to(KOK / 'icerik' / 'tr').as_posix()}"
        assert (cikti / dosya_yolu(_diller(KOK).sayfa_yolu(Path(es)))).is_file(), md.name


def test_es_yoksa_istenecek_iskeleti_uretilir(agac: Path, tmp_path: Path) -> None:
    """EN eşi silinen istenecek sayfa için EN iskeleti sentezlenir; hreflang hâlâ karşılıklı."""
    (agac / "icerik" / "en" / "gizlilik.html.md").unlink()
    tr = agac / "icerik" / "tr" / "gizlilik.html.md"
    tr.write_text(tr.read_text(encoding="utf-8").replace("durum: taslak", "durum: istenecek\nistenecek:\n  - EN metni", 1),
                  encoding="utf-8")
    hedef = tmp_path / "c"
    uret.uret(agac, hedef)
    iskelet = (hedef / "en" / "gizlilik.html").read_text(encoding="utf-8")
    assert 'class="istenecek"' in iskelet and _hazirlaniyor(agac, "en") in iskelet
    assert '<link rel="alternate" hreflang="tr" href="https://baios.dev/gizlilik.html">' in iskelet
    assert cikti_denetle.denetle(hedef, agac) == []


def test_cikti_denetimi_temiz(cikti: Path) -> None:
    """Kırık iç bağlantı 0; lang, hreflang, tek h1, bölgeler, atlama, stil bağı, Ş4, .nojekyll, W1."""
    assert cikti_denetle.denetle(cikti, KOK) == []


def test_istenecek_sayfalari_hazirlaniyor_iskeleti(cikti: Path) -> None:
    for md in sorted((KOK / "icerik").rglob("*.md")):
        fm = icerik_dogrula.on_bilgi(md)
        sayfa = (cikti / dosya_yolu(_diller(KOK).sayfa_yolu(md.relative_to(KOK / "icerik")))).read_text("utf-8")
        hazir = _hazirlaniyor(KOK, fm["dil"])
        assert (hazir in sayfa) == (fm["durum"] == "istenecek"), md.name
        for oge in fm.get("istenecek") or []:
            assert sayfa.count(str(oge).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")) == 1, (md.name, oge)


def test_denetciler_rc0(cikti: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert icerik_dogrula.main(["icerik_dogrula", str(KOK)]) == 0
    assert kontrast.main(["kontrast", str(cikti)]) == 0
    assert cikti_denetle.main(["cikti_denetle", str(cikti), str(KOK)]) == 0
    assert "KASKAD" not in capsys.readouterr().out


def test_gecersiz_icerik_uretilmez(agac: Path, tmp_path: Path) -> None:
    yol = agac / "icerik" / "tr" / "404.md"
    yol.write_text(yol.read_text(encoding="utf-8").replace("durum: ", "durum: x", 1), encoding="utf-8")
    with pytest.raises(UretHatasi, match="içerik denetimi RED"):
        uret.uret(agac, tmp_path / "c")
    assert not (tmp_path / "c").exists()


def test_isaretsiz_dizin_silinmez(tmp_path: Path) -> None:
    (tmp_path / "c").mkdir()
    (tmp_path / "c" / "degerli.txt").write_text("x", encoding="utf-8")
    with pytest.raises(UretHatasi, match="silinmez"):
        uret.uret(KOK, tmp_path / "c")
    assert (tmp_path / "c" / "degerli.txt").exists()


def test_koku_kapsayan_cikti_red(agac: Path) -> None:
    with pytest.raises(UretHatasi, match="kökü kapsıyor"):
        uret.uret(agac, agac)
    assert (agac / "site.yaml").exists()


def test_mutantlar_kirmizi(tmp_path: Path) -> None:
    """Brief §5 + R1/R2/R4/Ş4/G9 + motor-1-Ş D1–D7/P1 (kural tek başına): taban YEŞİL, her mutant ÖLDÜ."""
    sonuc = mutant_kos.hepsi(tmp_path)
    assert sonuc[0][:2] == ("taban", "YEŞİL"), sonuc[0]
    assert {a for a, _, _ in sonuc} >= {"hreflang-sil", "nojekyll-sil", "korunan-bayt", "kirik-menu", "kirik-icerik",
                                        "d1-h1-cift", "d2-bolge-cift", "d3-atla-sinif", "d4-stil-bag",
                                        "d5-lang-gecersiz", "d6-parca-yok", "d7-karsilikli", "p1-lang-ters"}
    assert [(a, d) for a, d, _ in sonuc[1:] if d != "ÖLDÜ"] == []


def test_yalniz_mutant_baska_kural_karisik(tmp_path: Path) -> None:
    """``yalniz`` mutantta başka kural da ateşlerse ÖLDÜ değil KARIŞIK (atla href ``#yok`` → ``#parça`` da)."""
    d3 = next(m for m in mutant_kos.MUTANTLAR if m.ad == "d3-atla-sinif")
    karisik = dataclasses.replace(d3, yeni='<a class="atla" href="#yok">')
    assert mutant_kos.mutant_kos(karisik, tmp_path / "a")[0] == "KARIŞIK"
    assert mutant_kos.mutant_kos(dataclasses.replace(karisik, yalniz=False), tmp_path / "b")[0] == "ÖLDÜ"


def test_md_alt_kumesi() -> None:
    html = cevir("## Başlık Ç\n\nmetin [bağ](/x/) **k** `c`\n\n- a\n  devam\n- b\n\n| A | B |\n|---|---|\n| 1 | 2 |\n")
    assert '<h2 id="baslik-c">Başlık Ç</h2>' in html
    assert '<p>metin <a href="/x/">bağ</a> <strong>k</strong> <code>c</code></p>' in html
    assert "<li>a\ndevam</li>" in html and '<th scope="col">A</th>' in html and "<td>2</td>" in html
    assert cevir("<script>x</script> style=\"a\"") == "<p>&lt;script&gt;x&lt;/script&gt; style=\"a\"</p>"
    assert cevir("[Geri](/)") == '<p><a class="blok" href="/">Geri</a></p>'


@pytest.mark.parametrize("metin", ["# h1 içerikte", "- a\n  - iç", "| a |\n| b |"])
def test_md_alt_desteklenmeyen_red(metin: str) -> None:
    with pytest.raises(MdHatasi):
        cevir(metin)


_CSS = (":root { --a: #000000; --b: #ffffff; --c: #777777; --d: #111111; }\n"
        "body { color: var(--b); background: var(--a); }\n.k { background: var(--b); }\n")


@pytest.mark.parametrize(("ek_css", "html", "hata"), [
    ("", "<body><div class='k'><p>x</p></div></body>", "metin #ffffff/#ffffff"),  # R2: kalıtılan renk, ata zemin
    (".k p { color: var(--a); }", "<body><div class='k'><p>x</p></div></body>", ""),  # R1 doğru eşleşme
    (".k { color: var(--a); border: 1px solid var(--d); }", "<body><div class='k'>x</div></body>",
     "border #111111/dış zemin #000000"),  # R4: dış zemine karşı
    ("a:hover { color: var(--d); }", "<body><a href='#'>x</a></body>", ":hover"),  # durum: üstüne gelme
])
def test_kaskad_ata_zemini(ek_css: str, html: str, hata: str) -> None:
    hatalar = kaskad_hatalari(_CSS + ek_css, {"t.html": html})
    assert (any(hata in h for h in hatalar) if hata else hatalar == []), hatalar


@pytest.mark.parametrize("ek_css", ["div > p { color: var(--b); }", "p:first-child { color: var(--b); }",
                                    "p::before { color: var(--b); }", "p { color: #123456; }"])
def test_kaskad_desteklenmeyen_red(ek_css: str) -> None:
    with pytest.raises(KaskadHatasi):
        kaskad_hatalari(_CSS + ek_css, {"t.html": "<body><p>x</p></body>"})


# --- km-075 w2a: motor site.yaml ile parametrik (Kararlar 1-6) ---
@pytest.fixture
def tek_dil(tmp_path: Path) -> Path:
    """Tek-dilli fikstürün tmp kopyası + gerçek tema (tema yolu YT #17; fikstürde ``veri/`` YOK)."""
    kok = tmp_path / "tek_dil"
    shutil.copytree(FIKSTUR, kok)
    shutil.copytree(KOK / "tema", kok / "tema")
    return kok


def _hreflang(html: str) -> list[str]:
    return sorted(re.findall(r'<link rel="alternate" hreflang="([^"]+)"', html))


def test_tek_dil_uretilir_ve_denetimden_gecer(tek_dil: Path, tmp_path: Path) -> None:
    """K3/K5/K6: veri/ yokken rc=0; hreflang yalnız tr + x-default; eslesik istenmez; denetçiler temiz."""
    hedef = tmp_path / "c"
    assert uret.main(["uret", str(tek_dil), str(hedef)]) == 0
    assert {p.relative_to(hedef).as_posix() for p in hedef.rglob("*.html")} == {"index.html", "kunye/index.html"}
    for ad in ("index.html", "kunye/index.html"):
        html = (hedef / ad).read_text(encoding="utf-8")
        assert _hreflang(html) == ["tr", "x-default"], ad
        assert 'class="dil-sec"' not in html and "baios" not in html, ad
    assert icerik_dogrula.denetle(tek_dil)[0] == []
    assert cikti_denetle.denetle(hedef, tek_dil) == []
    assert kontrast.main(["kontrast", str(hedef)]) == 0


def test_tek_dil_marka_alan_locale_altbilgi(tek_dil: Path, tmp_path: Path) -> None:
    """K1 marka.ad · K2 alan_adi · K3 diller[].locale (eski sabit tabloda olmayan değer) · K4 baglanti_kimlik."""
    uret.uret(tek_dil, tmp_path / "c")
    html = (tmp_path / "c" / "kunye" / "index.html").read_text(encoding="utf-8")
    assert "<title>Künye — ornek</title>" in html
    assert '<a class="marka" href="/"><span class="logo-yer" aria-hidden="true"></span>ornek</a>' in html
    assert '<link rel="canonical" href="https://ornek.test/kunye/">' in html
    assert '<link rel="alternate" hreflang="x-default" href="https://ornek.test/kunye/">' in html
    assert '<meta property="og:locale" content="tr_CY">' in html
    assert 'ornek · 2026 · <a href="/kunye/">Künye</a>' in html


def test_tek_dilde_fazla_hreflang_kirmizi(tek_dil: Path, tmp_path: Path) -> None:
    """Mutasyon bekçisi: tek dilli çıktıya ``en`` alternate eklenirse cikti_denetle RED."""
    hedef = tmp_path / "c"
    uret.uret(tek_dil, hedef)
    sayfa = hedef / "index.html"
    html = sayfa.read_text(encoding="utf-8")
    ek = '<link rel="alternate" hreflang="en" href="https://ornek.test/">\n'
    sayfa.write_text(html.replace("<link rel=\"canonical\"", ek + "<link rel=\"canonical\"", 1), encoding="utf-8")
    assert any("hreflang kümesi" in h for h in cikti_denetle.denetle(hedef, tek_dil))


def test_marka_ve_alan_site_yamldan(agac: Path, tmp_path: Path) -> None:
    """K1: ``marka.ad: xhalfe`` → başlıklarda "— xhalfe" · K2: başka alan adında mutlak iç bağlantı denetlenir."""
    site = agac / "site.yaml"
    metin = site.read_text(encoding="utf-8").replace("alan_adi: baios.dev", "alan_adi: ornek.dev", 1)
    assert "  ad: Baios\n" in metin
    site.write_text(metin.replace("  ad: Baios\n", "  ad: xhalfe\n", 1), encoding="utf-8")
    hedef = tmp_path / "c"
    uret.uret(agac, hedef)
    html = (hedef / "gizlilik.html").read_text(encoding="utf-8")
    assert " — xhalfe</title>" in html and '<span class="logo-yer" aria-hidden="true"></span>xhalfe</a>' in html
    assert '<link rel="canonical" href="https://ornek.dev/gizlilik.html">' in html
    assert cikti_denetle.denetle(hedef, agac) == []
    sayfa = hedef / "index.html"
    sayfa.write_text(sayfa.read_text(encoding="utf-8").replace(
        'href="https://ornek.dev/"', 'href="https://ornek.dev/yok/"', 1), encoding="utf-8")
    assert any("kırık bağlantı 'https://ornek.dev/yok/'" in h for h in cikti_denetle.denetle(hedef, agac))


@pytest.mark.parametrize("uc", ["", "http://form.ornek.test/ilet"])
def test_form_kancasi_ucsuz_red(agac: Path, tmp_path: Path, uc: str) -> None:
    """K5: ``site.yaml form.uc`` boş ya da https değilken ``form`` kancası açık hata verir (uçsuz form yayınlanmaz)."""
    site = agac / "site.yaml"
    metin = site.read_text(encoding="utf-8")
    assert metin.count("  uc: https://form.baios.dev/ilet\n") == 1
    site.write_text(metin.replace("  uc: https://form.baios.dev/ilet\n", f'  uc: "{uc}"\n'), encoding="utf-8")
    with pytest.raises(UretHatasi, match="form kancası"):
        uret.uret(agac, tmp_path / "c")


def test_uc_dil_es_grubu_ve_iskelet() -> None:
    """K3 (1..n): ``eslesik`` listesiyle üç dilli tam grup; eşsiz sayfa her eksik dilde iskelet alır."""
    dl = Diller.site({"diller": [{"kod": k, "onek": o, "varsayilan": k == "tr", "locale": f"{k}_X"}
                                 for k, o in (("tr", "/"), ("en", "/en/"), ("de", "/de/"))]})
    fm = {"kimlik": "a", "durum": "taslak"}
    sayfalar = {ad: Sayfa(ad, {**fm, "eslesik": [e for e in ("tr/a.md", "en/a.md", "de/a.md") if e != ad]}, "",
                          dl.sayfa_yolu(Path(ad))) for ad in ("tr/a.md", "en/a.md", "de/a.md")}
    sayfalar["tr/b.md"] = Sayfa("tr/b.md", {"kimlik": "b", "durum": "istenecek"}, "", "/b/")
    tum, gruplar = esleri_kur(sayfalar, dl)
    assert gruplar["en/a.md"] == {"de": "de/a.md", "en": "en/a.md", "tr": "tr/a.md"}
    assert gruplar["tr/b.md"] == {"tr": "tr/b.md", "en": "en/b.md", "de": "de/b.md"}
    assert tum["de/b.md"].yol == "/de/b/" and tum["de/b.md"].fm["durum"] == "istenecek"
    assert "<link rel=\"alternate\" hreflang=\"de\" href=\"https://x.test/de/a/\">" in uret.alternatifler(
        "x.test", {d: tum[a].yol for d, a in gruplar["tr/a.md"].items()}, dl)
