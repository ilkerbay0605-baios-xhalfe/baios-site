---
kimlik: ana
dil: tr
slug: index
baslik: "Baios fabrikası: yapay zekâyla yazılım üretimini düzene bağla"
ozet: Baios fabrikası, yapay zekâ kodlama araçlarıyla yazılım üretmeyi rollere, kurallara ve denetime bağlayan geliştirme katmanıdır.
durum: taslak
kaynak:
  - baios site_2026_12_01/icerik_emsal_basliklar.md §3 (taslaklar; terim evine göre düzeltildi)
  - baios agents/BAIOS_NEDIR.md §1.4 TERİM EVİ 2026-12-01 (Baios = şirket + Baios fabrikası; Xhalfe = ürün)
  - baios site_2026_12_01/SENTEZ_SITE_2026_12_01.md §10-§12 (İlker kararları S-1…S-6)
  - KM brif km-074 site dönüşü 2026-12-02 (Kontrol Merkezi başlığı, iki çağrı, form)
  - baios posta 20261201T2231Z-baios-a45286a7 (Xhalfe «bugün prototip» cümlesi TEYİT)
eslesik: en/index.md
sablon: ana
sira: 1
menu: Ana sayfa
---

Baios bir teknoloji şirketidir. Ürünü Baios fabrikası, yapay zekâ kodlama araçlarıyla yazılım üretmeyi bir düzene bağlar: işi uzman rollere böler, kuralları koda bağlar, her kapanışı denetler. Kurulum paketi henüz yok; bugün iki yol var: erken erişim listesine katılmak ya da bize yazıp birlikte kurmak.

<!-- cta -->

## Baios nedir? {#nedir}

Baios fabrikası, yapay zekâ kodlama araçlarıyla yazılım üretmeyi bir düzene bağlayan geliştirme katmanıdır. İş tek bir asistana bırakılmaz. Uzman roller, her biri kendi yetki sınırıyla, altı fazlı bir döngüde çalışır: analiz, etki analizi, plan, geliştirme, test, gözden geçirme.

<!-- not: Teknik dilde bu tür bir katmana harness denir. -->

Kurallar yazıda kalmaz, koda bağlanır. Kural ihlal edilirse iş kayda geçmez. Baios fabrikası kodlama araçlarının yerini almaz; onların yanında çalışan disiplin katmanıdır.

## Neden Baios fabrikası? {#neden}

Yapay zekâ kodu hızla üretir. Zor olan, kodu aylar boyunca bozulmadan ve iddiaları doğrulanabilir hâlde tutmaktır.

- Her kapanış tek bir geçti/kaldı kapısından geçer.
- Bir kural yazıldığında, kuralı bilerek bozup kapının gerçekten kızardığı da sınanır.
- Bağımsız denetim rolü üreten role değil yönetime rapor verir ve değişiklik yapma yetkisi yoktur.
- Dürüstlük de ölçülür: «kod var» ile «canlı çalışıyor» ayrı tutulur.

**Hedef:** başka ekiplerin Baios fabrikasını kendi projelerinde kullanması. Bugün bu mümkün değil.

## Sıfırdan kurmak mı, Baios fabrikasını kullanmak mı? {#sifirdan-mi}

Yapay zekâ kodlama araçları güçlü bir temel sunar. Üstüne kural, rol, denetim ve süreklilik düzenini kurmak ise ayrı bir iştir.

Baios bu düzeni Xhalfe'yi geliştirirken kurdu ve kullanıyor: kayıt öncesi otomatik kontroller, kapanış kapıları, nöbet devri dosyası, rollerin birikimli uzmanlık defterleri. Sıfırdan kuran ekip bu yolu kendi deneyimiyle yürür.

**Hedef:** Baios fabrikasını kullanan ekibin sınanmış bir düzenle başlaması.

## Baios'u nasıl kurarsın? {#kurulum}

Bugün Baios fabrikası Baios'un kendi ortamlarında çalışıyor; ayrı bir kurulum paketi yok.

**Hedef:** Baios fabrikasını kendi ortamına kurabilmen. Kurulum yolu ancak canlı kanıtla sınandığında yayımlanır.

Şimdilik iki yol var: erken erişim listesine katıl ya da bize yaz, kurulumu birlikte yapalım. İkisi de aşağıdaki [iletişim formundan](#iletisim) başlar.

## Baios Kontrol Merkezi: bütün ortamlarını ve altyapını tek yerden izle ve yönet {#kontrol-merkezi}

Baios Kontrol Merkezi, Baios fabrikasının ortamlarının üstünde durur. Sunucuları, erişimi, yedekleri ve ortamların yaşam döngüsünü tek yerden yönetir; ortamların sağlığını ölçer, öneri sunar ve rapor verir. Ortama kural koymaz; sunucu ve servis değişiklikleri insan onayından geçer.

Bugün Baios'un kendi ortamlarında çalışıyor; dışarıya kurulum hedeftir.

## Referans proje: Xhalfe {#xhalfe}

Xhalfe, Baios fabrikasıyla geliştirilen referans projedir; bugün prototip aşamasındadır, düzenli kullanıcısı ve geliri yoktur. LLM'den bağımsız semantik bir kabuktur; kullanıcının kendi ortamında çalışır.

<!-- xhalfe-gorsel -->

## İletişim {#iletisim}

Erken erişim listesine katılmak, Baios fabrikasını birlikte kurmak ya da başka bir konu için formu doldur ya da [baios@baios.dev](mailto:baios@baios.dev) adresine yaz.

<!-- form -->
