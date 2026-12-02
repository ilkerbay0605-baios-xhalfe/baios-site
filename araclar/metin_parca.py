"""Ana sayfa metin parçaları (km-074 denetim Ş1): üretilmiş HTML → bölüm bölüm, belge sırasıyla görünür metin.

Metin testleri (``test_metin_tr`` / ``test_metin_en``) bu ayrıştırıcının çıktısını kaynak belgelerden test
dosyasına sabit yazılmış beklenen dizgilerle karşılaştırır; ``veri/ana_*.json`` okunmaz (totoloji olmasın).
Parça = boşluğu sadeleştirilmiş, boş olmayan metin düğümü; ``aria-label`` ve ``alt`` öznitelikleri ``@`` önekiyle
(``@aria-label=…``) aynı sırada araya girer. Baş bölümü (``bas``) yalnız ``<title>``, ``description``,
``og:title``, ``og:description`` ve ``og:image:alt`` içeriklerini taşır (teknik değerler — URL, tür, boyut — dışarıda).
Bölüm adı: ``<section>`` kimliği (yoksa ``baslik``), ``ustbant``, ``altbilgi``; ``<header>`` öncesi atlama
bağlantısı ``atla`` bölümüne düşer.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser

BAS_META = ("description", "og:title", "og:description", "og:image:alt")
OZNITELIK = ("aria-label", "alt")


def sade(metin: str) -> str:
    """Boşlukları tek boşluğa indirir, uçları kırpar."""
    return re.sub(r"\s+", " ", metin).strip()


class _Ayiklayici(HTMLParser):
    """Bölüm bölüm parça toplayıcı (varlıklar ``convert_charrefs`` ile çözülür)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.bolum = "bas"
        self.baslikta = False
        self.atla = 0
        self.parcalar: dict[str, list[str]] = {}

    def _ekle(self, parca: str) -> None:
        self.parcalar.setdefault(self.bolum, []).append(parca)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        if tag in ("script", "style"):
            self.atla += 1
        elif tag == "body":
            self.bolum = "atla"
        elif tag == "title":
            self.baslikta = True
        elif tag == "header":
            self.bolum = "ustbant"
        elif tag == "footer":
            self.bolum = "altbilgi"
        elif tag == "section":
            self.bolum = a.get("id") or "baslik"
        if tag == "meta" and (a.get("name") or a.get("property")) in BAS_META:
            self._ekle(f'@{a.get("name") or a.get("property")}={sade(a.get("content", ""))}')
        for ad in OZNITELIK:
            if a.get(ad):
                self._ekle(f"@{ad}={sade(a[ad])}")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self.atla -= 1
        elif tag == "title":
            self.baslikta = False

    def handle_data(self, data: str) -> None:
        metin = sade(data)
        if metin and not self.atla and (self.bolum != "bas" or self.baslikta):
            self._ekle(metin)


def parcalar(html: str) -> dict[str, list[str]]:
    """Bölüm adı → belge sırasıyla parça listesi."""
    ayik = _Ayiklayici()
    ayik.feed(html)
    ayik.close()
    return ayik.parcalar
