(function () {
  var q = document.getElementById("q"), res = document.getElementById("res"), idx = null;
  function norm(s) { return s.toLocaleLowerCase("tr").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ı/g, "i"); }
  function load(cb) {
    if (idx) return cb();
    fetch(window.BASE + "/assets/index.json").then(function (r) { return r.json(); }).then(function (d) {
      idx = d.map(function (x) { x.k = norm(x.n + " " + x.c); return x; }); cb();
    });
  }
  q.addEventListener("input", function () {
    var v = norm(q.value.trim());
    if (v.length < 2) { res.innerHTML = ""; return; }
    load(function () {
      var hits = idx.filter(function (x) { return x.k.indexOf(v) >= 0; }).slice(0, 8);
      res.innerHTML = hits.length ? hits.map(function (x) {
        return '<a href="' + x.u + '"><span>' + x.n + '<small>' + x.c + '</small></span><b>' + x.v + '</b></a>';
      }).join("") : '<div class="none">Sonuç yok</div>';
    });
  });
  document.addEventListener("click", function (ev) { if (!res.contains(ev.target) && ev.target !== q) res.innerHTML = ""; });
})();
// Maç saatleri: sayfa Türkiye saatiyle üretilir; ziyaretçi başka saat dilimindeyse kendi yerel saatine çevrilir.
document.querySelectorAll("time.lt[datetime]").forEach(function (t) {
  var d = new Date(t.getAttribute("datetime"));
  if (!isNaN(d)) t.textContent = d.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
});
// Maçlar sayfası: tarih gezintisi (bir seferde tek gün; açılışta bugün ya da en yakın maç günü)
(function () {
  var nav = document.getElementById("dnav"), secs = [].slice.call(document.querySelectorAll(".mdsec"));
  if (!nav || !secs.length) return;
  var d = new Date(), today = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
  var i = secs.findIndex(function (s) { return s.dataset.d >= today; });
  if (i < 0) i = secs.length - 1;
  try { var h = location.hash.slice(1); var j = secs.findIndex(function (s) { return s.dataset.d === h; }); if (j >= 0) i = j; } catch (e) {}
  var label = nav.querySelector("b"), btn = nav.querySelectorAll("button");
  function show() {
    secs.forEach(function (s, k) { s.hidden = k !== i; });
    label.textContent = secs[i].dataset.l;
    btn[0].disabled = i === 0; btn[1].disabled = i === secs.length - 1;
    try { history.replaceState(null, "", "#" + secs[i].dataset.d); } catch (e) {}
  }
  btn.forEach(function (b) { b.addEventListener("click", function () { i = Math.max(0, Math.min(secs.length - 1, i + +b.dataset.s)); show(); }); });
  nav.hidden = false; show();
})();

// alt menü: "Daha" penceresi dışına dokununca kapat
document.addEventListener("click", function (ev) {
  var d = document.querySelector(".tbmore[open]");
  if (d && !d.contains(ev.target)) d.removeAttribute("open");
});

// alt menü: parmak sekmeye değer değmez sayfayı önceden iste (açılış hızlansın)
(function () {
  var done = {};
  function pre(ev) {
    var a = ev.target.closest && ev.target.closest(".tabbar a, .tbsheet a");
    if (!a || done[a.href]) return;
    done[a.href] = 1;
    var l = document.createElement("link");
    l.rel = "prefetch"; l.href = a.href;
    document.head.appendChild(l);
  }
  document.addEventListener("touchstart", pre, { passive: true });
  document.addEventListener("mouseover", pre);
})();
