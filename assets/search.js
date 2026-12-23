(function () {
  var q = document.getElementById("q"), res = document.getElementById("res"), idx = null;
  function norm(s) { return s.toLocaleLowerCase("tr").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ı/g, "i"); }
  function load(cb, hata) {
    if (idx) return cb(idx);
    fetch(window.BASE + "/assets/index.json").then(function (r) { return r.json(); }).then(function (d) {
      idx = d.map(function (x) { x.k = norm(x.n + " " + x.c); return x; }); cb(idx);
    }).catch(hata || function () {});
  }
  window.krpAra = { norm: norm, load: load };  // Karşılaştır sayfasındaki seçici de aynı dizini kullanır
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
  if (!tur || ids.length < 2) { secici(); return; }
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
  // Seçim yapılmamışsa: tür seç, ara, iki tarafı doldur
  function secici() {
    var s0 = load(), t = s0.tur || "oyuncu", A = window.krpAra, sira = 0;
    var ligs = JSON.parse(document.getElementById("cmpligs").textContent);
    out.innerHTML = "<p class='muted'>Aynı türden iki seçim yap, yan yana görelim.</p><div class='cmptabs'>" +
      [["oyuncu", "Oyuncu"], ["kulup", "Kulüp"], ["lig", "Lig"]].map(function (x) { return "<button type='button' data-t='" + x[0] + "'>" + x[1] + "</button>"; }).join("") +
      "</div><div class='cmpslots'></div><div class='cmpara'><input class='cmpin' type='search' autocomplete='off'><div class='cmplist' aria-live='polite'></div></div><a class='cmpgo'>Karşılaştır</a>";
    var slots = out.querySelector(".cmpslots"), inp = out.querySelector(".cmpin"), list = out.querySelector(".cmplist"), go = out.querySelector(".cmpgo");
    function secili() { var s = load(); return s.tur === t ? s.items : []; }
    function sec(it) {
      var items = secili().concat([it]).slice(0, 2), s = {tur: t, items: items};
      save(s); inp.value = "";
      if (items.length === 2) location.href = url(s); else { ciz(); inp.focus(); }
    }
    function goster(hits, bos) {
      list.textContent = "";
      hits.forEach(function (h) {
        var b = document.createElement("button"), ad = document.createElement("span"), alt = document.createElement("small");
        b.type = "button"; ad.textContent = h.ad; alt.textContent = h.alt; b.appendChild(ad); b.appendChild(alt);
        b.onclick = function () { sec({slug: h.slug, ad: h.ad, kulup: h.kulup || ""}); };
        list.appendChild(b);
      });
      if (!hits.length && bos) { var p = document.createElement("p"); p.className = "muted"; p.textContent = bos; list.appendChild(p); }
    }
    function ara() {
      var v = A.norm(inp.value.trim()), n = ++sira, var_ = secili().map(function (x) { return x.slug; });
      function yeni(h) { return var_.indexOf(h.slug) < 0; }
      if (t === "lig") { goster(ligs.filter(function (l) { return yeni(l) && A.norm(l.ad).indexOf(v) >= 0; }), "Sonuç yok"); return; }
      if (v.length < 2) { goster([], ""); return; }
      A.load(function (idx) {
        if (n !== sira) return;  // bu arada yazı ya da tür değişti
        var slug = function (x) { return x.u.split("/").slice(-2)[0]; }, kl = {};
        idx.forEach(function (x) { if (x.u.indexOf("/kulup/") >= 0) kl[x.n] = slug(x); });
        goster(idx.filter(function (x) { return x.u.indexOf("/" + t + "/") >= 0 && x.k.indexOf(v) >= 0; }).slice(0, 12).map(function (x) {
          return {slug: slug(x), ad: x.n, alt: t === "oyuncu" ? x.c + " · " + x.v : x.v, kulup: t === "oyuncu" ? kl[x.c] : ""};
        }).filter(yeni).slice(0, 10), "Sonuç yok");
      }, function () { if (n === sira) goster([], "Arama yüklenemedi. İnternet bağlantını kontrol edip yeniden dene."); });
    }
    function ciz() {
      var it = secili();
      out.querySelectorAll(".cmptabs button").forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.t === t ? "true" : "false"); });
      slots.textContent = "";
      [0, 1].forEach(function (i) {
        if (i) { var vs = document.createElement("span"); vs.textContent = "vs"; slots.appendChild(vs); }
        var x = it[i], el = document.createElement(x ? "button" : "div");
        el.className = "cmpslot"; el.textContent = x ? x.ad + "  ✕" : (i + 1) + ". " + TUR[t];
        if (x) {
          el.type = "button"; el.setAttribute("aria-label", x.ad + " seçimini kaldır");
          el.onclick = function () { var k = secili().filter(function (y) { return y.slug !== x.slug; }); save({tur: k.length ? t : null, items: k}); ciz(); };
        }
        slots.appendChild(el);
      });
      var tam = it.length === 2;
      out.querySelector(".cmpara").hidden = tam; go.hidden = !tam;
      if (tam) go.href = url({tur: t, items: it});
      inp.placeholder = {oyuncu: "Oyuncu ya da kulüp adı yaz", kulup: "Kulüp adı yaz", lig: "Lig adı yaz"}[t];
      inp.setAttribute("aria-label", inp.placeholder);
      ara();
    }
    out.querySelectorAll(".cmptabs button").forEach(function (b) { b.onclick = function () { t = b.dataset.t; inp.value = ""; ciz(); }; });
    inp.addEventListener("input", ara);
    ciz();
  }
  var YENI = "<p><a href='" + window.BASE + "/" + window.LANG + "/karsilastir/'>Seçimleri değiştir</a></p>";
  var get = {oyuncu: oyuncu, kulup: kulup, lig: lig}[tur]; if (!get) return;
  out.innerHTML = "<p class='muted'>Yükleniyor…</p>";
  Promise.all(ids.map(get)).then(function (r) {
    var A = r[0], B = r[1];
    var rows = A.rows.map(function (a, i) {
      var b = B.rows[i], wa = a[3] && a[1] > b[1], wb = a[3] && b[1] > a[1];
      return "<tr><td class='" + (wa ? "win" : "") + "'>" + a[2] + "</td><th>" + a[0] + "</th><td class='" + (wb ? "win" : "") + "'>" + b[2] + "</td></tr>";
    }).join("");
    out.innerHTML = "<div class='cmphead'><a href='" + A.url + "'><b>" + esc(A.ad) + "</b><small>" + A.alt + "</small></a><span>vs</span><a href='" + B.url + "'><b>" + esc(B.ad) + "</b><small>" + B.alt + "</small></a></div>" +
      "<section class='card'><table class='cmptbl'><tbody>" + rows + "</tbody></table><p class='muted'>Yeşil: o satırda öne çıkan taraf. Değerler Kramponomi formülüyle hesaplanır.</p></section>" + YENI;
    document.title = A.ad + " - " + B.ad + " Karşılaştırması | Kramponomi";
  }).catch(function () { out.innerHTML = "<p>Karşılaştırma yüklenemedi.</p>" + YENI; });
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

