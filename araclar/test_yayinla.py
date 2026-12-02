"""yayinla bekçisi (km-074 yayın düzeni): kaynak dokunulmaz · bayat yol silinir · ilk koşu geçişi · korunan bayt.

Gerçek depoya yazılmaz: tam koşu deponun tmp kopyasında, plan kuralları yapay ağaçta sınanır.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

import yayinla
from test_uret import KOK

CALLBACK = "entegrasyon/isbasi/callback/index.html"
ESKI_KOK = ("index.html", "gizlilik.html", "en/index.html", "en/gizlilik.html", "style.css", "sitemap.xml",
            "llms.txt", "llms-full.txt", "robots.txt", "logo.png", "CNAME", CALLBACK)
GIRDI = ("araclar", "icerik", "veri", "tema", "site.yaml")
ESKI_YOL = ["logo.png", "prototip/gizlilik.html", "prototip/index.html"]  # yayinla.KALDIRILACAK (Ş4)
KORUNAN = ("CNAME", CALLBACK)  # yayından önce de sonra da kökte duran, kopyalanan dosyalar


def _ozet(kok: Path, adlar: tuple[str, ...]) -> dict[str, str]:
    """Verilen dosya/dizinlerin göreli yol → sha256 haritası."""
    sonuc = {}
    for ad in adlar:
        yollar = [kok / ad] if (kok / ad).is_file() else sorted((kok / ad).rglob("*"))
        sonuc |= {p.relative_to(kok).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in yollar if p.is_file() and "__pycache__" not in p.parts}
    return sonuc


@pytest.fixture
def depo(tmp_path: Path) -> Path:
    """Deponun yayın öncesi kopyası: kaynaklar + eski statik yayın (bildirimsiz) + eski yayında bayat bir sayfa.

    Eski yayın ve ``KALDIRILACAK`` yolları fikstürde üretilir; depo kökünün yayın öncesi ya da sonrası hâline
    (kökteki ``prototip/``, ``logo.png``, eski sayfalar, ``yayin_bildirim.json``) bağımlı değildir.
    """
    for ad in GIRDI:
        kaynak = KOK / ad
        if kaynak.is_dir():
            shutil.copytree(kaynak, tmp_path / ad, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        else:
            shutil.copy(kaynak, tmp_path / ad)
    for ad in (*ESKI_KOK, *ESKI_YOL):
        (tmp_path / ad).parent.mkdir(parents=True, exist_ok=True)
        if ad in KORUNAN:
            shutil.copy(KOK / ad, tmp_path / ad)
        else:
            (tmp_path / ad).write_bytes(f"eski statik yayın: {ad}\n".encode())
    (tmp_path / "en" / "eski").mkdir()
    (tmp_path / "en" / "eski" / "sayfa.html").write_text("bayat", encoding="utf-8")
    return tmp_path


def test_ilk_kosu_gecis_ve_kaynak_dokunulmaz(depo: Path) -> None:
    once = _ozet(depo, (*GIRDI, "CNAME", CALLBACK))
    plan = yayinla.yayinla(depo)
    assert plan.ilk_kosu and plan.sil == ["en/eski/sayfa.html", *ESKI_YOL] and plan.eski_yol == ESKI_YOL
    assert not (depo / "en" / "eski").exists() and not (depo / "prototip").exists()  # boşalan dizin de gider
    assert not (depo / "logo.png").exists()
    assert _ozet(depo, (*GIRDI, "CNAME", CALLBACK)) == once  # kaynak + korunan callback bayt bayt
    assert (depo / ".nojekyll").is_file() and (depo / "404.html").is_file()
    assert (depo / "index.html").read_bytes() == (depo / "_cikti" / "index.html").read_bytes()
    bildirim = json.loads((depo / yayinla.BILDIRIM).read_text(encoding="utf-8"))["yollar"]
    assert CALLBACK in bildirim and "logo.png" not in bildirim and yayinla.BILDIRIM not in bildirim
    assert list(bildirim) == sorted(bildirim)


def test_ikinci_kosu_bos_fark_ve_belirlenimci(depo: Path) -> None:
    yayinla.yayinla(depo)
    ilk = (depo / yayinla.BILDIRIM).read_bytes()
    plan = yayinla.yayinla(depo, kuru=True)
    assert not plan.ilk_kosu and (plan.yeni, plan.degisen, plan.sil) == ([], [], [])
    yayinla.yayinla(depo)
    assert (depo / yayinla.BILDIRIM).read_bytes() == ilk


def test_kuru_koke_yazmaz(depo: Path) -> None:
    once = _ozet(depo, ESKI_KOK)
    plan = yayinla.yayinla(depo, kuru=True)
    assert plan.degisen and plan.sil == ["en/eski/sayfa.html", *ESKI_YOL]
    assert _ozet(depo, ESKI_KOK) == once and (depo / "en" / "eski" / "sayfa.html").is_file()
    assert (depo / "prototip" / "index.html").is_file()
    assert not (depo / yayinla.BILDIRIM).exists() and not (depo / ".nojekyll").exists()


def _yapay(tmp_path: Path, cikti: dict[str, bytes], kok: dict[str, bytes], bildirim: list[str] | None) -> Path:
    for taban, dosyalar in (("_cikti", cikti), ("", kok)):
        for ad, bayt in dosyalar.items():
            (tmp_path / taban / ad).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / taban / ad).write_bytes(bayt)
    if bildirim is not None:
        (tmp_path / yayinla.BILDIRIM).write_text(json.dumps({"yollar": {y: "x" for y in bildirim}}), encoding="utf-8")
    return tmp_path


def test_bildirimdeki_bayat_silinir_kaynak_ve_bildirim_disi_kalir(tmp_path: Path) -> None:
    kok = _yapay(tmp_path, {".nojekyll": b"", "a.html": b"a"},
                 {"a.html": b"a", "b.html": b"b", "el.html": b"el", "CNAME": b"p", "icerik/x.md": b"x"},
                 ["a.html", "b.html", "CNAME", "icerik/x.md"])
    plan = yayinla.planla(kok, kok / "_cikti")
    assert plan.sil == ["b.html"] and plan.yeni == [".nojekyll"] and plan.ayni == ["a.html"]
    yayinla.uygula(kok, kok / "_cikti", plan)
    assert not (kok / "b.html").exists()
    assert all((kok / y).is_file() for y in ("el.html", "CNAME", "icerik/x.md"))


def test_s4_eski_yol_listesi_bildirimsiz_silinir_bilinmeyen_kalir(tmp_path: Path) -> None:
    """Ş4: KALDIRILACAK yolları bildirimde olmasa da silinir; liste dışı bilinmeyen dosya ve benzer ad kalır."""
    kok = _yapay(tmp_path, {".nojekyll": b""},
                 {"prototip/index.html": b"p", "prototip/alt/x.css": b"c", "logo.png": b"l", "logo.png.bak": b"b",
                  "prototipler/a.html": b"a", "el.html": b"e"}, [])
    plan = yayinla.planla(kok, kok / "_cikti")
    assert plan.sil == plan.eski_yol == ["logo.png", "prototip/alt/x.css", "prototip/index.html"]
    assert "- prototip/index.html  (kaldırılacak eski yol)" in yayinla.rapor(plan)
    yayinla.uygula(kok, kok / "_cikti", plan)
    assert not (kok / "prototip").exists() and not (kok / "logo.png").exists()
    assert all((kok / y).is_file() for y in ("logo.png.bak", "prototipler/a.html", "el.html"))


@pytest.mark.parametrize("yol", ["prototip/index.html", "logo.png"])
def test_s4_cikti_eski_yola_duserse_red(tmp_path: Path, yol: str) -> None:
    kok = _yapay(tmp_path, {".nojekyll": b"", yol: b"x"}, {}, [])
    with pytest.raises(yayinla.YayinHatasi, match="kaldırılacak eski yol"):
        yayinla.planla(kok, kok / "_cikti")


@pytest.mark.parametrize(("cikti", "iz"), [
    ({".nojekyll": b"", "tema/stil.css": b"farkli"}, "kaynak yolunu"),
    ({".nojekyll": b"", "site.yaml": b"x"}, "kaynak yolunu"),
    ({"a.html": b"a"}, ".nojekyll"),
])
def test_kaynak_cakismasi_ve_isaretsiz_red(tmp_path: Path, cikti: dict[str, bytes], iz: str) -> None:
    kok = _yapay(tmp_path, cikti, {"tema/stil.css": b"asil", "site.yaml": b"s"}, [])
    with pytest.raises(yayinla.YayinHatasi, match=iz):
        yayinla.planla(kok, kok / "_cikti")


def test_bildirimde_kacak_yol_red(tmp_path: Path) -> None:
    kok = _yapay(tmp_path, {".nojekyll": b""}, {}, ["../disari.html"])
    with pytest.raises(yayinla.YayinHatasi, match="geçersiz"):
        yayinla.planla(kok, kok / "_cikti")


def test_denetim_kirmiziysa_koke_yazilmaz(depo: Path) -> None:
    sayfa = depo / "icerik" / "tr" / "gizlilik.md"
    sayfa.write_text(sayfa.read_text(encoding="utf-8").replace("kimlik: gizlilik\n", "", 1), encoding="utf-8")
    once = _ozet(depo, ESKI_KOK)
    with pytest.raises(yayinla.YayinHatasi, match="icerik_dogrula"):
        yayinla.yayinla(depo)
    assert _ozet(depo, ESKI_KOK) == once and not (depo / yayinla.BILDIRIM).exists()


def test_cli_kuru(depo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert yayinla.main(["yayinla", "--kuru", str(depo)]) == 0
    cik = capsys.readouterr().out
    assert "ilk koşu" in cik and "- en/eski/sayfa.html" in cik and "+ .nojekyll" in cik and "kuru" in cik
    assert all(f"- {y}  (kaldırılacak eski yol)" in cik for y in ESKI_YOL)
    assert yayinla.main(["yayinla", "--bilinmez", str(depo)]) == 2
