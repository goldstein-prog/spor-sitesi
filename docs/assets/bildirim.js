// Maç bildirimleri: yalnız bildirim destekli Android uygulamasında çalışır (MacBildirim eklentisi).
// Takip listesi bu telefonda durur; abonelik doğrudan telefondan Firebase konusuna yapılır, sunucumuza gönderilmez.
(function () {
  var P = window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.MacBildirim;
  var K = "kr_takip", KS = "kr_takip_esit";
  function oku() { try { var x = JSON.parse(localStorage.getItem(K)); return Array.isArray(x) ? x : []; } catch (e) { return []; } }
  function yaz(l) { try { localStorage.setItem(K, JSON.stringify(l)); } catch (e) { /* depolama kapalı */ } }
  var konu = function (s) { return "t_" + s; };
  var kutu = document.getElementById("takiplist"), mesgul = false;

  function ciz() {
    var l = oku();
    document.querySelectorAll(".takipbtn").forEach(function (b) {
      var on = l.some(function (x) { return x.s === b.dataset.slug; });
      b.hidden = false; b.disabled = mesgul;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.textContent = on ? "🔔 Takip ediliyor" : "🔔 Maç bildirimi al";
    });
    document.querySelectorAll(".takiplink").forEach(function (a) { a.hidden = false; });
    if (!kutu) return;
    kutu.textContent = "";
    if (!l.length) { var p = document.createElement("p"); p.className = "muted"; p.textContent = "Henüz takım seçmedin. Aşağıdan bir takıma dokun ya da kulüp sayfasındaki düğmeyi kullan."; kutu.appendChild(p); }
    l.forEach(function (x) {
      var b = document.createElement("button"); b.type = "button"; b.className = "takipcip on"; b.disabled = mesgul;
      b.dataset.slug = x.s; b.dataset.ad = x.ad; b.textContent = x.ad + "  ✕"; b.setAttribute("aria-label", x.ad + " takibini bırak"); kutu.appendChild(b);
    });
    document.querySelectorAll("[data-oneri]").forEach(function (b) { b.disabled = mesgul; b.hidden = l.some(function (x) { return x.s === b.dataset.slug; }); });
  }

  function soyle(m) { var d = document.getElementById("takipmsg"); if (d) d.textContent = m; else if (m) window.alert(m); }

  function degistir(s, ad) {
    if (mesgul) return;
    var l = oku(), var_ = l.some(function (x) { return x.s === s; });
    mesgul = true; ciz();
    var is = var_
      ? P.birak({ konu: konu(s), son: l.length === 1 }).then(function () { yaz(oku().filter(function (x) { return x.s !== s; })); soyle(""); })
      : P.takip({ konu: konu(s) }).then(function (r) {
          if (!r.izin) { soyle("Bildirim izni kapalı. Telefonun Ayarlar > Uygulamalar > Kramponomi > Bildirimler bölümünden açabilirsin."); return; }
          yaz(oku().concat([{ s: s, ad: ad }])); soyle("");
        });
    is.catch(function () { soyle("Olmadı. İnternet bağlantını kontrol edip yeniden dene."); })
      .then(function () { mesgul = false; ciz(); });
  }

  if (!P || !P.takip) { var y = document.getElementById("takipyok"); if (y) y.hidden = false; return; }
  P.durum().then(function (d) {
    if (!d.hazir) return;
    var v = document.getElementById("takipvar"); if (v) v.hidden = false;
    ciz();
    document.addEventListener("click", function (ev) {
      var b = ev.target.closest && ev.target.closest(".takipbtn,.takipcip"); if (!b) return;
      degistir(b.dataset.slug, b.dataset.ad);
    });
    // Telefon değişince yedekten liste gelir ama abonelik gelmez: üç günde bir sessizce yenile
    var l = oku();
    if (d.izin && l.length && Date.now() - (+localStorage.getItem(KS) || 0) > 2592e5)
      Promise.all(l.map(function (x) { return P.takip({ konu: konu(x.s) }); })).then(function () { localStorage.setItem(KS, Date.now()); }, function () {});
  }, function () {});
})();