/* Canlı skor: başlama saati gelen maçların skorunu ESPN'den 30 sn'de bir çeker (yalnızca sayfa açıkken). */
(function () {
  var els = Array.prototype.slice.call(document.querySelectorAll("[data-ev][data-lc][data-ko]"));
  if (!els.length || !window.fetch) return;
  var API = "https://site.api.espn.com/apis/site/v2/sports/soccer/";
  function due(el) {
    if (el.dataset.done) return false;
    var ko = Date.parse(el.dataset.ko), now = Date.now();
    return now >= ko - 5 * 60000 && now <= ko + 4 * 3600000;
  }
  function ymd(iso) { return iso.slice(0, 10).replace(/-/g, ""); }
  // match_pages.py içindeki OFF_TR ile aynı: ertelenen maç ESPN'de "post" durumundadır, 0-0 bitmiş gibi gösterilmemeli
  var OFF = { STATUS_POSTPONED: "Ertelendi", STATUS_CANCELED: "İptal edildi", STATUS_ABANDONED: "Yarıda kaldı", STATUS_SUSPENDED: "Durduruldu" };
  function paint(el, st, hs, as) {
    var live = st.state === "in", post = st.state === "post", off = !st.completed && (OFF[st.name] || (post ? "Sonuç bekleniyor" : ""));
    if (off) {
      var o = el.querySelector(".tm, .sc, .off, .msc");
      if (!o) return;
      if (el.classList.contains("mrow")) {
        var y = document.createElement("b"); y.className = "off"; y.textContent = off; o.replaceWith(y);
        el.querySelectorAll(".pr, .prn").forEach(function (x) { x.remove(); });
      } else { o.textContent = off; o.classList.add("off"); }
      return;
    }
    if (!live && !post) return;
    var lbl = live ? (st.shortDetail === "HT" ? "Devre arası" : (st.clock || "Canlı")) : "MS";
    if (el.classList.contains("mrow")) {
      var t = el.querySelector(".tm, .sc, .off");
      if (!t) return;
      var b = document.createElement("b");
      b.className = "sc" + (live ? " live" : "");
      b.textContent = hs + " - " + as;
      b.setAttribute("data-min", lbl);
      t.replaceWith(b);
      var pr = el.querySelectorAll(".pr, .prn");
      for (var i = 0; i < pr.length; i++) pr[i].remove();
    } else {
      var m = el.querySelector(".msc");
      if (!m) return;
      m.textContent = hs + " - " + as; m.classList.remove("off");
      var n = m.nextElementSibling;
      if (n) { n.textContent = live ? "Canlı · " + lbl : "Maç sonucu"; n.classList.toggle("livetxt", live); }
    }
    if (post) el.dataset.done = "1";
  }
  function tick() {
    if (document.hidden) return;
    var want = els.filter(due);
    if (!want.length) return;
    var groups = {};
    want.forEach(function (el) { var k = el.dataset.lc + "|" + ymd(el.dataset.ko); (groups[k] = groups[k] || []).push(el); });
    Object.keys(groups).forEach(function (k) {
      var p = k.split("|");
      fetch(API + p[0] + "/scoreboard?dates=" + p[1]).then(function (r) { return r.json(); }).then(function (j) {
        var by = {};
        (j.events || []).forEach(function (ev) { by[ev.id] = ev; });
        groups[k].forEach(function (el) {
          var ev = by[el.dataset.ev];
          if (!ev) return;
          var c = ev.competitions[0], s = (c.status || ev.status || {}), ty = s.type || {}, h = "", a = "";
          c.competitors.forEach(function (x) { if (x.homeAway === "home") h = x.score; else a = x.score; });
          paint(el, { state: ty.state, name: ty.name, completed: ty.completed, shortDetail: ty.shortDetail, clock: s.displayClock && s.displayClock !== "0'" ? s.displayClock : "" }, h, a);
        });
      }).catch(function () {});
    });
  }
  tick();
  setInterval(tick, 30000);
  document.addEventListener("visibilitychange", tick);
})();

