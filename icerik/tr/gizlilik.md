---
kimlik: gizlilik
dil: tr
slug: gizlilik
baslik: "Gizlilik & Kullanım"
ozet: KVKK aydınlatma, gizlilik politikası, kullanım şartları ve sorumluluk reddi.
durum: taslak
kaynak:
  - EV:18-19, EV:36-39 (mevcut gizlilik.html metni, 2026-10-22; taşındı, yalnız MD artıkları temizlendi)
  - KR:298 S4 a (veri sorumlusu İlker + hukuk teyidi)
  - AO:§1 P7
eslesik: en/privacy.md
sablon: metin
sira: 6
menu: Gizlilik
guncelleme: 2026-10-22
istenecek:
  - S4 a hukuk teyidi durumu (AO:§1 istenecek 5)
  - metindeki "BAIOS" ürün anlamında (asistan); KR:298 tasnifine göre güncel ad ve metin (süreç sahibi baios/İlker)
  - callback cümlesi ("bağlantı (callback) sayfası") KR:293 sonrası (callback baios.dev'den çıkar) güncel mi
---

Son güncelleme: 2026-10-22 · Erken sürüm.

## Veri Sorumlusu

baios.dev İlker Bayraktar tarafından yürütülmektedir. İletişim: **gdpr@baios.dev**
(İletişim ve KVKK başvuruları bu adresten yapılır.)

## Çerez ve İzleme

**Bu site çerez kullanmaz, analitik/izleme aracı çalıştırmaz.** Ziyaretiniz
sırasında reklam/profilleme amaçlı veri toplanmaz. Sunucu erişim kayıtları
(IP, tarih) yalnızca güvenlik ve teknik işletim için tutulabilir.

## Toplanan Kişisel Veri

Yalnızca **kendi isteğinizle ilettiğiniz** veriyi işleriz:

- **İletişim / erken-test başvurusu:** Bize e-posta gönderdiğinizde adres ve
  içeriğiniz, talebinizi yanıtlamak amacıyla işlenir (KVKK m.5/2-c ve m.5/2-f).

## Yerelde Ne Saklanıyor

BAIOS **kendi bilgisayarınızda** çalışır. Aşağıdakiler `~/.baios/` içinde,
**yalnızca sizin okuyabileceğiniz** izinlerle (`0600`) tutulur;
**işi yaparken gereken kısım (sizi tanıması için gerekenler dahil), yalnızca o sırada, seçtiğiniz model sağlayıcısına gönderilir**:

| Ne | Örnek | Nerede |
|---|---|---|
| **Kimlik bilgileriniz** | ad, e-posta adresi, görünen ad | `config.json`, `profiles/` |
| **Tercihleriniz** | dil, üslup, bildirim kanalı, ses | `config.json`, `profiles/` |
| **İşiniz** | takvim, yapılacaklar, notlar, sohbet geçmişi | `*.db`, `context/` |
| **Erişim anahtarlarınız** | servis anahtarları, bağlantı token'ları | **şifreli kasa** (`vault.enc`) |

Erişim anahtarları **şifreli kasada** tutulur; kimlik ve tercih bilgileri düz metindir —
çünkü asistanın sizi tanıması için onları okuyabilmesi gerekir. Bunlar bilgisayarınızda
saklanır; işi yaparken gereken kısım (sizi tanıması için gerekenler dahil) yalnızca o
sırada seçtiğiniz sağlayıcıya gider.

**Silme:** kimlik bilgilerinizi istediğiniz an kalıcı olarak silebilirsiniz
(`DELETE /api/profile/identity`); tercihleriniz ve işiniz korunur. Öğrenilen kişisel
bilgiler, sohbet geçmişi ve çıkarımlar için de ayrı silme uçları vardır
(`/api/profile/facts`, `/api/profile/conversations`, `/api/profile/learns`).

Bu silme işlemleri bugün **yerel API üzerinden** yapılır; tek-tıkla arayüz düğmesi
henüz eklenmedi.

Bulut/çok-kullanıcılı bir kuruluma geçilirse bu bölüm yeniden değerlendirilir.

## Üçüncü-Taraf Entegrasyon Bağlantıları

BAIOS'u üçüncü-taraf bir hizmete bağladığınızda (ör. bir muhasebe ya da iş
yönetimi servisi), yetkilendirme akışından dönen erişim/yetki bilgisi (ör. bir
`code` veya anahtar) **yalnızca tarayıcınızda** alınır ve **kendi bilgisayarınızda
çalışan yerel BAIOS uygulamanıza** iletilir. **Bu veri baios.dev sunucularında
saklanmaz, kaydedilmez, üçüncü tarafa aktarılmaz.** İlgili hizmete erişim sizin
makinenizde, sizin anahtarınızla gerçekleşir; bu işlemede veri sorumlusu, kendi
verisini işleyen kullanıcı olarak sizsiniz. Her entegrasyonun bağlantı (callback)
sayfasında o entegrasyona özel kısa bir aydınlatma da gösterilir.

## KVKK Haklarınız (m.11)

Kişisel verinize erişme, düzeltme, silme ve işlemeye itiraz haklarınızı
**gdpr@baios.dev** üzerinden kullanabilirsiniz.

## Kullanım Şartları & Sorumluluk Reddi

- BAIOS **erken sürümdür**; özellikler geliştirme aşamasındadır ve değişebilir.
- BAIOS'un ürettiği çıktılar (özet, taslak, analiz, hesap) **bilgilendirme
  amaçlıdır**; hukuki, mali veya muhasebe danışmanlığı yerine geçmez. Mali/hukuki
  sonuç doğuran kullanımlardan önce yetkili bir uzmana danışın.
- Yazılım "olduğu gibi" sunulur; kullanım kullanıcının sorumluluğundadır.

[Ana sayfa →](/)
