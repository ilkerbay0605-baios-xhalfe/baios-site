"""icerik_dogrula + yaml_alt testleri: gerçek ağaç YEŞİL, bozuk kopyalar RED (km-074 iskelet-1)."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

import icerik_dogrula as d
from dil import DilHatasi, Diller
from yaml_alt import SemaHatasi, yaml_oku

KOK = Path(__file__).resolve().parent.parent


@pytest.fixture
def agac(tmp_path: Path) -> Path:
    """Gerçek içerik ağacının tmp kopyası (gerçek ağaç hiç değişmez)."""
    for ad in ("icerik", "veri"):
        shutil.copytree(KOK / ad, tmp_path / ad)
    shutil.copy(KOK / "site.yaml", tmp_path / "site.yaml")
    shutil.copytree(KOK / "tema", tmp_path / "tema")  # marka varlıkları (tema/marka/) beyanla denetlenir
    return tmp_path


def _degistir(yol: Path, eski: str, yeni: str) -> None:
    metin = yol.read_text(encoding="utf-8")
    assert eski in metin, f"{eski!r} {yol} içinde yok"
    yol.write_text(metin.replace(eski, yeni, 1), encoding="utf-8")


def test_yaml_alt_kume() -> None:
    veri = yaml_oku('a: 1\nb: [x, y]\nc: {tr: "", en: E}\nd:\n  - k: v\n    l:\n      - z\n  - düz\ne: true\n')
    assert veri == {"a": 1, "b": ["x", "y"], "c": {"tr": "", "en": "E"},
                    "d": [{"k": "v", "l": ["z"]}, "düz"], "e": True}


@pytest.mark.parametrize("metin", ["a: b: c\n", "- x\n", "a: 1\n   b: 2\n", "a: x #yorum\n"])
def test_yaml_alt_belirsiz_red(metin: str) -> None:
    with pytest.raises(SemaHatasi):
        yaml_oku(metin)


_UC_DIL = {"diller": [{"kod": "tr", "onek": "/", "varsayilan": True, "locale": "tr_TR"},
                      {"kod": "en", "onek": "/en/", "varsayilan": False, "locale": "en_US"},
                      {"kod": "de", "onek": "/de/", "varsayilan": False, "locale": "de_DE"}]}


def test_sayfa_yolu() -> None:
    """Önek ``site.yaml diller[].onek``'ten (km-075 w2a K3); yol → dil en uzun önekle."""
    dl = Diller.site(yaml_oku((KOK / "site.yaml").read_text(encoding="utf-8")))
    assert dl.sayfa_yolu(Path("tr/index.md")) == "/"
    assert dl.sayfa_yolu(Path("en/index.md")) == "/en/"
    assert dl.sayfa_yolu(Path("tr/urunler/fabrika.md")) == "/urunler/fabrika/"
    assert dl.sayfa_yolu(Path("en/404.md")) == "/en/404.html"
    assert dl.sayfa_yolu(Path("tr/gizlilik.md")) == "/gizlilik/"  # km-074 kimlik 1.0: yeni gizlilik yolu
    assert dl.sayfa_yolu(Path("en/privacy.md")) == "/en/privacy/"
    uc = Diller.site(_UC_DIL)
    assert uc.kodlar == ("tr", "en", "de") and uc.varsayilan == "tr" and uc.locale["de"] == "de_DE"
    assert [uc.yol_dili(g) for g in ("index.html", "de/x/index.html", "en/404.html", "den/index.html")] == [
        "tr", "de", "en", "tr"]


@pytest.mark.parametrize(("bozma", "iz"), [
    (lambda ds: ds.__setitem__(1, {**ds[1], "varsayilan": True}), "varsayilan"),
    (lambda ds: ds.__setitem__(2, {**ds[2], "kod": "en"}), "tekrar"),
    (lambda ds: ds[2].pop("locale"), "locale"),
    (lambda ds: ds.clear(), "boş"),
])
def test_diller_gecersiz_red(bozma: Any, iz: str) -> None:
    diller = [dict(x) for x in _UC_DIL["diller"]]
    bozma(diller)
    with pytest.raises(DilHatasi, match=iz):
        Diller.site({"diller": diller})


def test_gercek_agac_yesil() -> None:
    hatalar, istenecek = d.denetle(KOK)
    assert hatalar == []
    assert istenecek == _istenecek_metinden(KOK)  # kimlik 1.0: marka varlıkları geldi; sayaç ağaçtan


