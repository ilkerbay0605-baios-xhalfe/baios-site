"""km-074 denetim Ş1: TR ana sayfa görünür metni kaynağa sabitli (``veri/ana_tr.json`` OKUNMAZ).

Beklenen dizgiler baios kaynak belgelerinden bu dosyaya elle sabitlendi (ayna ``aynalar/baios`` f28056e4
``agents/cycles/URUN-BANA-ANLAT-1/site_2026_12_01/``): DS = ``design_system_1_0/components/<Bileşen>/preview.html``
(TR otorite) · PD = ``kimlik_patron_doldurur_2026_12_02.md`` · bes_baslik = ``bes_baslik_yerlesim_2026_12_02.md`` ·
TEYİT = posta 51c0bc24 (sıfırdan-mı metni, baios-site 3ee63c6) · baios onayı = posta 86bb8ff5 (12-02 metin onayı:
kaynakta birebir olmayan satırlar «uygun», çelişki kararları ve A#6; satırında ``# baios onayı 86bb8ff5`` notu).
Karşılaştırma bölüm bölüm, belge sırasıyla TAM eşitliktir (``metin_parca``): tek sözcük, etiket takası, rol
değişimi kırmızı.
Metin bilerek değişirse kaynak belge + bu sabit birlikte güncellenir.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from metin_parca import parcalar
from test_site_donusu import _sayfa
from test_uret import cikti  # noqa: F401 (pytest fikstürü adıyla kaydedilir)

SAYFA = "index.html"
BEKLENEN: dict[str, list[str]] = {
    "bas": [
        # <title> = h1 + « — Baios» üretici kalıbı (uret); description/og = DS BaslikBlogu h1 + metin;
        # og:image:alt = DS SosyalGorsel
        "Hızlı yazmak kolay. Bozulmadan sürdürmek iş. — Baios",
        "@description=Kod artık hızlı üretiliyor. Zor olan, aylar sonra da çalışan ve her iddiası doğrulanabilen "
        "yazılım. Baios Fabrika bu düzeni kendi ürününü geliştirirken kurdu ve her gün kullanıyor.",
        "@og:description=Kod artık hızlı üretiliyor. Zor olan, aylar sonra da çalışan ve her iddiası doğrulanabilen "
        "yazılım. Baios Fabrika bu düzeni kendi ürününü geliştirirken kurdu ve her gün kullanıyor.",
        "@og:title=Hızlı yazmak kolay. Bozulmadan sürdürmek iş.",
        "@og:image:alt=Baios logosu, «Önce düzen, sonra hız.» sloganı ve tanım cümlesi",
    ],
    "atla": [
        # atlama bağlantısı: kaynak yok (A11)
        "İçeriğe geç",  # baios onayı 86bb8ff5 B#11 uygun
    ],
    "ustbant": [
        # DS UstBant preview.html: logo/nav/dil aria-label, menü (Sorun…Xhalfe), dil anahtarı «EN», CTA
        "@aria-label=Baios, sayfa başı", "@aria-label=Bölümler", "Sorun", "Düzen", "Döngü", "Kanıt", "Güven",
        "Xhalfe", "@aria-label=English", "EN", "Erken erişim listesi",
    ],
    "baslik": [
        # DS BaslikBlogu preview.html (üst, h1, metin, kanıt satırları, iki CTA) + PD P-6 · h3 =
        # bes_baslik_yerlesim 1. başlık
        "Baios Fabrika", "Hızlı yazmak kolay. Bozulmadan sürdürmek iş.",
        "Kod artık hızlı üretiliyor. Zor olan, aylar sonra da çalışan ve her iddiası doğrulanabilen yazılım. Baios "
        "Fabrika bu düzeni kendi ürününü geliştirirken kurdu ve her gün kullanıyor.", "Baios nedir?",
        "Uzman roller, altı fazlı döngü, tek geçti/kaldı kapısı", "kaynak: rol dosyaları ve döngü süreci belgesi",
        "Başka bir ekipte kurulum", "[HEDEF]", "Erken erişim listesi", "Birlikte kuralım",
    ],
    "sorun": [
        # DS SorunBlogu preview.html (üst, h2, giriş) · satırlar = PD P-1 (üç bozulma örneği + etiket)
        "Sorun", "Hız geldi. Kalıcılık kendiliğinden gelmedi.",
        "Kod artık hızlı üretiliyor. Zor olan, yazılımı aylarca bozulmadan ve iddialarını doğrulanabilir tutmak.",
        "Bir yetenek listesi ile onu çalıştıran kod birbirinden habersiz ayrıştı; fark ancak tek doğruluk kaynağı "
        "kurulup sayım yapıldığında görüldü.", "kaynak: döngü geçmişi defteri",
        "Testler eski sayıyı ezberlemişti; liste değişirken testler yeşil kalmaya devam etti, bozulmayı kimse "
        "duymadı.", "kaynak: döngü geçmişi defteri",
        "Yeni bir adım türü akışa eklendi ama onu yürüten dal yazılmadı; «bilinmeyen tip» hatası aynı türden beşinci "
        "kaymada fark edildi.", "kaynak: döngü geçmişi defteri",
    ],
    "duzen": [
        # DS RolListesi preview.html (üst, h2, giriş+etiket, 14 rol) · h3'ler = bes_baslik_yerlesim 2./3./4. başlık
        # · sıfırdan-mı paragrafları = TEYİT (posta 51c0bc24; baios-site 3ee63c6 icerik/tr/index.md) · DS
        # KontrolMerkezi
        "Düzen", "İş tek bir asistana bırakılmaz.", "Neden Baios Fabrika'yı kullanmalısın?",
        "Uzman roller, her biri kendi yetki sınırıyla, altı fazlı bir döngüde çalışır.", "kaynak: rol dosyaları",
        "Patron", "İşi açar, rolleri sırayla çağırır, tek karar yeridir; kod yazmaz.", "Ürün Yöneticisi",
        "Neyin önce, neyin kapsam dışı olduğuna karar verir.", "Proje Yöneticisi",
        "Yol haritasını ve bileşen sağlığını izler; hiçbir parça bakımsız kalmaz.", "Sistem Mimarı",
        "Yeni parçanın nereye oturacağına kod yazılmadan önce karar verir.", "Etki Analisti",
        "Bir değişikliğin neyi kıracağını kod öncesi kanıtla ölçer.", "Değişiklik Yönetimi Uzmanı",
        "Kabul kriterli, tek halkaya hapsedilmiş plan yazar ve kapsamı bekler.", "Geliştirici",
        "Planın kod karşılığını ve testini yazar.", "UX Geliştirici",
        "Arayüzü, akışı ve kullanıcıya görünen metinleri yazar.", "Test Mühendisi",
        "Test yeterliliğini, kaçan test sınıflarını ve kararsız testleri bulur.", "Denetim",
        "Bitmiş işi beş eksende bağımsız değerlendirir; üretene değil yönetime rapor eder, değiştirme yetkisi yoktur.",
        "Araştırmacı",
        "Dış kaynakları katman katman doğrular; bulguyu olgu, çıkarım ya da spekülasyon etiketiyle yazar.",
        "Olay Yöneticisi", "Kullanıcı geri bildirimini ve arızayı değerlendirir, yeni döngüyü başlatır.",
        "İçerik Sorumlusu", "Sitedeki ve dış mecradaki bütün metnin taslağını üretir; yayınlamaz.",
        "Alan Analistleri",
        "Altı ürün alanının her biri için bir uzman iş analisti; derinleşme ve etki değerlendirmesi yapar.",
        "Sıfırdan harness kurmak ya da Baios'u kullanmak",
        # baios onayı 86bb8ff5 çelişki 1: açıklama alt satırı («harness» tekrar edilmez)
        "yapay zekâ kodlama araçlarını düzen içinde çalıştıran kurallar ve kapılar bütünü",
        "Yapay zekâ kodlama araçları temeli verir. Üstüne kural, rol, denetim ve süreklilik düzenini kurmak ise "
        "ayrı bir iştir.",  # baios onayı 86bb8ff5 çelişki 2: TEYİT revize («güçlü» çıktı)
        "Baios bu düzeni Xhalfe'yi geliştirirken kurdu ve kullanıyor: kayıt öncesi otomatik kontroller, kapanış "
        "kapıları, nöbet devri dosyası, rollerin birikimli uzmanlık defterleri. Sıfırdan kuran ekip bu yolu kendi "
        "deneyimiyle yürür.", "Hedef:", "Baios Fabrika'yı kullanan ekibin sınanmış bir düzenle başlaması.",
        "Baios Kontrol Merkezi ile bütün altyapı ve ortamlarını kolayca yönetirsin",
        "Baios Fabrika'nın bir bileşenidir ve Baios Fabrika'yla birlikte senin ortamına kurulur. Üretim ortamını "
        "ve ilgili altyapıyı izler ve yönetir: her ortamın sağlığı ölçülür, öneri sana gelir, karar sende kalır. "
        "Hiçbir depoya kendiliğinden yazmaz.", "Baios şirketi senin Kontrol Merkezini uzaktan izlemez.",
        "Birden çok projeyi tek Kontrol Merkezinden izlemek", "[HEDEF]",
    ],
    "dongu": [
        # DS DonguSemasi preview.html (üst, h2, giriş, etiket, altı faz: no · ad · rol · açıklama, kapı)
        "Döngü", "Altı faz, tek geçti/kaldı kapısı.",
        "Her fazın bitişi deftere yazılır; eksik faz sonraki fazı kilitler.", "kaynak: döngü süreci belgesi", "1",
        "Analiz", "Etki Analisti", "Sorunun kökü ve olgular.", "2", "Etki analizi", "Etki Analisti",
        "Kod öncesi kırılma alanı: testler, belgeler, riskler.", "3", "Plan", "Değişiklik Yönetimi Uzmanı",
        "Kapsam ve kabul kriterleri.", "4", "Geliştir", "Geliştirici", "Arayüzde UX Geliştirici.", "5", "Test",
        "Test Mühendisi", "Mutlu yol, sınır durumları, hata yolu, uçtan uca.", "6", "Gözden geçir", "Denetim",
        "Bağımsız değerlendirme, kayıt ve kapanış.", "Tek geçti/kaldı kapısı",
        "Kapı altıncı fazda, kapanışta durur: bütün zorunlu kontroller yeşil değilse döngü kapanamaz.",
        "Aynı kapının kısa hâli her kayıt öncesi kendiliğinden koşar; kural ihlal edilirse iş kayda geçmez.",
    ],
    "kanit": [
        # DS KanitSatirlari preview.html (üst, h2, giriş, Kanıt 1-12 cümle + etiket, not) · 12. etiket = PD
        # P-4 §P9 düzeltmesi
        "Kanıt", "Her iddianın yanında kaynağı.", "Kaynağı gösterilemeyen cümle hedef diye işaretlenir.",
        "İş tek bir asistana bırakılmaz; uzman roller, her biri kendi yetki sınırıyla, altı fazlı bir döngüde "
        "çalışır.", "kaynak: rol dosyaları ve döngü süreci belgesi",
        "Kurallar yazıda kalmaz, koda bağlanır; kural ihlal edilirse iş kayda geçmez.",
        "kaynak: kapanış kapısı betiği ve kayıt öncesi kancalar", "Her kapanış tek bir geçti/kaldı kapısından geçer.",
        "kaynak: döngü süreci belgesi §6b",
        "Bir kural yazıldığında, onu bozup kapının gerçekten kızardığı da sınanır.", "kaynak: kural referansı §P40",
        "Bağımsız denetim rolü üreten role değil yönetime rapor verir; değişiklik yapma yetkisi yoktur.",
        "kaynak: denetim rol dosyası",
        "“Kod var” ile “canlı çalışıyor” ayrı tutulur; canlı kanıtı olmayan iş bitmiş sayılmaz.",
        "kaynak: kural referansı §V16 ve kapanış kanıt belgeleri",
        "Her rolün birikimli uzmanlık defteri vardır; öğrenilen ders bir sonraki döngüye taşınır.",
        "kaynak: rol uzmanlık dizinleri",
        "Baios Fabrika bu düzeni kendi ürününü geliştirirken kurdu ve her gün yaşıyor.",
        "kaynak: döngü geçmişi defteri",
        "Baios Fabrika'yı kendi projende kurabilirsin. Ayrı kurulum paketi yok; erken erişim için yaz.", "[HEDEF]",
        "Baios Fabrika birden çok kodlama aracıyla çalışır.", "[HEDEF]",
        "Birden çok projeyi tek Kontrol Merkezinden izle.", "[HEDEF]",
        "Xhalfe yerel modelle kendi makinende çalışır.", "kaynak: açılış protokolü belgesi, kural 7 (P9)", "[HEDEF]",
        "Belgeler erken erişimde isteyene gösterilir: baios@baios.dev",
    ],
    "guven": [
        # DS GuvenBlogu preview.html (üst, h2, güven cümlesi, not, «Gizlilik» bağlantısı)
        "Güven", "Baios'un sunucusu yoktur.",
        "Baios Fabrika ve Xhalfe senin ortamında çalışır; Baios'un sunucusu yoktur. Kurduğun kanallar verini o "
        "sağlayıcıya senin anahtarınla taşır. Baios yalnız bu siteyi ziyaretinde ve bizimle iletişiminde oluşan "
        "veriden sorumludur.",
        "Kontrol Merkezi de senin ortamına kurulur. Baios şirketi senin Kontrol Merkezini uzaktan izlemez.",
        "Gizlilik",
    ],
    "xhalfe": [
        # DS ReferansSeridi preview.html (logo alt, üst, güçlü cümle, metin, bağlantı)
        "@alt=Xhalfe", "Baios ile geliştirilen referans proje", "Xhalfe, dil modelinden bağımsız semantik kabuk.",
        "Baios Fabrika üzerinde geliştirildi. Bu sayfada anlatılan düzenin her gün çalıştığı yer burası.",
        "Geliştirme kaydına bak",
    ],
    "iletisim": [
        # DS IletisimBlogu preview.html (h2, iki kart + CTA, adres, güven cümlesi + «Gizlilik») · h3 + metin
        # = bes_baslik_yerlesim 5. başlık
        "İletişim", "Baios'u nasıl kurarsın?",
        "Baios Fabrika erken erişim dönemindedir; ayrı kurulum paketi yoktur. Erken erişim listesine yazıl ya da "
        "birlikte kuralım.", "Erken erişim listesi",
        "Baios Fabrika şu an ayrı bir kurulum paketi olarak dağıtılmıyor. Hazır olduğunda haber almak için bir "
        "e-posta yeter.", "Erken erişim listesi", "Birlikte kuralım",
        "Kendi geliştirme düzenini kuracak geliştirici ve küçük ekip için. Düzen senin deponda, birlikte kurulur.",
        "Birlikte kuralım", "baios@baios.dev",
        "Baios Fabrika ve Xhalfe senin ortamında çalışır; Baios'un sunucusu yoktur. Kurduğun kanallar verini o "
        "sağlayıcıya senin anahtarınla taşır. Baios yalnız bu siteyi ziyaretinde ve bizimle iletişiminde oluşan "
        "veriden sorumludur.",
        "Gizlilik",
    ],
    "altbilgi": [
        # slogan = DS SosyalGorsel/README · «Gizlilik» = DS GuvenBlogu bağlantı etiketi (altbilgi yeri DS'de
        # yok, bilgi)
        # baios onayı 86bb8ff5 B#16 uygun (son ayraçtan sonra gizlilik bağlantısı var)
        "Önce düzen, sonra hız.", "Baios · 2026 ·", "Gizlilik",
    ],
}


@pytest.mark.parametrize("bolum", list(BEKLENEN))
def test_ana_sayfa_metni(cikti: Path, bolum: str) -> None:
    """Bölümün görünür metni (öznitelikler dahil) belge sırasıyla beklenenle aynı."""
    assert parcalar(_sayfa(cikti, SAYFA)).get(bolum) == BEKLENEN[bolum]


def test_bolum_listesi_tam(cikti: Path) -> None:
    """Sabitlenmemiş bölüm kalmaz: sayfadaki bölümler = beklenen bölümler (aynı sıra)."""
    assert list(parcalar(_sayfa(cikti, SAYFA))) == list(BEKLENEN)


@pytest.mark.parametrize("sayfa, satir", [
    ("index.html", "<p><strong>Hedef:</strong> Baios Fabrika'yı kullanan ekibin sınanmış bir düzenle başlaması.</p>"),
    ("en/index.html", "<p><strong>Target:</strong> a team that uses the Baios factory starting from a tested "
                      "order.</p>"),
])
def test_s5_sifirdan_hedef_kalin(cikti: Path, sayfa: str, satir: str) -> None:
    """Ş5: TEYİT metnindeki «**Hedef:**» / «**Target:**» kalın biçimi (posta 51c0bc24; 3ee63c6 icerik/*/index.md)."""
    html = _sayfa(cikti, sayfa)
    bolum = html[html.index('<h3 id="sifirdan-mi">'):html.index('<div class="baios-km">')]
    assert bolum.count("<p>") == 3 and bolum.rstrip().endswith(satir)
