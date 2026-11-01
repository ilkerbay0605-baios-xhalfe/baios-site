"""uret.py bekçisi (km-074 motor-1): determinizm · eş/iskelet · kırık bağlantı 0 · denetçiler rc=0 · mutantlar.

Üretim hep ``tmp_path``'e yapılır; deponun ``_cikti/``'sına ve kaynak ağacına yazılmaz.
"""
from __future__ import annotations

import dataclasses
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
from md_alt import MdHatasi, cevir
from sayfa_model import UretHatasi, dosya_yolu
from yaml_alt import yaml_oku

KOK = Path(__file__).resolve().parent.parent
SAYFALAR = {  # üretilen HTML sayfaları (14 içerik + 2 yönlendirme); W1-bekler callback YOK
    "404.html", "danismanlik/index.html", "gizlilik/index.html", "hakkinda/index.html", "index.html",
    "urunler/fabrika/index.html", "urunler/kontrol-merkezi/index.html", "en/404.html",
    "en/about/index.html", "en/consulting/index.html", "en/index.html", "en/privacy/index.html",
    "en/products/control-center/index.html", "en/products/factory/index.html",
    "gizlilik.html", "en/gizlilik.html",
}


@pytest.fixture(scope="module")
def cikti(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Gerçek ağacın bir kez üretilmiş çıktısı (modül boyu paylaşılır, salt okunur)."""
    hedef = tmp_path_factory.mktemp("uret") / "_cikti"
    uret.uret(KOK, hedef)
    return hedef


@pytest.fixture
def agac(tmp_path: Path) -> Path:
    """Üretici girdilerinin tmp kopyası."""
    for ad in ("icerik", "veri", "tema"):
        shutil.copytree(KOK / ad, tmp_path / ad)
    shutil.copy(KOK / "site.yaml", tmp_path / "site.yaml")
    return tmp_path


def _hazirlaniyor(kok: Path, dil: str) -> str:
    """İskelet metni ``site.yaml arayuz.hazirlaniyor``'dan (G1: TASLAK metin değişince bekçi kırılmasın)."""
    return escape(str(yaml_oku((kok / "site.yaml").read_text(encoding="utf-8"))["arayuz"]["hazirlaniyor"][dil]))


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
    assert not (cikti / "entegrasyon").exists()  # W1-bekler satırı (KR:306)


def test_her_tr_sayfasinin_en_esi_var(cikti: Path) -> None:
    for md in sorted((KOK / "icerik" / "tr").rglob("*.md")):
        fm = icerik_dogrula.on_bilgi(md)
        es = icerik_dogrula.es_yolu(fm) or f"en/{md.relative_to(KOK / 'icerik' / 'tr').as_posix()}"
        assert (cikti / dosya_yolu(icerik_dogrula.sayfa_yolu(Path(es)))).is_file(), md.name


def test_es_yoksa_istenecek_iskeleti_uretilir(agac: Path, tmp_path: Path) -> None:
    """EN eşi silinen istenecek sayfa için EN iskeleti sentezlenir; hreflang hâlâ karşılıklı."""
    (agac / "icerik" / "en" / "consulting.md").unlink()
    hedef = tmp_path / "c"
    uret.uret(agac, hedef)
    iskelet = (hedef / "en" / "danismanlik" / "index.html").read_text(encoding="utf-8")
    assert 'class="istenecek"' in iskelet and _hazirlaniyor(agac, "en") in iskelet
    assert '<link rel="alternate" hreflang="tr" href="https://baios.dev/danismanlik/">' in iskelet
    assert cikti_denetle.denetle(hedef, agac) == []


def test_cikti_denetimi_temiz(cikti: Path) -> None:
    """Kırık iç bağlantı 0; lang, hreflang, tek h1, bölgeler, atlama, stil bağı, Ş4, .nojekyll, W1."""
    assert cikti_denetle.denetle(cikti, KOK) == []


def test_istenecek_sayfalari_hazirlaniyor_iskeleti(cikti: Path) -> None:
    for md in sorted((KOK / "icerik").rglob("*.md")):
        fm = icerik_dogrula.on_bilgi(md)
        sayfa = (cikti / dosya_yolu(icerik_dogrula.sayfa_yolu(md.relative_to(KOK / "icerik")))).read_text("utf-8")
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
    yol = agac / "icerik" / "tr" / "hakkinda.md"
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
    assert {a for a, _, _ in sonuc} >= {"hreflang-sil", "nojekyll-sil", "w1-uret", "kirik-menu", "kirik-icerik",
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
