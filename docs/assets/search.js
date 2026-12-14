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
// Alt bilgideki veri tarihi: sayfaya yazılmaz, meta.json'dan gelir (yoksa her gün bütün sayfalar değişir)
(function () {
  var el = document.getElementById("ddate");
  if (!el) return;
  fetch(window.BASE + "/api/v1/meta.json").then(function (r) { if (!r.ok) throw r.status; return r.json(); }).then(function (m) {
    var d = new Date(m.data_date + "T00:00:00Z");
    if (isNaN(d)) return;
    el.textContent = " · Veriler son güncelleme: " + d.toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
    el.hidden = false;
  }).catch(function () {});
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

// ---------- Karşılaştır: aynı türden iki seçim (oyuncu/kulüp/lig), seçim tarayıcıda saklanır ----------
(function () {
  var KEY = "krp-karsilastir", TUR = {oyuncu: "oyuncu", kulup: "kulüp", lig: "lig"};
  function load() { try { return JSON.parse(localStorage.getItem(KEY)) || {tur: null, items: []}; } catch (e) { return {tur: null, items: []}; } }
  function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }
  function toast(msg) {
    var t = document.createElement("div"); t.className = "cmptoast"; t.textContent = msg; document.body.appendChild(t);
    setTimeout(function () { t.classList.add("on"); }, 10); setTimeout(function () { t.remove(); }, 2600);
  }
  function url(s) {
    var q = s.items.map(function (x, i) { return (i ? "&b=" : "a=") + encodeURIComponent(x.slug + (x.kulup ? "@" + x.kulup : "")); }).join("");
    return window.BASE + "/" + window.LANG + "/karsilastir/?tur=" + s.tur + "&" + q;
  }
  function tray() {
    var s = load(), el = document.getElementById("cmptray");
    if (!s.items.length || document.getElementById("cmpout")) { if (el) el.remove(); document.body.classList.remove("hascmp"); return; }
    if (!el) { el = document.createElement("div"); el.id = "cmptray"; document.body.appendChild(el); }
    document.body.classList.add("hascmp");
    el.innerHTML = "<span>" + s.items.length + " " + TUR[s.tur] + " seçildi</span>" +
      (s.items.length === 2 ? "<a class='go' href='" + url(s) + "'>Karşılaştır</a>" : "<small>bir " + TUR[s.tur] + " daha seç</small>") +
      "<button type='button' class='clr'>Temizle</button>";
    el.querySelector(".clr").onclick = function () { save({tur: null, items: []}); tray(); marks(); };
  }
  function marks() {
    var s = load();
    document.querySelectorAll(".cmpbtn").forEach(function (b) {
      var on = s.tur === b.dataset.tur && s.items.some(function (x) { return x.slug === b.dataset.slug; });
      b.classList.toggle("on", on); b.textContent = on ? "✓ Karşılaştırmada" : "+ Karşılaştır";
    });
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest(".cmpbtn"); if (!b) return;
    var s = load(), it = {slug: b.dataset.slug, ad: b.dataset.ad, kulup: b.dataset.kulup || ""};
    if (s.items.some(function (x) { return x.slug === it.slug; }) && s.tur === b.dataset.tur) {
      s.items = s.items.filter(function (x) { return x.slug !== it.slug; }); if (!s.items.length) s.tur = null;
    } else if (s.items.length && s.tur !== b.dataset.tur) {
      toast("Sadece aynı türleri karşılaştırabilirsin: seçimin " + TUR[s.tur] + ". Önce Temizle'ye bas."); return;
    } else if (s.items.length >= 2) {
      toast("En fazla iki " + TUR[s.tur] + " karşılaştırılabilir. Birini çıkar ya da Temizle'ye bas."); return;
    } else { s.tur = b.dataset.tur; s.items.push(it); }
    save(s); marks(); tray();
  });
  marks(); tray();

  // karşılaştırma sayfası
  var out = document.getElementById("cmpout"); if (!out) return;
  var P = new URLSearchParams(location.search), tur = P.get("tur"), ids = [P.get("a"), P.get("b")].filter(Boolean);
  if (!tur || ids.length < 2) return;
  var API = window.BASE + "/api/v1/";
  function J(p) { return fetch(API + p).then(function (r) { if (!r.ok) throw r.status; return r.json(); }); }
  function fmt(v) {
    if (v >= 1000) return "€" + (v / 1000).toFixed(2).replace(".", ",") + " mlr";
    if (v >= 1) return "€" + v.toFixed(1).replace(".", ",").replace(",0", "") + " mn";
    return "€" + Math.round(v * 1000) + " bin";
  }
  function esc(x) { return String(x == null ? "-" : x).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  var POS = {KL: "Kaleci", DF: "Defans", OS: "Orta saha", FV: "Forvet"};
  function oyuncu(id) {
    var p = id.split("@");
    return J("kulup/" + p[1] + ".json").then(function (c) {
      var x = c.squad.find(function (q) { return q.slug === p[0]; }); if (!x) throw "yok";
      return J("lig/" + c.league + ".json").then(function (l) {
        var ga = (x.goals || 0) + (x.assists || 0);
        return {ad: x.name, url: x.url, alt: c.name, rows: [
          ["Piyasa değeri", x.value, fmt(x.value), 1], ["Kulüp", 0, "<a href='" + c.url + "'>" + esc(c.name) + "</a>"],
          ["Lig", 0, l.flag + " " + esc(l.short)], ["Mevki", 0, POS[x.pos] || x.pos], ["Yaş", -x.age, x.age, 1],
          ["Uyruk", 0, esc(x.nat)], ["Maç", x.apps || 0, x.apps == null ? "-" : x.apps, 1], ["Gol", x.goals || 0, x.goals == null ? "-" : x.goals, 1],
          ["Asist", x.assists || 0, x.assists == null ? "-" : x.assists, 1],
          ["Maç başı gol+asist", x.apps ? ga / x.apps : 0, x.apps ? (ga / x.apps).toFixed(2).replace(".", ",") : "-", 1]]};
      });
    });
  }
  function kulup(id) {
    return J("kulup/" + id.split("@")[0] + ".json").then(function (c) {
      return J("lig/" + c.league + ".json").then(function (l) {
        var vr = l.clubs.slice().sort(function (a, b) { return b.total - a.total; }).findIndex(function (q) { return q.slug === c.slug; }) + 1;
        var rows = (l.standings && l.standings.rows) || [], sr = rows.findIndex(function (r) { return r.team === c.name; }), st = rows[sr];
        var top = c.squad.slice().sort(function (a, b) { return b.value - a.value; })[0];
        return {ad: c.name, url: c.url, alt: l.flag + " " + l.short, rows: [
          ["Kadro değeri", c.total, fmt(c.total), 1], ["Lig", 0, l.flag + " " + esc(l.short)],
          ["Ligde değer sırası", -vr, vr + ".", 1], ["Puan durumu", st ? -sr : 0, st ? (sr + 1) + ". · " + st.p + " puan" : "-", st ? 1 : 0],
          ["Oyuncu başına değer", c.total / c.players, fmt(c.total / c.players), 1], ["Kadro", 0, c.players + " oyuncu"],
          ["Yaş ortalaması", -c.avg_age, String(c.avg_age).replace(".", ","), 1], ["Yabancı oyuncu", 0, c.foreign],
          ["En değerli oyuncu", 0, top ? "<a href='" + top.url + "'>" + esc(top.name) + "</a> · " + fmt(top.value) : "-"]]};
      });
    });
  }
  function lig(id) {
    return J("lig/" + id + ".json").then(function (l) {
      var tot = l.clubs.reduce(function (a, c) { return a + c.total; }, 0), top = l.clubs.slice().sort(function (a, b) { return b.total - a.total; })[0];
      return {ad: l.flag + " " + l.name, url: window.BASE + "/" + window.LANG + "/lig/" + l.id + "/", alt: l.country, rows: [
        ["Toplam değer", tot, fmt(tot), 1], ["Ülke", 0, esc(l.country)], ["Kulüp sayısı", 0, l.clubs.length], ["Oyuncu sayısı", 0, l.players],
        ["Kulüp başına değer", tot / l.clubs.length, fmt(tot / l.clubs.length), 1], ["Oyuncu başına değer", tot / l.players, fmt(tot / l.players), 1],
        ["En değerli kulüp", 0, "<a href='" + top.url + "'>" + esc(top.name) + "</a> · " + fmt(top.total)]]};
    });
  }
  var get = {oyuncu: oyuncu, kulup: kulup, lig: lig}[tur]; if (!get) return;
  out.innerHTML = "<p class='muted'>Yükleniyor…</p>";
  Promise.all(ids.map(get)).then(function (r) {
    var A = r[0], B = r[1];
    var rows = A.rows.map(function (a, i) {
      var b = B.rows[i], wa = a[3] && a[1] > b[1], wb = a[3] && b[1] > a[1];
      return "<tr><td class='" + (wa ? "win" : "") + "'>" + a[2] + "</td><th>" + a[0] + "</th><td class='" + (wb ? "win" : "") + "'>" + b[2] + "</td></tr>";
    }).join("");
    out.innerHTML = "<div class='cmphead'><a href='" + A.url + "'><b>" + esc(A.ad) + "</b><small>" + A.alt + "</small></a><span>vs</span><a href='" + B.url + "'><b>" + esc(B.ad) + "</b><small>" + B.alt + "</small></a></div>" +
      "<section class='card'><table class='cmptbl'><tbody>" + rows + "</tbody></table><p class='muted'>Yeşil: o satırda öne çıkan taraf. Değerler Kramponomi formülüyle hesaplanır.</p></section>";
    document.title = A.ad + " - " + B.ad + " Karşılaştırması | Kramponomi";
  }).catch(function () { out.innerHTML = "<p>Karşılaştırma yüklenemedi. Seçimleri temizleyip yeniden dene.</p>"; });
})();

/* Haber paylaş */
document.querySelectorAll('.share').forEach(function(s){
  var u=s.dataset.url,t=s.dataset.title,n=s.querySelector('.sh-native'),c=s.querySelector('.sh-copy');
  if(navigator.share&&n){n.hidden=false;n.onclick=function(){navigator.share({title:t,url:u}).catch(function(){});};}
  if(c)c.onclick=function(){
    var ok=function(){c.textContent='Kopyalandı ✓';};
    if(navigator.clipboard)navigator.clipboard.writeText(u).then(ok,function(){prompt('Bağlantı:',u);});
    else prompt('Bağlantı:',u);
  };
});