def _yonlendirme(kok: Path, hedef: str, durum: str, gerekce: str = "test") -> None:
    """``veri/yonlendirmeler.yaml``'a tek yönlendirme yazar (gerçek liste km-074'te boş)."""
    (kok / "veri" / "yonlendirmeler.yaml").write_text(
        f'yonlendirmeler:\n  - kaynak_yol: /eski.html\n    hedef: "{hedef}"\n    durum: {durum}\n'
        f'    gerekce: "{gerekce}"\n', encoding="utf-8")


def test_w1_bekler_bos_hedef_yesil(agac: Path) -> None:
    _yonlendirme(agac, "", "W1-bekler")
    assert d.denetle(agac)[0] == []


@pytest.mark.parametrize(("hedef", "durum", "beklenen"), [
    ("/yok/", "taslak", "hedef sayfa yok"),
    ("", "taslak", "hedef boş"),
    ("/gizlilik/", "taslak", None),
])
def test_yonlendirme_hedefi(agac: Path, hedef: str, durum: str, beklenen: str | None) -> None:
    _yonlendirme(agac, hedef, durum)
    hatalar = d.denetle(agac)[0]
    assert (any(beklenen in h for h in hatalar) if beklenen else hatalar == []), hatalar


@pytest.mark.parametrize(("dosya", "eski", "yeni", "beklenen"), [
    ("icerik/tr/gizlilik.md", "baslik: Gizlilik\n", "", "zorunlu alan eksik/boş: baslik"),
    ("icerik/tr/404.md", "kaynak:\n  - AO", "kaynak:\n  - k: v\n  - AO", "dizgi olmalı"),
    ("icerik/tr/gizlilik.md", "kaynak:\n  - baios", "kaynak:\nx:\n  - baios", "zorunlu alan eksik/boş: kaynak"),
    ("icerik/tr/404.md", "durum: taslak", "durum: yayinda", "onay kaynağı yok"),
    ("icerik/tr/404.md", "dil: tr", "dil: en", "dizinle uyumsuz"),
    ("icerik/tr/404.md", "eslesik: en/404.md", "eslesik: en/yok.md", "TR↔EN eşi yok"),
    ("icerik/en/404.md", "kimlik: bulunamadi", "kimlik: baska", "TR↔EN eşi yok"),
    ("icerik/tr/index.md", "durum: taslak", "durum: istenecek", "istenecek listesi boş"),
    ("icerik/tr/gizlilik.md", "slug: gizlilik\n", "slug: gizlilik.html\n", "dosya adıyla uyumsuz"),
    ("icerik/tr/404.md", "slug: \"404\"", "slug: dort", "dosya adıyla uyumsuz"),
    ("site.yaml", "kimlik: ana\n    bolum: sorun", "kimlik: yok\n    bolum: sorun", "menü: sayfa yok"),
    ("site.yaml", "yol: tema/marka/favicon.svg", "yol: tema/marka/yok.svg", "dosya yok"),
    ("site.yaml", "yol: tema/stil.css", "yol: tema/yok.css", "dosya yok"),
])
def test_bozuk_agac_red(agac: Path, dosya: str, eski: str, yeni: str, beklenen: str) -> None:
    _degistir(agac / dosya, eski, yeni)
    hatalar, _ = d.denetle(agac)
    assert any(beklenen in h for h in hatalar), hatalar


def test_en_esi_silinince_red_istenecekse_yesil(agac: Path) -> None:
    (agac / "icerik" / "en" / "404.md").unlink()
    assert any("tr/404.md: TR↔EN" in h for h in d.denetle(agac)[0])
    (agac / "icerik" / "en" / "privacy.md").unlink()
    assert any("tr/gizlilik.md: TR↔EN" in h for h in d.denetle(agac)[0])
    _degistir(agac / "icerik" / "tr" / "gizlilik.md", "durum: taslak", "durum: istenecek\nistenecek:\n  - EN metni")
    assert not any("gizlilik.md: TR↔EN" in h for h in d.denetle(agac)[0])


def test_on_bilgisiz_dosya_red(agac: Path) -> None:
    (agac / "icerik" / "tr" / "bos.md").write_text("ön bilgi yok\n", encoding="utf-8")
    assert any("bos.md: ön bilgi" in h for h in d.denetle(agac)[0])


