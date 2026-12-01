/* baios.dev iletişim formu istemcisi (km-074 site dönüşü). Dış kaynak yok; satır içi betik yok.
   Sözleşme (uç: form[data-uc], site.yaml form.uc):
     İstek : POST <uc>, Content-Type: application/json, credentials: omit
             gövde {"ad": str, "eposta": str, "konu": "erken-erisim"|"birlikte-kuralim"|"diger",
                    "ileti": str, "dil": "tr"|"en"}  — tuzak alanı (web_sitesi) GÖNDERİLMEZ.
     Yanıt : 2xx → data-basari (form sıfırlanır) · 400/422 → data-alan · 429 → data-cok
             · başka durum ya da ağ hatası → data-hata (e-posta adresini söyler).
     Tuzak : web_sitesi doluysa istek atılmaz, başarı iletisi gösterilir.
   Form `hidden` gelir; fetch varsa açılır. JS yoksa <noscript> e-posta yolunu gösterir. Sonuç
   iletisi .durum (role=status, aria-live=polite) içine yazılır. */
(function () {
  "use strict";
  var form = document.querySelector("form.form[data-uc]");
  if (!form || typeof window.fetch !== "function") { return; }
  var durum = form.querySelector(".durum");
  var dugme = form.querySelector("button[type=submit]");
  var konu = form.querySelector("select[name=konu]");
  form.hidden = false;

  Array.prototype.forEach.call(document.querySelectorAll("a[data-konu]"), function (a) {
    a.addEventListener("click", function () {
      if (konu) { konu.value = a.getAttribute("data-konu"); }
    });
  });

  function yaz(anahtar) { durum.textContent = form.getAttribute("data-" + anahtar) || ""; }
  function deger(ad) { var o = form.elements[ad]; return o ? String(o.value).trim() : ""; }

  form.addEventListener("submit", function (olay) {
    olay.preventDefault();
    if (deger("web_sitesi") !== "") { yaz("basari"); form.reset(); return; }
    var govde = { ad: deger("ad"), eposta: deger("eposta"), konu: deger("konu"),
                  ileti: deger("ileti"), dil: form.getAttribute("data-dil") || "" };
    dugme.disabled = true;
    yaz("bekle");
    window.fetch(form.getAttribute("data-uc"), {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(govde), credentials: "omit", mode: "cors"
    }).then(function (yanit) {
      if (yanit.ok) { yaz("basari"); form.reset(); }
      else if (yanit.status === 400 || yanit.status === 422) { yaz("alan"); }
      else if (yanit.status === 429) { yaz("cok"); }
      else { yaz("hata"); }
    }, function () { yaz("hata"); }).then(function () { dugme.disabled = false; });
  });
})();
