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

## Çerez ve izleme

Bu site çerez kullanmaz, analitik ya da izleme aracı çalıştırmaz. Site GitHub Pages üzerinde barındırılır; barındırıcı, siteyi işletmek ve korumak için erişim kayıtları (IP adresi, tarih) tutabilir.

## İletişim formu ve e-posta

Formu doldurduğunda ya da bize e-posta yazdığında şu veriler işlenir:

- **Toplanan veri:** adın, e-posta adresin, seçtiğin konu ve iletin.
- **Amaç:** talebine yanıt vermek. Pazarlama iletisi gönderilmez.
- **Alıcılar:** form arka ucu olarak Cloudflare; e-posta barındırıcısı olarak Migadu.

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

Xhalfe'yi üçüncü taraf bir hizmete (ör. bir muhasebe ya da iş yönetimi servisi) bağladığında, yetkilendirme akışından dönen kod yalnız tarayıcında alınır ve kendi bilgisayarında çalışan Xhalfe'ye iletilir. Baios bu kodu saklamaz ve kaydetmez. İlgili hizmete erişim senin makinende, senin anahtarınla gerçekleşir.

## KVKK hakların (m.11)

Kişisel verine erişme, düzeltme, silme ve işlemeye itiraz haklarını [baios@baios.dev](mailto:baios@baios.dev) adresine yazarak kullanabilirsin. Başvurun en geç 30 gün içinde yanıtlanır.

## Kullanım şartları ve sorumluluk reddi

- Xhalfe **erken sürümdür**; özellikler geliştirme aşamasındadır ve değişebilir.
- Xhalfe'nin ürettiği çıktılar (özet, taslak, analiz, hesap) **bilgilendirme amaçlıdır**; hukuki, mali ya da muhasebe danışmanlığı yerine geçmez. Mali ya da hukuki sonuç doğuran kullanımdan önce yetkili bir uzmana danış.
- Baios, Xhalfe'yi "olduğu gibi" sunar; kullanım kullanıcının sorumluluğundadır.

[Ana sayfa →](/)