def test_cli_rc(agac: Path) -> None:
    betik = Path(d.__file__)
    assert subprocess.run([sys.executable, str(betik), str(agac)], capture_output=True).returncode == 0
    _degistir(agac / "icerik" / "tr" / "404.md", "kaynak:\n  - AO", "kaynak: \"\"\nx:\n  - AO")
    sonuc = subprocess.run([sys.executable, str(betik), str(agac)], capture_output=True, text=True)
    assert sonuc.returncode == 1 and "HATA" in sonuc.stdout


def _ikinci_tr_404(agac: Path, eslesik: str) -> None:
    """tr/404.md ile aynı kimlikte ikinci TR sayfası (``tr/eski-404.md``)."""
    metin = (agac / "icerik" / "tr" / "404.md").read_text(encoding="utf-8")
    metin = metin.replace('slug: "404"', "slug: eski-404").replace("eslesik: en/404.md", f"eslesik: {eslesik}")
    (agac / "icerik" / "tr" / "eski-404.md").write_text(metin, encoding="utf-8")


@pytest.mark.parametrize("durum", ["taslak", "istenecek"])
def test_g1_oz_es_red(agac: Path, durum: str) -> None:
    """G1: EN eşi silinir, tr/404.md kendini eş gösterir — durum istenecek olsa da RED."""
    (agac / "icerik" / "en" / "404.md").unlink()
    _degistir(agac / "icerik" / "tr" / "404.md", "eslesik: en/404.md", "eslesik: tr/404.md")
    _degistir(agac / "icerik" / "tr" / "404.md", "durum: taslak", f"durum: {durum}\nistenecek:\n  - EN metni")
    assert any("tr/404.md: TR↔EN eşi öteki dilde değil" in h for h in d.denetle(agac)[0])


def test_g2_tr_tr_karsilikli_es_red(agac: Path) -> None:
    """G2: EN yok; iki TR sayfası karşılıklı eş ve aynı kimlikte → ikisi de RED."""
    (agac / "icerik" / "en" / "404.md").unlink()
    _degistir(agac / "icerik" / "tr" / "404.md", "eslesik: en/404.md", "eslesik: tr/eski-404.md")
    _ikinci_tr_404(agac, "tr/404.md")
    hatalar = d.denetle(agac)[0]
    for ad in ("tr/404.md", "tr/eski-404.md"):
        assert any(f"{ad}: TR↔EN eşi öteki dilde değil" in h for h in hatalar), hatalar


def test_bilinmeyen_dil_esi_red(agac: Path) -> None:
    _degistir(agac / "icerik" / "tr/404.md", "eslesik: en/404.md", "eslesik: fr/404.md")
    assert any("tr/404.md: TR↔EN eşi öteki dilde değil" in h for h in d.denetle(agac)[0])


def test_tek_yonlu_es_red(agac: Path) -> None:
    """tr/404 → en/404 ama en/404 → tr/index: dil farklı, kimlik aynı; yalnız karşılıklılık RED verir."""
    _degistir(agac / "icerik" / "en" / "404.md", "eslesik: tr/404.md", "eslesik: tr/index.md")
    assert any("tr/404.md: TR↔EN eşi yok/tutarsız" in h for h in d.denetle(agac)[0])


@pytest.mark.parametrize(("eski", "yeni", "beklenen"), [
    ("kaynak:\n  - AO", "kaynak: []\nx:\n  - AO", "zorunlu alan eksik/boş: kaynak"),  # M2
    ("kaynak:\n  - AO", 'kaynak: [""]\nx:\n  - AO', "kaynak/istenecek listesinde boş öğe"),  # G3
    ("kaynak:\n  - AO", 'kaynak:\n  - ""\nx:\n  - AO', "kaynak/istenecek listesinde boş öğe"),  # G3 blok biçimi
])
def test_bos_kaynak_red(agac: Path, eski: str, yeni: str, beklenen: str) -> None:
    _degistir(agac / "icerik" / "tr" / "404.md", eski, yeni)
    assert any(f"tr/404.md: {beklenen}" in h for h in d.denetle(agac)[0])


def test_bos_gerekce_red(agac: Path) -> None:
    _yonlendirme(agac, "/gizlilik/", "taslak", gerekce="")
    assert any("'/eski.html': kaynak_yol/gerekce boş" in h for h in d.denetle(agac)[0])