/* Maç sayfası: goller ve kartlar (ESPN maç özeti). Maç sürerken 30 sn'de bir yenilenir. */
(function () {
  var h = document.querySelector(".mhead[data-ev][data-lc][data-ko]");
  // biten maçın olayları sayfaya sunucuda yazıldıysa ayrıca istek atılmaz
  if (!h || !window.fetch || (h.dataset.done && document.querySelector(".mev[data-baked]"))) return;
  var ko = Date.parse(h.dataset.ko), fin = !!h.dataset.done, box = null, busy = false;
  var URL_ = "https://site.api.espn.com/apis/site/v2/sports/soccer/" + h.dataset.lc + "/summary?event=" + h.dataset.ev;
  function esc(s) { return String(s || "").replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function kind(t) {
    t = (t || "").toLowerCase();
    if (t.indexOf("own-goal") >= 0) return ["og", "⚽", "kendi kalesine"];
    if (t.indexOf("penalty") >= 0 && t.indexOf("missed") < 0 && t.indexOf("saved") < 0) return ["g", "⚽", "penaltı"];
    if (t.indexOf("goal") >= 0) return ["g", "⚽", ""];
    if (t.indexOf("red") >= 0) return ["r", "🟥", ""];
    if (t.indexOf("yellow") >= 0) return ["y", "🟨", ""];
    if (t.indexOf("substitution") >= 0) return ["s", "🔁", ""];
    return null;
  }
  function load() {
    if (busy || document.hidden || Date.now() < ko - 5 * 60000) return;
    busy = true;
    fetch(URL_).then(function (r) { return r.json(); }).then(function (j) {
      var comp = j.header && j.header.competitions && j.header.competitions[0];
      if (!comp) return;
      var side = {};
      comp.competitors.forEach(function (c) { side[c.team.id] = c.homeAway; });
      var st = (comp.status || {}).type || {};
      if (st.state === "post" && !st.completed) return;  // ertelendi/yarıda kaldı
      var evs = (j.keyEvents || []).map(function (k) {
        var t = kind(k.type && k.type.type);
        if (!t) return null;
        var ps = k.participants || [], p = ps[0], o = t[0] === "s" && ps[1] ? ps[1].athlete.displayName : "";
        return { t: t, min: (k.clock || {}).displayValue || "", who: p ? p.athlete.displayName : "", out: o, s: side[(k.team || {}).id] || "home" };
      }).filter(Boolean);
      if (!box) box = document.querySelector(".mev");
      if (!box) {
        box = document.createElement("section");
        box.className = "card mev";
        h.parentNode.insertBefore(box, h.nextSibling);
      }
      var g = (j.gameInfo || {}), att = g.attendance;
      var rows = evs.map(function (x) {
        var item = "<span class='ev ev-" + x.t[0] + "'>" + x.t[1] + " " + esc(x.who) + (x.t[2] ? " <small>(" + x.t[2] + ")</small>" : "") + (x.out ? " <small>(çıkan: " + esc(x.out) + ")</small>" : "") + "</span>";
        return "<li class='" + x.s + "'><b>" + esc(x.min) + "</b>" + (x.s === "home" ? item + "<span></span>" : "<span></span>" + item) + "</li>";
      }).join("");
      var live = st.state === "in";
      box.innerHTML = "<h2>Maç olayları" + (live ? " <small class='livetxt'>· canlı</small>" : "") + "</h2>" +
        (rows ? "<ul class='evl'>" + rows + "</ul>" : "<p class='muted'>" + (st.state === "pre" ? "Maç henüz başlamadı." : "Gol ya da kart yok.") + "</p>") +
        "<p class='muted'>" + (att ? att.toLocaleString("tr-TR") + " seyirci · " : "") + "Kaynak: ESPN</p>";
      if (st.state === "post") fin = true;
    }).catch(function () {}).then(function () { busy = false; });
  }
  load();
  var iv = setInterval(function () { if (fin) clearInterval(iv); else load(); }, 30000);
})();

/* Android uygulamasında üst çubukta geri düğmesi (tarayıcının geri tuşu olmadığı için); ana sayfada gizli. */
(function () {
  var b = document.getElementById("geri"), C = window.Capacitor;
  if (!b || !C || !C.isNativePlatform || !C.isNativePlatform()) return;
  var home = location.pathname.replace(/\/+$/, "") === (window.BASE + "/" + window.LANG).replace(/\/+$/, "");
  if (home) return;
  b.hidden = false;
  b.addEventListener("click", function () {
    if (history.length > 1) history.back(); else location.href = window.BASE + "/" + window.LANG + "/";
  });
})();
