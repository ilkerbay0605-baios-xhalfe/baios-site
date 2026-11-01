"""icerik_dogrula + yaml_alt testleri: gerçek ağaç YEŞİL, bozuk kopyalar RED (km-074 iskelet-1)."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import icerik_dogrula as d
from yaml_alt import SemaHatasi, yaml_oku

KOK = Path(__file__).resolve().parent.parent


@pytest.fixture
def agac(tmp_path: Path) -> Path:
    """Gerçek içerik ağacının tmp kopyası (gerçek ağaç hiç değişmez)."""
    for ad in ("icerik", "veri"):
        shutil.copytree(KOK / ad, tmp_path / ad)
    shutil.copy(KOK / "site.yaml", tmp_path / "site.yaml")
    (tmp_path / "tema").mkdir()
    shutil.copy(KOK / "tema" / "stil.css", tmp_path / "tema" / "stil.css")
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


def test_sayfa_yolu() -> None:
    assert d.sayfa_yolu(Path("tr/index.md")) == "/"
    assert d.sayfa_yolu(Path("en/index.md")) == "/en/"
    assert d.sayfa_yolu(Path("tr/urunler/fabrika.md")) == "/urunler/fabrika/"
    assert d.sayfa_yolu(Path("en/404.md")) == "/en/404.html"


def test_gercek_agac_yesil() -> None:
    hatalar, istenecek = d.denetle(KOK)
    assert hatalar == []
    assert istenecek > 0  # uydurma yerine istenecek işaretleri taşınır


def test_callback_w1_bekler_bos_hedef_yesil(agac: Path) -> None:
    metin = (agac / "veri" / "yonlendirmeler.yaml").read_text(encoding="utf-8")
    assert "durum: W1-bekler" in metin and 'hedef: ""' in metin
    assert d.denetle(agac)[0] == []


@pytest.mark.parametrize(("dosya", "eski", "yeni", "beklenen"), [
    ("icerik/tr/danismanlik.md", "baslik: Danışmanlık\n", "", "zorunlu alan eksik/boş: baslik"),
    ("icerik/tr/danismanlik.md", "  - kapsam - kime", "  - kapsam: kime", "dizgi olmalı"),
    ("icerik/tr/gizlilik.md", "kaynak:\n  - EV:18-19", "kaynak:\nx:\n  - EV:18-19", "zorunlu alan eksik/boş: kaynak"),
    ("icerik/tr/404.md", "durum: taslak", "durum: yayinda", "onay kaynağı yok"),
    ("icerik/tr/404.md", "dil: tr", "dil: en", "dizinle uyumsuz"),
    ("icerik/tr/404.md", "eslesik: en/404.md", "eslesik: en/yok.md", "TR↔EN eşi yok"),
    ("icerik/en/404.md", "kimlik: bulunamadi", "kimlik: baska", "TR↔EN eşi yok"),
    ("icerik/tr/index.md", "istenecek:\n  - şirket tek cümle", "x:\n  - şirket tek cümle", "istenecek listesi boş"),
    ("icerik/tr/404.md", "slug: \"404\"", "slug: dort", "dosya adıyla uyumsuz"),
    ("veri/yonlendirmeler.yaml", "hedef: /en/privacy/", "hedef: /en/yok/", "hedef sayfa yok"),
    ("veri/yonlendirmeler.yaml", "durum: W1-bekler", "durum: taslak", "hedef boş"),
    ("veri/urunler.yaml", "    ad: xhalfe\n", "", "ad/kaynak boş"),
    ("site.yaml", "kimlik: hakkinda", "kimlik: yok", "menü: sayfa yok"),
    ("site.yaml", "yol: tema/stil.css", "yol: tema/yok.css", "dosya yok"),
])
def test_bozuk_agac_red(agac: Path, dosya: str, eski: str, yeni: str, beklenen: str) -> None:
    _degistir(agac / dosya, eski, yeni)
    hatalar, _ = d.denetle(agac)
    assert any(beklenen in h for h in hatalar), hatalar


def test_en_esi_silinince_red_istenecekse_yesil(agac: Path) -> None:
    (agac / "icerik" / "en" / "404.md").unlink()
    assert any("tr/404.md: TR↔EN" in h for h in d.denetle(agac)[0])
    (agac / "icerik" / "en" / "consulting.md").unlink()  # tr/danismanlik.md durum: istenecek
    assert not any("danismanlik.md: TR↔EN" in h for h in d.denetle(agac)[0])


def test_on_bilgisiz_dosya_red(agac: Path) -> None:
    (agac / "icerik" / "tr" / "bos.md").write_text("ön bilgi yok\n", encoding="utf-8")
    assert any("bos.md: ön bilgi" in h for h in d.denetle(agac)[0])


def test_cli_rc(agac: Path) -> None:
    betik = Path(d.__file__)
    assert subprocess.run([sys.executable, str(betik), str(agac)], capture_output=True).returncode == 0
    _degistir(agac / "icerik" / "tr" / "404.md", "kaynak:\n  - AO", "kaynak: \"\"\nx:\n  - AO")
    sonuc = subprocess.run([sys.executable, str(betik), str(agac)], capture_output=True, text=True)
    assert sonuc.returncode == 1 and "HATA" in sonuc.stdout