def _istenecek_metinden(kok: Path) -> int:
    """istenecek sayısını yaml_alt'tan bağımsız, düz metinden sayar (sayfa listesi + marka)."""
    toplam = 0
    for yol in (kok / "icerik").rglob("*.md"):
        on = yol.read_text(encoding="utf-8").split("---\n")[1]
        blok = re.search(r"^istenecek:\n((?:  - .*\n)*)", on, re.M)
        toplam += blok.group(1).count("  - ") if blok else 0
    site = (kok / "site.yaml").read_text(encoding="utf-8")
    return toplam + site.split("\nmarka:\n")[1].count("durum: istenecek")


def test_istenecek_sayaci_agactan(agac: Path) -> None:
    """M8: sayaç sabit değil; metinden sayılan = denetle = CLI raporu; +1 öğe → +1."""
    beklenen = _istenecek_metinden(KOK)
    assert d.denetle(KOK)[1] == beklenen
    cikti = subprocess.run([sys.executable, str(Path(d.__file__)), str(KOK)], capture_output=True, text=True).stdout
    assert int(re.search(r"istenecek öğe: (\d+)", cikti).group(1)) == beklenen
    _degistir(agac / "icerik" / "tr" / "index.md", "durum: taslak\n", "durum: taslak\nistenecek:\n  - ek öğe\n")
    assert d.denetle(agac)[1] == beklenen + 1 == _istenecek_metinden(agac)


def test_g10_es_yolu_normalize(agac: Path) -> None:
    """G10 (motor-1): ``en/../tr/…`` dil önekini aşamaz; ``en/./…`` aynı eşe çözülür."""
    assert d.es_yolu({"eslesik": "en/./privacy.md"}) == "en/privacy.md"
    gz = agac / "icerik" / "tr" / "gizlilik.md"
    _degistir(gz, "eslesik: en/privacy.md", "eslesik: en/../tr/gizlilik.md")
    assert any("tr/gizlilik.md: TR↔EN eşi öteki dilde değil: 'tr/gizlilik.md'" in h
               for h in d.denetle(agac)[0])
    _degistir(gz, "eslesik: en/../tr/gizlilik.md", "eslesik: en/./privacy.md")
    assert d.denetle(agac)[0] == []


def _uc_dil_agac(kok: Path, sayfa_dilleri: tuple[str, ...], durum: str) -> None:
    """``_UC_DIL`` beyanlı asgari ağaç: her sayfa ``a.md`` (aynı kimlik), ``eslesik`` öteki iki dil (liste)."""
    satir = ["alan_adi: ornek.test", "diller:"]
    for dl in _UC_DIL["diller"]:
        satir += [f"  - kod: {dl['kod']}", f"    onek: {dl['onek']}",
                  f"    varsayilan: {str(dl['varsayilan']).lower()}", f"    locale: {dl['locale']}"]
    (kok / "site.yaml").write_text("\n".join(satir) + "\n", encoding="utf-8")
    for dil in sayfa_dilleri:
        esler = "".join(f"  - {e}/a.md\n" for e in ("tr", "en", "de") if e != dil)
        ek = "istenecek:\n  - eş metni\n" if durum == "istenecek" else ""
        (kok / "icerik" / dil).mkdir(parents=True)
        (kok / "icerik" / dil / "a.md").write_text(
            f"---\nkimlik: a\ndil: {dil}\nslug: a\nbaslik: A\ndurum: {durum}\nkaynak:\n  - fikstür\n"
            f"eslesik:\n{esler}{ek}---\nmetin\n", encoding="utf-8")


@pytest.mark.parametrize(("sayfa_dilleri", "durum", "red"), [
    (("tr", "en"), "taslak", True),  # Ş4 (M14): 3 dilde yalnız bir geçerli eş yetmez
    (("tr", "en"), "istenecek", False),  # eksik dil iskeletle tamamlanır
    (("tr", "en", "de"), "taslak", False),  # tam grup: kural aşırı katı değil
])
def test_s4_uc_dilde_her_dilde_es_gerekir(tmp_path: Path, sayfa_dilleri: tuple[str, ...], durum: str,
                                          red: bool) -> None:
    """Ş4 (Sapma 3, n≥3): ``durum: taslak`` sayfanın öteki HER dilde geçerli eşi olmalı."""
    _uc_dil_agac(tmp_path, sayfa_dilleri, durum)
    hatalar = d.denetle(tmp_path)[0]
    assert sorted(h.split(":")[0] for h in hatalar) == (["en/a.md", "tr/a.md"] if red else []), hatalar
    assert all("TR↔EN eşi yok/tutarsız" in h for h in hatalar), hatalar
