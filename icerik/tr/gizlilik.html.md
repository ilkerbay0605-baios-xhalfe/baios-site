---
kimlik: gizlilik
dil: tr
slug: gizlilik.html
baslik: Gizlilik ve Kullanım
ozet: Baios Teknoloji Limited Şirketi gizlilik ve aydınlatma metni, Xhalfe'nin yerelde sakladıkları, kullanım şartları.
durum: taslak
kaynak:
  - baios site_2026_12_01/kvkk_SENTEZ_2026_12_01.md §1 sonuç cümlesi + §2 düzeltme listesi
  - baios site_2026_12_01/kvkk_mevcut_kabuller_envanteri.md (K1, K4, K8, K13, K15-K20)
  - İlker 2026-12-02 (KM brif değişikliği; unvan Baios Teknoloji Limited Şirketi, adres Gaziantep, Türkiye)
  - baios posta 20261201T2231Z-baios-a45286a7 (km-074 hukuk hükmü; madde 1, 2, 3, 5, 7 cümleleri kelimesi kelimesine)
  - EV:18-19, EV:36-39 (önceki gizlilik.html metni, 2026-10-22; "Yerelde Ne Saklanıyor" tablosu oradan)
eslesik: en/gizlilik.html.md
sablon: metin
sira: 6
menu: Gizlilik
guncelleme: 2026-12-02
---

Son güncelleme: 2026-12-02

## Veri sorumlusu

Veri sorumlusu **Baios Teknoloji Limited Şirketi**'dir (Gaziantep, Türkiye). İletişim ve KVKK başvuruları için: [baios@baios.dev](mailto:baios@baios.dev)

Xhalfe senin ortamında çalışır; Baios'un sunucusu yoktur. Kurduğun kanallar (LLM, Telegram, muhasebe, arama) verini o sağlayıcıya senin anahtarınla taşır. Baios yalnız bu siteyi ziyaretinde ve bizimle iletişiminde oluşan veriden sorumludur.

Baios fabrikasını kendi ortamınıza kurduğunuzda orada işlenen kişisel verilerin veri sorumlusu sizsiniz. Baios Teknoloji bu verilere erişmez, bu veriler bakımından veri sorumlusu ya da veri işleyen değildir. Kurduğunuz dil modeli sağlayıcısına giden veriyi siz seçersiniz; yurt dışı sağlayıcı seçerseniz veri yurt dışına gider.

## Çerez ve izleme

Bu site çerez kullanmaz, analitik ya da izleme aracı çalıştırmaz. Site GitHub Pages üzerinde barındırılır; barındırıcı, siteyi işletmek ve korumak için erişim kayıtları (IP adresi, tarih) tutabilir.

## İletişim formu ve e-posta

Form üzerinden ilettiğiniz ad, e-posta, konu ve ileti, yalnız talebinize yanıt vermek amacıyla ve KVKK m.5/2-f (veri sorumlusunun meşru menfaati) hukuki sebebine dayanarak işlenir; pazarlama için kullanılmaz.

Form iletileri Cloudflare (ABD) altyapısı üzerinden iletilir ve e-posta barındırıcımız Migadu-Mail GmbH (İsviçre) sunucularında saklanır.

Form iletileri, talebiniz sonuçlandıktan sonra en çok 2 yıl saklanır ve sonra silinir.

## Yerelde ne saklanıyor

Xhalfe **kendi bilgisayarında** çalışır. Aşağıdakiler `~/.baios/` içinde, **yalnız senin okuyabileceğin** izinlerle (`0600`) tutulur. İşi yaparken gereken kısım (seni tanıması için gerekenler dahil) yalnız o sırada, seçtiğin model sağlayıcısına gönderilir.

| Ne | Örnek | Nerede |
|---|---|---|
| **Kimlik bilgilerin** | ad, e-posta adresi, görünen ad | `config.json`, `profiles/` |
| **Tercihlerin** | dil, üslup, bildirim kanalı, ses | `config.json`, `profiles/` |
| **İşin** | takvim, yapılacaklar, notlar, sohbet geçmişi | `*.db`, `context/` |
| **Erişim anahtarların** | servis anahtarları, bağlantı belirteçleri | **şifreli kasa** (`vault.enc`) |

Erişim anahtarları şifreli kasada tutulur; kimlik ve tercih bilgileri düz metindir, çünkü asistanın seni tanıması için onları okuyabilmesi gerekir.

**Silme:** kimlik bilgilerini istediğin an kalıcı olarak silebilirsin (`DELETE /api/profile/identity`); tercihlerin ve işin korunur. Öğrenilen kişisel bilgiler, sohbet geçmişi ve çıkarımlar için ayrı silme uçları vardır (`/api/profile/facts`, `/api/profile/conversations`, `/api/profile/learns`). Bu silme işlemleri bugün yerel API üzerinden yapılır; arayüzde tek tıklık düğme henüz yok.

## Üçüncü taraf bağlantıları

Xhalfe'yi üçüncü taraf bir hizmete (ör. bir muhasebe ya da iş yönetimi servisi) bağladığında, ilgili hizmete erişim senin makinende, senin anahtarınla gerçekleşir.

İşbaşı yetkilendirme dönüşü, GitHub Pages (ABD) üzerinden sunulan statik bir sayfadan geçer; yetkilendirme kodu bu sayfadan yalnız kendi tarayıcınıza iletilir, Baios bu kodu kaydetmez; GitHub'ın kendi erişim kayıtları GitHub gizlilik politikasına tabidir.

## KVKK hakların (m.11)

Kişisel verine erişme, düzeltme, silme ve işlemeye itiraz haklarını [baios@baios.dev](mailto:baios@baios.dev) adresine yazarak kullanabilirsin. Başvurun en geç 30 gün içinde yanıtlanır.

## Kullanım şartları ve sorumluluk reddi

- Xhalfe **erken sürümdür**; özellikler geliştirme aşamasındadır ve değişebilir.
- Xhalfe'nin ürettiği çıktılar (özet, taslak, analiz, hesap) **bilgilendirme amaçlıdır**; hukuki, mali ya da muhasebe danışmanlığı yerine geçmez. Mali ya da hukuki sonuç doğuran kullanımdan önce yetkili bir uzmana danış.
- Baios, Xhalfe'yi "olduğu gibi" sunar; kullanım kullanıcının sorumluluğundadır.

[Ana sayfa →](/)
