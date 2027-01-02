#!/usr/bin/env python3
"""Kramponomi statik site üreticisi.  Kullanım: python3 build.py [--revalue]

--revalue: piyasa değerlerini yeniden hesaplar (sadece transfer dönemi öncesi kullanılır).

data/clubs/*.json  -> kulüp kadroları (oyuncu: name,num,pos,age,nat,apps,sub,goals,assists,minutes,class)
data/standings.json, data/transfers.json
data/value_history.json -> yeni oyuncu ve yeniden değerlemede değer kaydı (değer geçmişi grafiği)
Çıktı: docs/  (GitHub Pages)
"""
import hashlib, json, os, re, shutil, sys, unicodedata, html
from datetime import date
from valuation import fmt, POS_NAME
from valuation_v2 import value  # formül v2 (2 Ara 2026)
import transfer_blend as TB  # lig değiştiren oyuncu: çapa + karışım + %25 sınır (30 Ara 2026)
import kits
import match_pages
import tahmin_page
import club_strength
import urllib.parse
import news_pages

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "docs")
C = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
BASE, URL, L, SN = C["base_path"].rstrip("/"), C["site_url"].rstrip("/"), C["lang"], C["site_name"]
TODAY = date.today().isoformat()
_md = os.path.join(ROOT, "data", "matches")
HAS_TAHMIN = bool(C.get("tahmin", {}).get("public"))  # tahmin oyunu menüde (config.json)
HAS_MATCHES = os.path.isdir(_md) and any(f.endswith(".json") for f in os.listdir(_md))  # maç sayfaları yazılmadan önce menüde görünsün
HAS_NEWS = bool(news_pages.load())
e = html.escape
sitemap = []
TRMAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


MONTHS = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"]


def fmt_d(d):
    y, m, dd = d.split("-")
    return f"{int(dd)} {MONTHS[int(m)-1]} {y}"


def slug(s):
    s = unicodedata.normalize("NFKD", s.translate(TRMAP)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def load(p):
    return json.load(open(os.path.join(ROOT, "data", p), encoding="utf-8"))


def link(*parts):
    return f"{BASE}/{L}/" + "".join(p + "/" for p in parts)


FB = C.get("feedback")
# stil/betik değişince tarayıcı ve çevrimdışı önbellek yenilensin diye dosya parmak izi
# (satır sonları eşitlenir: Windows'ta CRLF ile derleyince parmak izi ve tüm sayfalar değişmesin)
AV = hashlib.sha1(b"".join(open(os.path.join(ROOT, "assets", f), "rb").read().replace(b"\r\n", b"\n") for f in ("style.css", "search.js"))).hexdigest()[:8]


def fb_link(konu=None, ilgili=None):
    """Geri bildirim formu bağlantısı (Google Formlar; isteğe bağlı önceden doldurulmuş konu/ilgili alanı)."""
    if not FB:
        return None
    q = {"usp": "pp_url"} if (konu or ilgili) else {}
    if konu:
        q[FB["entry"]["konu"]] = konu
    if ilgili:
        q[FB["entry"]["ilgili"]] = ilgili
    return FB["form"] + ("?" + urllib.parse.urlencode(q) if q else "")


_ICON = {
    "home": '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    "ball": '<circle cx="12" cy="12" r="9"/><path d="M12 7l4 3-1.5 4.5h-5L8 10z"/>',
    "cup": '<path d="M7 4h10v4a5 5 0 0 1-10 0zM7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4M12 13v4M8 20h8"/>',
    "news": '<path d="M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 13h7M7 16h4"/>',
    "more": '<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>',
}


def tabbar(parts):
    """Telefonda alt sekme çubuğu (başparmakla erişim). Masaüstünde gizli; üst menü orada kalır."""
    sec = parts[0] if parts else ""
    tabs = [("Ana Sayfa", [], "home", sec == ""), *([("Maçlar", ["maclar"], "ball", sec in ("maclar", "mac"))] if HAS_MATCHES else []),
            ("Ligler", ["ligler"], "cup", sec in ("ligler", "lig", "kulup", "oyuncu")),
            *([("Haberler", ["haberler"], "news", sec in ("haberler", "haber"))] if HAS_NEWS else [])]
    more = [("Karşılaştır", ["karsilastir"]), ("Oyuncular", ["en-degerli-oyuncular"]), ("Kulüpler", ["kulupler"]), ("Genç Yetenekler", ["genc-yetenekler"]),
            *([("Kim kazanır?", ["tahmin"])] if HAS_TAHMIN else []), ("Transferler", ["transferler"]), ("Serbest Oyuncular", ["serbest-oyuncular"]), ("Milli Takımlar", ["milli-takimlar"]), ("Para ve Puan", ["para-ve-puan"]), ("Değer Değişimleri", ["deger-degisimleri"]), ("Nasıl Hesaplıyoruz?", ["nasil-hesapliyoruz"]), *([("Bize yazın", ["bize-yazin"])] if FB else []), ("Gizlilik Politikası", ["gizlilik"])]
    svg = lambda k: f'<svg viewBox="0 0 24 24" aria-hidden="true">{_ICON[k]}</svg>'
    links = "".join(f'<a href="{link(*p)}"{" class=on aria-current=page" if on else ""}>{svg(i)}<span>{n}</span></a>' for n, p, i, on in tabs)
    on_more = sec in ("karsilastir", "en-degerli-oyuncular", "kulupler", "genc-yetenekler", "transferler", "serbest-oyuncular", "milli-takimlar", "milli-takim", "para-ve-puan", "deger-degisimleri", "nasil-hesapliyoruz", "bize-yazin", "gizlilik")
    sheet = "".join(f'<a href="{link(*p)}">{n}</a>' for n, p in more)
    return (f'<nav class="tabbar" aria-label="Alt menü">{links}<details class="tbmore"><summary{" class=on" if on_more else ""}>{svg("more")}<span>Daha</span></summary>'
            f'<div class="tbsheet">{sheet}</div></details></nav>')


# Maç hatırlatmaları (yalnız Android uygulaması). Stil ve betik ayrı: style.css/search.js değişirse tüm sayfalar yeniden yazılır.
BV = hashlib.sha1(open(os.path.join(ROOT, "assets", "bildirim.js"), "rb").read().replace(b"\r\n", b"\n")).hexdigest()[:8]
BILDIRIM = ("<style>.takipbtn,.takipcip,a.takiplink{display:inline-block;margin:6px 6px 4px 0;border:1px solid var(--line);background:var(--panel);color:var(--text);"
            "border-radius:999px;padding:10px 14px;font:600 13px/1 'DM Sans',sans-serif;cursor:pointer}.takipbtn[aria-pressed=true],.takipcip.on{background:#1f9d6b;border-color:#1f9d6b;color:#fff}"
            "[hidden],#takipmsg:empty{display:none!important}.takipbtn:disabled,.takipcip:disabled{opacity:.6}</style>"
            f'<script src="{BASE}/assets/bildirim.js?v={BV}" defer></script>')


def write(parts, title, desc, body, crumbs=(), jsonld=None, noindex=False):
    rel = "/".join([L, *parts])
    path = os.path.join(OUT, rel, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bc = "" if not crumbs else '<div class="crumbs">' + " › ".join(
        f'<a href="{h}">{e(n)}</a>' if h else e(n) for n, h in [("Ana Sayfa", link()), *crumbs]) + "</div>"
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    nav = "".join(f'<a href="{link(*p)}">{n}</a>' for n, p in [(f"{lg['flag']} {lg['short']}", ["lig", lg["id"]]) for lg in leagues if lg.get("tier", 1) == 1 and not lg.get("group")] + [
        *([("Maçlar", ["maclar"])] if HAS_MATCHES else []), ("Oyuncular", ["en-degerli-oyuncular"]), ("Kulüpler", ["kulupler"]), ("Genç Yetenekler", ["genc-yetenekler"]),
        *([("Kim kazanır?", ["tahmin"])] if HAS_TAHMIN else []), ("Transferler", ["transferler"]), ("Serbest Oyuncular", ["serbest-oyuncular"]), ("Milli Takımlar", ["milli-takimlar"]), ("Para ve Puan", ["para-ve-puan"]), ("Değer Değişimleri", ["deger-degisimleri"]), ("Nasıl Hesaplıyoruz?", ["nasil-hesapliyoruz"])])
    open(path, "w", encoding="utf-8").write(f"""<!DOCTYPE html><html lang="{L}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | {SN}</title><meta property="og:site_name" content="{SN}"><meta name="description" content="{e(desc)}">
{'<meta name="robots" content="noindex">' if noindex else ''}<link rel="canonical" href="{URL}/{rel}/">
<link rel="alternate" hreflang="{L}" href="{URL}/{rel}/">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website">
<link rel="preload" href="{BASE}/assets/fonts/dmsans.woff" as="font" type="font/woff" crossorigin><link rel="stylesheet" href="{BASE}/assets/style.css?v={AV}"><link rel="icon" type="image/png" href="{BASE}/assets/favicon-32.png"><link rel="apple-touch-icon" href="{BASE}/assets/apple-touch-icon.png"><meta property="og:image" content="{URL}/assets/icon-512.png"><meta name="theme-color" content="#0d0d0d"><link rel="manifest" href="{BASE}/manifest.webmanifest">{ld}</head><body>
<header><div class="wrap top"><button type="button" id="geri" class="geri" hidden aria-label="Geri">‹</button><a class="logo" href="{link()}"><img src="{BASE}/assets/logo-light.png" alt="{SN}" width="157" height="55"></a>
<div class="search"><input id="q" type="search" placeholder="Oyuncu veya kulüp ara..." autocomplete="off"><div id="res"></div></div>{f'<a class="toplink" href="{link("haberler")}">Haberler</a>' if HAS_NEWS else ''}</div>
<nav class="wrap">{nav}</nav></header>
<main class="wrap">{bc}{body}</main>{tabbar(parts)}
<footer><div class="wrap"><p><b>{SN}</b> · Futbolcu piyasa değerleri, kadrolar ve transferler: {", ".join(lg["name"] for lg in leagues)}.</p>
<p>Değerler, açık formülümüz ve editör değerlendirmesiyle hesaplanan <b>tahminlerdir</b>; resmi transfer bedeli değildir. <a href="{link('nasil-hesapliyoruz')}">Nasıl hesaplıyoruz?</a>{f' · <a href="{link("bize-yazin")}">Bize yazın</a>' if FB else ''} · <a href="{link('gizlilik')}">Gizlilik</a></p>
<p>Son değer güncellemesi: {fmt_d(VALUE_DATE)} · Sonraki: {C["next_revalue"]}<span id="ddate" hidden></span></p></div></footer>
<script>window.BASE="{BASE}";window.LANG="{L}";if("serviceWorker"in navigator)navigator.serviceWorker.register("{BASE}/sw.js");</script><script src="{BASE}/assets/search.js?v={AV}" defer></script>
</body></html>""")
    if not noindex:
        sitemap.append(f"{URL}/{rel}/")


def takip_btn(c):
    """Kulüp sayfasındaki takip düğmesi: yalnız canlı skoru izlenen (ESPN) liglerde; desteklemeyen yerde gizli kalır."""
    if c["league"]["id"] not in ESPN_LIG:
        return ""
    return f" <button class='takipbtn' type='button' hidden data-slug='{e(c['slug'])}' data-ad='{e(c['name'])}'>🔔 Maç hatırlatması al</button>{BILDIRIM}"


# ---------- veri hazırlığı ----------
leagues = load("leagues.json")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from update_squad import key as _nkey  # noqa: E402
from espn_fetch import ESPN as ESPN_LIG  # noqa: E402
_INTL = load("intl.json") if os.path.exists(os.path.join(ROOT, "data", "intl.json")) else {}
clubs = []
def de_ek(w):
    """Türkçe bulunma eki: Romanya'da, Süper Lig'de, Çekya'da, MLS'de (kısaltmalar harf okunuşuyla)."""
    w = w.strip()
    last = w.split()[-1] if w else ""
    if last.isupper() and len(last) > 1:  # kısaltma: son harfin okunuşu (es, ef, ka ...)
        vow = {"A": "a", "K": "a", "H": "e"}.get(last[-1], "e")
        hard = last[-1] in "FHKPSŞTÇ"
    else:
        vs = [ch for ch in last.lower() if ch in "aeıioöuü"]
        vow = "a" if vs and vs[-1] in "aıou" else "e"
        hard = last[-1:].lower() in list("fstkçşhp")
    return f"{w}'{'t' if hard else 'd'}{vow}"


def foreign_count(c, lg):
    """Uyruğu bilinmeyen oyuncu sayılmaz; kaynakta hiç uyruk yoksa (Romanya) '—'."""
    known = [p for p in c["players"] if p["nat"] not in ("", "-")]
    return sum(1 for p in known if p["nat"] != lg["country"]) if known else "—"


for lg in leagues:
    d = os.path.join(ROOT, "data/clubs", lg["id"])
    lg["clubs"] = []
    _lc = [load(f"clubs/{lg['id']}/{f}") for f in sorted(os.listdir(d))] if os.path.isdir(d) else []
    _lc = [c for c in _lc if c["players"]]  # kadrosu henüz alınmamış kulüp hariç
    for c in _lc:  # bu sezon A milli takımda oynayanlar (data/intl.json, ESPN)
        for p in c["players"]:
            p["intl"] = f"{_nkey(p['name'])}@{c['slug']}" in _INTL
            p["_key"] = _nkey(p["name"])
    _raw = {}
    for c in _lc:  # kulüp gücü olmadan kadro değeri: göstergeli liglerde çarpanın ne kadar uygulanacağını belirler
        c["strength"] = 1.0
        _raw[c["slug"]] = sum(value(p, c, lg["base"])[0] for p in c["players"])
    _str = club_strength.strengths(lg["id"], _lc, _raw)
    for c in _lc:
        c["league"] = lg
        c["strength"] = _str.get(c["slug"], 1.0)
        for p in c["players"]:
            p["value"], p["parts"], p["share"] = value(p, c, lg["base"])
            p["slug"] = slug(p["name"])
            p["club"] = c
        c["total"] = round(sum(p["value"] for p in c["players"]), 1)
        c["avg_age"] = round(sum(p["age"] for p in c["players"]) / len(c["players"]), 1)
        c["foreign"] = foreign_count(c, lg)
        clubs.append(c)
        lg["clubs"].append(c)
    lg["clubs"].sort(key=lambda c: -c["total"])
# B takımları: kaynak (Liga Portugal veri sunucusu, ESPN) A takımı oyuncularını B kadrosunda da listeleyebiliyor.
# Aynı oyuncu iki kadroda sayılmasın: daha çok maç oynadığı kadroda kalır (eşitse A takımında).
PARENT = {"fc-porto-b": "porto", "benfica-b": "benfica", "sporting-cp-b": "sporting-cp",
          "real-sociedad-ii": "real-sociedad", "rc-celta-fortuna": "celta-vigo"}
_cb = {c["slug"]: c for c in clubs}
for _b, _a in PARENT.items():
    if _b in _cb and _a in _cb:
        A, Bc = _cb[_a], _cb[_b]
        an = {p["name"].lower(): p for p in A["players"]}
        keepB = []
        for p in Bc["players"]:
            q = an.get(p["name"].lower())
            if q is None:
                keepB.append(p)
            elif (p.get("apps") or 0) > (q.get("apps") or 0):
                keepB.append(p)
                A["players"].remove(q)
        Bc["players"] = keepB
        for c in (A, Bc):
            c["total"] = round(sum(p["value"] for p in c["players"]), 1)
            c["avg_age"] = round(sum(p["age"] for p in c["players"]) / len(c["players"]), 1) if c["players"] else 0
            c["foreign"] = foreign_count(c, c["league"])
for lg in leagues:
    lg["clubs"].sort(key=lambda c: -c["total"])
clubs.sort(key=lambda c: -c["total"])
leagues = [lg for lg in leagues if lg["clubs"]]
clubs.sort(key=lambda c: -c["total"])
seen = {}
_h = os.path.join(ROOT, "data/value_history.json")
_owner = {k: v[-1]["club"] for k, v in (json.load(open(_h, encoding="utf-8")) if os.path.exists(_h) else {}).items() if v}
_has = {(c["slug"], p["slug"]) for c in clubs for p in c["players"]}
for c in sorted(clubs, key=lambda c: c["slug"]):  # aynı isimli oyuncular için benzersiz ve kalıcı adres
    for p in c["players"]:
        o = _owner.get(p["slug"])
        if p["slug"] in seen or (o and o != c["slug"] and (o, p["slug"]) in _has):
            p["slug"] += "-" + c["slug"]
        seen[p["slug"]] = 1
# ---------- değer dondurma ----------
# Piyasa değerleri sadece transfer dönemlerinden önceki gece (--revalue) yeniden hesaplanır.
# Arada kadro/istatistik güncellense bile sitede gösterilen değer sabit kalır.
snap_path = os.path.join(ROOT, "data/values.json")
snap = json.load(open(snap_path, encoding="utf-8")) if os.path.exists(snap_path) else {"date": None, "values": {}}
hist_path = os.path.join(ROOT, "data/value_history.json")
hist = json.load(open(hist_path, encoding="utf-8")) if os.path.exists(hist_path) else {}
REVALUE = "--revalue" in sys.argv or not snap["values"]
all_players = [p for c in clubs for p in c["players"]]
if REVALUE:
    snap = {"date": TODAY, "values": {}}
# Olay bazlı tek oyuncu değerlemesi: data/revalue_requests.json -> [{"slug", "reason"}]
_rq_path = os.path.join(ROOT, "data/revalue_requests.json")
_requests = {r["slug"]: r.get("reason", "") for r in (json.load(open(_rq_path, encoding="utf-8")) if os.path.exists(_rq_path) else [])}
_done_requests = set()


def _league_move(p, s):
    """"Transfer" nedenli talepte oyuncu başka ligden geldiyse transferden önceki değer çapa olur."""
    if not _requests[p["slug"]].startswith("Transfer"):
        return
    h = hist.get(p["slug"]) or []
    old = _cb.get(h[-1].get("club")) if h else None
    if old and old["league"]["id"] != p["club"]["league"]["id"]:
        TB.open_entry(p, s["v"], old["slug"], TODAY)


for p in all_players:
    s = snap["values"].get(p["slug"])
    if s and not REVALUE and p["slug"] in _requests:
        _league_move(p, s)
        TB.blend(p, TODAY)
        _done_requests.add(p["slug"])
        snap["values"][p["slug"]] = {"v": p["value"], "parts": p["parts"], "d": TODAY, "r": _requests[p["slug"]]}
        p["valued"], p["vreason"] = TODAY, _requests[p["slug"]]
        h = hist.setdefault(p["slug"], [])
        pt = {"d": TODAY, "v": p["value"], "club": p["club"]["slug"], "r": _requests[p["slug"]]}
        if h and h[-1]["d"] == TODAY:
            h[-1] = pt
        else:
            h.append(pt)
        continue
    if s and not REVALUE:
        p["value"], p["parts"] = s["v"], s["parts"]
        p["valued"] = s.get("d", snap["date"])
        p["vreason"] = s.get("r")
    else:  # yeniden değerleme ya da yeni eklenen oyuncu
        TB.blend(p, TODAY)
        snap["values"][p["slug"]] = {"v": p["value"], "parts": p["parts"], "d": TODAY}
        p["valued"] = TODAY
        h = hist.setdefault(p["slug"], [])
        if not h or h[-1]["d"] != TODAY:
            h.append({"d": TODAY, "v": p["value"], "club": p["club"]["slug"]})
        else:
            h[-1]["v"] = p["value"]
json.dump(snap, open(snap_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
TB.save()
# Serbest oyuncular (data/free_agents.json): son kulübündeki kaydıyla formülden bir kez değerlenir ve dondurulur.
# Sitedeki bir kulübün kadrosunda yeniden görünen oyuncu (imza attı) listeden kendiliğinden çıkar.
_fa_path = os.path.join(ROOT, "data", "free_agents.json")
free_agents = []
if os.path.exists(_fa_path):
    _fa = json.load(open(_fa_path, encoding="utf-8"))
    _signed = {_nkey(p["name"]) for p in all_players}
    _keep = []
    for it in _fa["items"]:
        if _nkey(it["name"]) in _signed:
            print(f"serbest listesinden çıktı (kadroda): {it['name']}")
            continue
        c = _cb.get(it["last_club"])
        if "value" not in it and c:
            rec = dict(it["record"])
            rec["value"], rec["parts"], _ = value(rec, c, c["league"]["base"])
            it["value"], it["valued"] = rec["value"], TODAY
        _keep.append(it)
        free_agents.append({**it["record"], **it, "club": c})
    _fa["items"] = _keep
    json.dump(_fa, open(_fa_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
free_agents.sort(key=lambda x: -(x.get("value") or 0))
if os.path.exists(_rq_path):  # işlenen talepleri temizle, bulunamayanları bırak
    json.dump([{"slug": k, "reason": v} for k, v in _requests.items() if k not in _done_requests],
              open(_rq_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(hist, open(hist_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
# Değer değişimi: aynı formülle (v2, 2 Ara 2026'dan beri) hesaplanmış bir önceki değere göre. Formül değişikliği değişim sayılmaz.
V2_START = "2026-12-02"
for p in all_players:
    prev = [h for h in hist.get(p["slug"], []) if V2_START <= h["d"] < p["valued"]]
    p["prev"] = prev[-1] if prev else None
    p["delta"] = round(p["value"] - prev[-1]["v"], 2) if prev else None
VALUE_DATE = snap["date"]
for c in clubs:
    c["total"] = round(sum(p["value"] for p in c["players"]), 1)
for lg in leagues:
    lg["clubs"].sort(key=lambda c: -c["total"])
clubs.sort(key=lambda c: -c["total"])
players = sorted(all_players, key=lambda p: -p["value"])
for i, p in enumerate(players):
    p["rank"] = i + 1




# ---------- kariyer geçmişi ----------
_cp = os.path.join(ROOT, "data/careers.json")
CAREERS = {k: v for k, v in (json.load(open(_cp, encoding="utf-8")) if os.path.exists(_cp) else {}).items() if not k.startswith("_")}
_CAREER_ALIAS = {k: v for k, v in json.load(open(os.path.join(ROOT, "data/club_aliases.json"), encoding="utf-8")).items() if not k.startswith("_")}
_NT = re.compile(r"\b(u\s?1[5-9]|u\s?2[0-3]|olympic)\b", re.I)


def _cnorm(x):
    x = unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower()
    x = re.sub(r"[^a-z0-9 ]", " ", x)
    x = re.sub(r"\b(fc|cf|ac|sc|afc|ssc|as|club|sk|calcio)\b", " ", x)
    return " ".join(x.split())


def career_rows(p, club_index, countries):
    c = CAREERS.get(p["slug"])
    if not c:
        return ""
    items, has_stats, partial = [], False, False
    for item in c["clubs"]:
        name, seasons = item[0], item[1]
        st = item[2] if len(item) > 2 else None
        if _NT.search(name) or _cnorm(name) in countries:
            continue
        key = _cnorm(name)
        slug = _CAREER_ALIAS.get(key) or club_index.get(key)
        cl = next((x for x in clubs if x["slug"] == slug), None) if slug else None
        label = f'<img class="kit" src="{BASE}/assets/kits/{cl["slug"]}.svg" alt="" width="22" height="22" loading="lazy"><a href="{link("kulup", cl["slug"])}">{e(cl["name"])}</a>' if cl else e(name)
        cells = None
        if st:
            has_stats = True
            if st.get("sub") is None:
                partial = True
            m = st["st"] + (st.get("sub") or 0)
            cells = f"<td>{m}</td><td>{st['g']}</td><td>{st['a']}</td><td>{st['yc']}</td><td>{st['rc']}</td>"
            label += f"<br><small class='muted'>{e(st['comp'])}</small>"
        items.append((label, seasons, cells))
    nt = c.get("nt")
    if not items and not nt:
        return ""
    # Kaynakta maç/gol sayısı yoksa boş tire sütunları göstermeyiz; sadece kulüp ve sezon.
    wide = has_stats or bool(nt)
    dashes = "<td>-</td>" * 5
    rows = "".join(f"<tr><td class='l'><b>{lb}</b></td><td>{'-' if sz is None else sz}</td>{(cl or dashes) if wide else ''}</tr>" for lb, sz, cl in items)
    if nt:
        dash = lambda v: "-" if v is None else v
        rows += (f"<tr class='nt-head'><td class='l' colspan='7'><b>A Milli Takım</b></td></tr>"
                 f"<tr><td class='l'><b>{e(nt['team'])}</b><br><small class='muted'>{e(nt.get('src', ''))}, {fmt_d(nt['asof'])} itibarıyla</small></td>"
                 f"<td>-</td><td>{dash(nt.get('caps'))}</td><td>{dash(nt.get('g'))}</td><td>{dash(nt.get('a'))}</td><td>{dash(nt.get('yc'))}</td><td>{dash(nt.get('rc'))}</td></tr>")
    note = " Maç sayılarının bir kısmı sadece ilk 11 çıkışlarıdır (yedek girişler kaynakta yok)." if partial else ""
    if wide:
        stat_note = f" Sz: sezon, M: maç, G: gol, A: asist, SK/KK: sarı/kırmızı kart. İstatistikler o kulüpteki lig maçlarıdır.{note}"
        head = "<tr><th class='l'>Kulüp</th><th title='Sezon'>Sz</th><th title='Maç'>M</th><th title='Gol'>G</th><th title='Asist'>A</th><th title='Sarı kart'>SK</th><th title='Kırmızı kart'>KK</th></tr>"
    else:
        stat_note = " Sezon: o kulüpte geçirdiği sezon sayısı. Kulüp bazında maç ve gol sayıları kaynakta yok."
        head = "<tr><th class='l'>Kulüp</th><th title='Sezon'>Sezon</th></tr>"
    return (f"<section class='card'><h2>Kariyer</h2><div class='tbl'><table class='career'><thead>{head}</thead><tbody>{rows}</tbody></table></div>"
            f"<p class='muted'>En yeni kulüp en üstte. Kaynak: {e(c.get('src', 'ESPN'))} oyuncu biyografisi ve istatistik sayfaları, {fmt_d(c['d'])}. Kulüp satırlarında milli takımlar yok; A milli takım toplamı en altta ayrı gösterilir.{stat_note}</p></section>")


# ---------- bileşenler ----------
def plink(p):
    return f'<a href="{link("oyuncu", p["slug"])}">{e(p["name"])}</a>'


def kiticon(p):
    k = "kaleci" if p["pos"] == "KL" else p["club"]["slug"]
    return f'<img class="kit" src="{BASE}/assets/kits/{k}.svg" alt="" width="22" height="22" loading="lazy">'


def clink(c):
    return f'<span title="{e(c["league"]["name"])}">{c["league"]["flag"]}</span> <a href="{link("kulup", c["slug"])}">{e(c["name"])}</a>'


def dline(p):
    d = p.get("delta")
    if not d:
        return ""
    pct = d / p["prev"]["v"] * 100 if p["prev"]["v"] else 0
    return (f"<small class='{'dup' if d > 0 else 'ddn'}'>{'▲' if d > 0 else '▼'} {fmt(abs(d))} ({pct:+.0f}%) · "
            f"önceki değer {fmt(p['prev']['v'])} ({fmt_d(p['prev']['d'])})</small>")


def darrow(p):
    d = p.get("delta")
    if not d:
        return ""
    return f" <small class='{'dup' if d > 0 else 'ddn'}' title='Önceki değer {fmt(p['prev']['v'])}'>{'▲' if d > 0 else '▼'}</small>"


def posbadge(p):
    """Mevki rozeti; kaynakta mevkisi olmayan (tahmin edilen) oyuncuda yıldızla işaretlenir."""
    if p.get("pos_src") == "tahmin":
        return f"<span class='pos {p['pos']}' title='Mevki kaynakta yok; tahminidir'>{p['pos']}*</span>"
    return f"<span class='pos {p['pos']}'>{p['pos']}</span>"


def player_table(ps, show_club=True, rank=True, compact=False, start=0):
    hx = " style='display:none'" if compact else ""
    head = ("<th>#</th>" if rank else "") + "<th class='l'>Oyuncu</th>" + ("<th class='l hide-s'>Kulüp</th>" if show_club else "") + \
        f"<th>Mevki</th><th>Yaş</th><th class='l hide-s'{hx}>Uyruk</th><th class='hide-s'{hx}>Maç</th><th class='hide-s'{hx}>Gol</th><th class='r'><span class='hide-s'>Piyasa </span>Değeri</th>"
    rows = ""
    for i, p in enumerate(ps, start):
        g = "-" if p.get("goals") is None else p["goals"]
        rows += ("<tr>" + (f"<td>{i+1}</td>" if rank else "") + f"<td class='l'><b>{kiticon(p)}{plink(p)}</b>" + (f"<small class='show-s'>{e(p['club']['name'])}</small>" if show_club else "") + "</td>" +
                 (f"<td class='l hide-s'>{clink(p['club'])}</td>" if show_club else "") +
                 f"<td>{posbadge(p)}</td><td>{p['age']}</td><td class='l hide-s'{hx}>{e(p['nat'])}</td>"
                 f"<td class='hide-s'{hx}>{'-' if p['apps'] is None else p['apps']}</td><td class='hide-s'{hx}>{g}</td><td class='r val'>{fmt(p['value'])}{darrow(p)}</td></tr>")
    return f"<div class='tbl'><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>"


PER_PAGE = 250
# Stil burada: style.css'e eklenirse ?v= parmak izi değişir ve sitenin bütün sayfaları yeniden yazılır.
PAGER_CSS = ("<style>.pager{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:6px;margin:16px 0}"
             ".pager a,.pager b{color:var(--text);min-width:38px;padding:8px 10px;text-align:center;border:1px solid var(--line);border-radius:9px;background:var(--panel);font-weight:700}"
             ".pager a:hover{color:var(--text);border-color:var(--brand)}.pager b{background:var(--brand);color:#fff}</style>")


def pager(base, n, total):
    """Sayfa gezinmesi: önceki/sonraki, ilk, son ve yakın sayfalar."""
    if total == 1:
        return ""
    url = lambda k: link(base) if k == 1 else link(base, str(k))
    out, prev = [], 0
    if n > 1:
        out.append(f'<a rel="prev" href="{url(n-1)}">‹ Önceki</a>')
    for k in sorted({1, total, *range(max(1, n - 2), min(total, n + 2) + 1)}):
        if k - prev > 1:
            out.append("<span>…</span>")
        out.append(f'<b aria-current="page">{k}</b>' if k == n else f'<a href="{url(k)}" aria-label="Sayfa {k}">{k}</a>')
        prev = k
    if n < total:
        out.append(f'<a rel="next" href="{url(n+1)}">Sonraki ›</a>')
    return f'{PAGER_CSS}<nav class="pager" aria-label="Sayfalar">{"".join(out)}</nav>'


def write_player_list(base, ps, title, desc, h1, info, crumb):
    """Uzun oyuncu listesini PER_PAGE'lik sayfalara böler; ilk sayfa /base/, diğerleri /base/2/ ..."""
    total = max(1, -(-len(ps) // PER_PAGE))
    for n in range(1, total + 1):
        start = (n - 1) * PER_PAGE
        part = ps[start:start + PER_PAGE]
        suf = f" – Sayfa {n}" if n > 1 else ""
        rng = f" · {start + 1}–{start + len(part)}. sıra" if total > 1 else ""
        write([base] if n == 1 else [base, str(n)], title + suf, desc + (f" Sayfa {n}/{total}." if n > 1 else ""),
              f"<h1>{h1}{suf}</h1><p class='muted'>{info}{rng}</p>{player_table(part, start=start)}{pager(base, n, total)}",
              [(crumb, None)] if n == 1 else [(crumb, link(base)), (f"Sayfa {n}", None)])


def club_table(cs, compact=False):
    hx = " style='display:none'" if compact else ""
    rows = "".join(f"<tr><td>{i+1}</td><td class='l'><b>{clink(c)}</b></td><td>{len(c['players'])}</td><td class='hide-s'{hx}>{c['avg_age']}</td>"
                   f"<td class='hide-s'{hx}>{c['foreign']}</td><td class='r val'>{fmt(c['total'])}</td><td class='r hide-s'{hx}>{fmt(c['total']/len(c['players']))}</td></tr>"
                   for i, c in enumerate(cs))
    return (f"<div class='tbl'><table><thead><tr><th>#</th><th class='l'>Kulüp</th><th>Kadro</th><th class='hide-s'{hx}>Yaş ort.</th><th class='hide-s'{hx}>Yabancı</th>"
            f"<th class='r'><span class='hide-s'>Toplam </span>Değer</th><th class='r hide-s'{hx}>Ortalama</th></tr></thead><tbody>{rows}</tbody></table></div>")


def chart(h):
    if len(h) < 2:
        first = f"<p>{fmt_d(h[0]['d'])}: <b>{fmt(h[0]['v'])}</b> (ilk değerleme)</p>" if h else ""
        return first + "<p class='muted'>Değer sadece transfer dönemlerinden önce veya önemli bir olayda (transfer, uzun sakatlık vb.) yeniden hesaplanır; her değişiklik burada görünecek.</p>"
    vs = [x["v"] for x in h]
    lo, hi = min(vs) * .9, max(vs) * 1.1
    W, H, n = 600, 180, len(h)
    pts = [(30 + i * (W - 60) / (n - 1), H - 25 - (x["v"] - lo) / (hi - lo or 1) * (H - 50)) for i, x in enumerate(h)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4"><title>{h[i]["d"]}: {fmt(h[i]["v"])}</title></circle>' for i, (x, y) in enumerate(pts))
    lbl = f'<text x="30" y="{H-5}">{h[0]["d"]}</text><text x="{W-30}" y="{H-5}" text-anchor="end">{h[-1]["d"]}</text>'
    log = "".join(f"<tr><td class='l'>{fmt_d(x['d'])}</td><td class='l'>{e(x.get('r') or ('ilk değerleme' if i == 0 else 'dönemsel değerleme'))}</td><td class='r val'>{fmt(x['v'])}</td></tr>"
                  for i, x in reversed(list(enumerate(h))))
    return f'<svg class="chart" viewBox="0 0 {W} {H}"><polyline points="{line}"/>{dots}{lbl}</svg><table class="mini">{log}</table>'


# ---------- sayfalar ----------
def build():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    kits.write_club_files(os.path.join(OUT, "assets", "kits"), [c["slug"] for c in clubs])
    tr = load("transfers.json")
    young = [p for p in players if p["age"] <= 21]
    for lg in leagues:
        lg["players"] = [p for p in players if p["club"]["league"] is lg]
        for i, p in enumerate(lg["players"]):
            p["lrank"] = i + 1
        sp = os.path.join(ROOT, "data/standings", lg["id"] + ".json")
        lg["standings"] = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else None

    # maç sayfaları (fikstür, önizleme, kazanma ihtimali); lig sayfalarından önce, çünkü lig sayfası yaklaşan maçları gösterir
    global HAS_MATCHES
    os.makedirs(os.path.join(OUT, "api", "v1", "mac"), exist_ok=True)
    mctx = {"leagues": leagues, "club_index": {c["slug"]: c for c in clubs}, "write": write, "bildirim": BILDIRIM,
                                                "link": link, "e": e, "fmt": fmt, "BASE": BASE, "api": os.path.join(OUT, "api", "v1")}
    fixtures, HAS_MATCHES = match_pages.render(mctx)
    global HAS_TAHMIN
    HAS_TAHMIN = tahmin_page.render({**mctx, "config": C, "fb_link": fb_link})

    club_news, _ = news_pages.render({"leagues": leagues, "club_index": {c["slug"]: c for c in clubs}, "player_index": {p["slug"]: p for p in players},
                                      "write": write, "link": link, "e": e, "fmt": fmt, "BASE": BASE, "URL": URL, "L": L, "api": os.path.join(OUT, "api", "v1")})

    def standings_rows(lg, n=None):
        st, known = lg["standings"], {c["name"]: c for c in lg["clubs"]}
        z = lg.get("zones", {"cl": 2, "el": 5, "rel": 3})
        rows = st["rows"][:n] if n else st["rows"]
        out = ""
        for i, r in enumerate(rows):
            cls = "cl" if i < z["cl"] else "el" if i < z["el"] else "rel" if i >= len(st["rows"]) - z["rel"] else ""
            name = clink(known[r["team"]]) if r["team"] in known else e(r["team"])
            wdl = f"<td>{r['w']}</td><td>{r['d']}</td><td>{r['l']}</td>" if "w" in r else ""
            av = f"<td>{r['av']:+d}</td>" if "av" in r else ""
            out += f"<tr class='{cls}'><td>{i+1}</td><td class='l'><b>{name}</b></td><td>{r['o']}</td>{wdl}{av}<td><b>{r['p']}</b></td></tr>"
        r0 = st["rows"][0]
        head = "<th>O</th>" + ("<th>G</th><th>B</th><th>M</th>" if "w" in r0 else "") + ("<th>Av</th>" if "av" in r0 else "") + "<th>P</th>"
        return f"<div class='tbl'><table><thead><tr><th>#</th><th class='l'>Takım</th>{head}</tr></thead><tbody>{out}</tbody></table></div>"

    # oyuncu sayfaları
    from tools_import import NAT as _NATMAP
    _countries = {_cnorm(x) for x in list(_NATMAP.keys())} | {"turkey", "turkiye", "england", "scotland", "wales", "northern ireland"}
    _club_index = {}
    for _c in clubs:
        _club_index[_cnorm(_c["name"])] = _c["slug"]
        _club_index[_cnorm(_c["slug"].replace("-", " "))] = _c["slug"]
    for p in players:
        c = p["club"]
        lg = c["league"]
        parts = "".join(f"<tr><td class='l'>{k}</td><td class='r'>×{v:.2f}</td></tr>" for k, v in p["parts"].items())
        stats = [("Maç", p["apps"]), ("Gol", p.get("goals")), ("Asist", p.get("assists")), ("Dakika", p.get("minutes"))]
        # kaynakta olmayan asist/dakika için boş kutu gösterilmez
        stats = "".join(f"<div><b>{'-' if v is None else v}</b><small>{k}</small></div>" for k, v in stats if v is not None or k in ("Maç", "Gol"))
        near = sorted((x for x in players if x["pos"] == p["pos"] and x is not p), key=lambda x: abs(x["value"] - p["value"]))[:6]
        kit = kits.svg(kits.kit_for(c["slug"], p["pos"] == "KL"), uid="pk", number=p.get("num"))
        body = f"""<section class="profile"><div class="kitbig" title="Forma çizimi: kulüp renkleri">{kit}</div><div class="pinfo"><small class="muted">#{p['num'] or '-'} · {POS_NAME[p['pos']]}{' (tahmini mevki)' if p.get('pos_src') == 'tahmin' else ''}</small><h1>{e(p['name'])}</h1><button class='cmpbtn' type='button' data-tur='oyuncu' data-slug='{e(p['slug'])}' data-ad='{e(p['name'])}' data-kulup='{e(c['slug'])}'>+ Karşılaştır</button>
<p>{clink(c)} · {p['age']} yaş{' · ' + e(p['nat']) if p['nat'] not in ('', '-') else ''}</p></div>
<div class="bigval"><small>Piyasa Değeri</small><b>{fmt(p['value'])}</b><small>{e(de_ek(lg['short']))} {p['lrank']}. · Genelde {p['rank']}. sırada</small><small>Değer tarihi: {fmt_d(p['valued'])}</small>{dline(p)}{f"<small>Neden: {e(p['vreason'])}</small>" if p.get('vreason') and p['valued'] != VALUE_DATE else ''}{f"<a class='objection' href='{e(fb_link('Değer itirazı', p['name'] + ' (' + c['name'] + ') ' + URL + '/' + L + '/oyuncu/' + p['slug'] + '/'))}' target='_blank' rel='noopener'>Bu değere itiraz et</a>" if FB else ''}</div></section>
<div class="cards">{stats}</div>
{career_rows(p, _club_index, _countries)}
<div class="two"><section class="card"><h2>Değer geçmişi</h2>{chart(hist.get(p['slug'], []))}</section>
<section class="card"><h2>Değer nasıl hesaplandı?</h2><table class="mini">{parts}</table>
<p class="muted">Formülün tamamı: <a href="{link('nasil-hesapliyoruz')}">Nasıl hesaplıyoruz?</a></p></section></div>
<section class="card"><h2>Benzer değerdeki {POS_NAME[p['pos']].lower()} oyuncuları</h2>{player_table(near)}</section>
<p class="muted">Sezon istatistikleri ({'tüm turnuvalar' if c.get('apps_scope') == 'all' else 'lig maçları'}): {e(c['source'])}, {c['updated']}.</p>"""
        ld = {"@context": "https://schema.org", "@type": "Person", "name": p["name"], "nationality": p["nat"],
              "affiliation": {"@type": "SportsTeam", "name": c["name"]}}
        if p["nat"] in ("", "-"):
            del ld["nationality"]
        write(["oyuncu", p["slug"]], f"{p['name']} Piyasa Değeri ({fmt(p['value'])}) - {c['name']}",
              f"{p['name']} güncel piyasa değeri {fmt(p['value'])}. {c['name']} oyuncusu {p['name']}: yaş, mevki, maç, gol ve değer geçmişi.",
              body, [(lg["short"], link("lig", lg["id"])), (c["name"], link("kulup", c["slug"])), (p["name"], None)], ld)

    # kulüp sayfaları
    for c in clubs:
        lg = c["league"]
        byp = ""
        for pos in ["KL", "DF", "OS", "FV"]:
            ps = sorted((p for p in c["players"] if p["pos"] == pos), key=lambda p: -p["value"])
            if ps:
                byp += f"<h2>{POS_NAME[pos]}</h2>{player_table(ps, show_club=False, rank=False)}"
        top = max(c["players"], key=lambda p: p["value"])
        ckit = kits.svg(kits.kit_for(c["slug"]), uid="ck")
        cnote = []
        if len(c["players"]) < 16:
            cnote.append("Kaynakta bu kulübün kadrosu eksik görünüyor; toplam değer eksik olabilir.")
        if any(p.get("pos_src") == "tahmin" for p in c["players"]):
            cnote.append("* işaretli oyuncuların mevkisi resmî kaynakta yok; tahminidir.")
        if c.get("hidden_players"):
            cnote.append(f"Resmî kaynakta mevkisi ya da yaşı belirtilmeyen {c['hidden_players']} oyuncu gösterilmiyor; toplam kadro değeri bu oyuncular olmadan hesaplandı.")
        if c.get("stats_note"):
            cnote.append("Kaynakta bu kulübün maç sayıları eksik; oynama süresi ve performans hesaba katılamadı.")
        cnote = "".join(f"<p class='muted'>⚠ {x}</p>" for x in cnote)
        body = f"""<section class="profile"><div class="kitbig">{ckit}</div><div class="pinfo"><h1>{e(c['name'])} Kadro Değeri</h1><button class='cmpbtn' type='button' data-tur='kulup' data-slug='{e(c['slug'])}' data-ad='{e(c['name'])}' data-kulup='{e('')}'>+ Karşılaştır</button>{takip_btn(c)}<p>{lg['flag']} <a href="{link('lig', lg['id'])}">{e(lg['name'])}</a>{' · ' + e(c['city']) if c.get('city') else ''}{' · ' + e(c['stadium']) if c.get('stadium') else ''}</p></div>
<div class="bigval"><small>Toplam Kadro Değeri</small><b>{fmt(c['total'])}</b><small>{e(de_ek(lg['short']))} {lg['clubs'].index(c)+1}. sırada</small></div></section>{cnote}
<div class="cards"><div><b>{len(c['players'])}</b><small>Oyuncu</small></div><div><b>{c['avg_age']}</b><small>Yaş ortalaması</small></div>
<div><b>{c['foreign']}</b><small>Yabancı</small></div><div><b>{e(top['name'])}</b><small>En değerli oyuncu</small></div></div>{byp}
<p class="muted">Kaynak: {e(c['source'])}, {c['updated']}.</p>"""
        if c["slug"] in club_news:
            nl = "".join(f"<a class='ncard' href='{link('haber', n['id'])}'><b>{e(n['title'])}</b><span>{e(n['lead'])}</span></a>" for n in club_news[c["slug"]][:3])
            body = body.replace('<div class="cards">', f"<section class='card'><h2>Son haberler</h2><div class='nlist'>{nl}</div></section><div class=\"cards\">", 1)
        write(["kulup", c["slug"]], f"{c['name']} Kadro Değeri ve Oyuncuları {C['season']}",
              f"{c['name']} {C['season']} kadrosu ve piyasa değerleri: toplam {fmt(c['total'])}. En değerli oyuncu {top['name']} ({fmt(top['value'])}).",
              body, [(lg["short"], link("lig", lg["id"])), (c["name"], None)],
              {"@context": "https://schema.org", "@type": "SportsTeam", "name": c["name"], "sport": "Football"})

    # lig sayfaları
    for lg in leagues:
        stp = ""
        if lg["standings"]:
            st = lg["standings"]
            write(["lig", lg["id"], "puan-durumu"], f"{lg['name']} Puan Durumu {C['season']}", f"{lg['name']} {C['season']} güncel puan durumu ({st['week']}. hafta).",
                  f"<h1>{lg['flag']} {e(lg['name'])} Puan Durumu</h1><p class='muted'>{st['week']}. hafta sonu · güncelleme {st['updated']}</p>{standings_rows(lg)}",
                  [(lg["short"], link("lig", lg["id"])), ("Puan Durumu", None)])
            stp = f"<h2>Puan durumu</h2>{standings_rows(lg, 8)}<a class='more' href='{link('lig', lg['id'], 'puan-durumu')}'>Tam tablo →</a>"
        lyoung = [p for p in lg["players"] if p["age"] <= 21]
        body = f"""<section class="profile"><div><h1>{lg['flag']} {e(lg['name'])} Piyasa Değerleri</h1><button class='cmpbtn' type='button' data-tur='lig' data-slug='{e(lg['id'])}' data-ad='{e(lg['name'])}' data-kulup='{e('')}'>+ Karşılaştır</button><p>{e(lg['country'])} · {len(lg['clubs'])} kulüp · {len(lg['players'])} oyuncu</p></div>
<div class="bigval"><small>Toplam Değer</small><b>{fmt(sum(c['total'] for c in lg['clubs']))}</b><small>eklenen kulüplerin toplamı</small></div></section>
<div class="two"><section class="card"><h2>En değerli oyuncular</h2>{player_table(lg['players'][:15], compact=True)}</section>
<section class="card"><h2>Kulüp değerleri</h2>{club_table(lg['clubs'], compact=True)}{stp}</section></div>
<section class="card"><h2>En değerli genç yetenekler (21 yaş altı)</h2>{player_table(lyoung[:10])}</section>"""
        if lg["id"] in fixtures:
            body = body.replace('<div class="two">', f"<section class='card'><h2>Yaklaşan maçlar</h2>{fixtures[lg['id']]()}<a class='more' href='{link('maclar')}'>Tüm maçlar →</a></section><div class=\"two\">", 1)
        write(["lig", lg["id"]], f"{lg['name']} Oyuncu Piyasa Değerleri ve Kadro Değerleri {C['season']}",
              f"{lg['name']} en değerli oyuncular, kulüplerin kadro değerleri ve puan durumu.", body, [(lg["short"], None)])

    write_player_list("en-degerli-oyuncular", players, f"En Değerli Futbolcular {C['season']}",
                      "En değerli futbolcular: güncel piyasa değeri sıralaması, yaş, mevki ve sezon istatistikleri.",
                      "En Değerli Futbolcular", f"{len(players)} oyuncu · {len(clubs)} kulüp · {len(leagues)} lig", "Oyuncular")
    write_player_list("genc-yetenekler", young, "En Değerli Genç Yetenekler (21 yaş altı)",
                      "21 yaş ve altındaki en değerli genç futbolcular.",
                      "En Değerli Genç Yetenekler", f"21 yaş ve altı · {len(young)} oyuncu", "Genç Yetenekler")
    write(["kulupler"], f"Kulüplerin Kadro Değerleri {C['season']}",
          "Kulüplerin toplam kadro değerleri, yaş ortalamaları ve yabancı oyuncu sayıları.",
          f"<h1>Kulüplerin Kadro Değerleri</h1>{club_table(clubs)}"
          f"<p class='muted'>Kulüpler doğrulandıkça ekleniyor.</p>", [("Kulüpler", None)])

    trs = "".join(f"<tr><td>{t['date']}</td><td class='l'><b>{e(t['player'])}</b></td><td class='l'>{e(t['from'])}</td><td class='l'>{e(t['to'])}</td>"
                  f"<td class='l hide-s'>{e(t['type'])}{' · ' + e(t['fee']) if t.get('fee') else ''}</td></tr>" for t in tr["items"])
    write(["transferler"], f"Transferler {C['season']}", "2026-27 sezonu gelen ve giden transferler.",
          f"<h1>Transferler</h1><div class='tbl'><table><thead><tr><th>Tarih</th><th class='l'>Oyuncu</th><th class='l'>Eski kulüp</th>"
          f"<th class='l'>Yeni kulüp</th><th class='l hide-s'>Tür</th></tr></thead><tbody>{trs}</tbody></table></div>", [("Transferler", None)])

    # ---- değer değişimleri ----
    ch = [p for p in players if p.get("delta")]
    ups = sorted((p for p in ch if p["delta"] > 0), key=lambda p: -p["delta"])[:25]
    dns = sorted((p for p in ch if p["delta"] < 0), key=lambda p: p["delta"])[:25]
    write(["deger-degisimleri"], f"Değer Değişimleri: En Çok Kazanan ve Kaybeden Oyuncular {C['season']}",
          "Son değer güncellemesinde piyasa değeri en çok artan ve düşen futbolcular.",
          "<h1>Değer Değişimleri</h1>" + (
              f"<p>Son güncellemede ({fmt_d(VALUE_DATE)}) aynı formülle hesaplanan bir önceki değere göre en çok değişenler. {len(ch)} oyuncunun değeri değişti.</p>"
              f"<div class='two'><section class='card'><h2>▲ En çok artanlar</h2>{player_table(ups, compact=True)}</section>"
              f"<section class='card'><h2>▼ En çok düşenler</h2>{player_table(dns, compact=True)}</section></div>"
              if ch else "<p class='muted'>Henüz karşılaştırılacak bir önceki değer yok. Değerler Aralık sonundaki toplu güncellemede yeniden hesaplandığında, en çok artan ve düşen oyuncular burada listelenecek.</p>"),
          [("Değer Değişimleri", None)])

    # ---- para ve puan: kadro değeri sırası ile puan sırası karşılaştırması (lig lig) ----
    pp_secs, pp_nav, pp_best = "", "", []
    for lg in leagues:
        st = lg.get("standings")
        if not st or not st.get("rows"):
            continue
        known = {c["name"]: c for c in lg["clubs"]}
        rows = [r for r in st["rows"] if r["team"] in known]
        if len(rows) < max(6, 0.9 * len(st["rows"])) or max(r["o"] for r in rows) < 5:
            continue
        vrank = {c["name"]: i + 1 for i, c in enumerate(sorted((known[r["team"]] for r in rows), key=lambda c: -c["total"]))}
        trs, items = "", []
        for i, r in enumerate(rows):
            c = known[r["team"]]
            d = vrank[r["team"]] - (i + 1)
            items.append((d, c, i + 1, vrank[r["team"]]))
            cls = "up" if d >= 3 else "dn" if d <= -3 else ""
            trs += (f"<tr class='{cls}'><td>{i+1}</td><td class='l'><b>{clink(c)}</b></td><td>{vrank[r['team']]}</td>"
                    f"<td><b class='ppd'>{'+' if d > 0 else ''}{d if d else '='}</b></td><td class='hide-s'>{r['p']}</td><td class='r val'>{fmt(c['total'])}</td></tr>")
        best, worst = max(items, key=lambda x: x[0]), min(items, key=lambda x: x[0])
        if best[0] > 0:
            pp_best.append((best[0], best[1], lg, best[2], best[3]))
        summ = (f"<p class='muted'>Parasının en üstünde: <b>{e(best[1]['name'])}</b> (değerde {best[3]}., puanda {best[2]}.) · "
                f"En altında: <b>{e(worst[1]['name'])}</b> (değerde {worst[3]}., puanda {worst[2]}.)</p>") if best[0] > 0 and worst[0] < 0 else ""
        pp_nav += f"<a class='lchip' href='#{lg['id']}'><span>{lg['flag']}</span>{e(lg['short'])}</a>"
        pp_secs += (f"<section class='card' id='{lg['id']}'><h2>{lg['flag']} {e(lg['name'])} <small class='muted'>· {st['week']}. hafta</small></h2>{summ}"
                    f"<div class='tbl'><table><thead><tr><th>Puan sırası</th><th class='l'>Takım</th><th>Değer sırası</th><th>Fark</th>"
                    f"<th class='hide-s'>Puan</th><th class='r'>Kadro değeri</th></tr></thead><tbody>{trs}</tbody></table></div></section>")
    pp_best.sort(key=lambda x: -x[0])
    top = "".join(f"<li><b>{clink(c)}</b> ({lg['flag']} {e(lg['short'])}): kadro değerinde {v}., puanda {p}. <span class='muted'>(+{d})</span></li>" for d, c, lg, p, v in pp_best[:8])
    write(["para-ve-puan"], f"Para ve Puan: Kadro Değeri ile Puan Sıralaması {C['season']}",
          "Hangi takım kadro değerinin üstünde, hangisi altında oynuyor? Liglerde kadro değeri sırası ile puan sırası karşılaştırması.",
          f"<h1>Para ve Puan</h1><p>Her ligde takımların <b>kadro değeri sırası</b> ile <b>puan sırası</b> karşılaştırılır. Fark artıysa takım parasının "
          f"üstünde, eksiyse altında oynuyor demektir (ör. +5: kadro değerinde 8., puan durumunda 3.).</p>"
          + (f"<section class='card'><h2>Parasının en üstünde oynayanlar</h2><ul>{top}</ul></section>" if top else "")
          + f"<nav class='lchips'>{pp_nav}</nav>{pp_secs}"
          "<style>tr.up .ppd{color:var(--accent)}tr.dn .ppd{color:#c0392b}</style>",
          [("Para ve Puan", None)])

    # ---- milli takımlar: her ülkenin sitedeki liglerde oynayan en değerli 3 kalecisi + 23 oyuncusu ----
    from lp_fetch import ISO as _ISO
    from resmi_ligler import EXTRA_ISO as _XISO
    _code = {v: k for k, v in {**_ISO, **_XISO}.items()}
    _code.update({"İngiltere": "GB-ENG", "İskoçya": "GB-SCT", "Galler": "GB-WLS"})
    def nflag(country):
        c = _code.get(country, "")
        if c.startswith("GB-"):
            tag = {"GB-ENG": "eng", "GB-SCT": "sct", "GB-WLS": "wls"}.get(c)
            return ("\U0001F3F4" + "".join(chr(0xE0000 + ord(ch)) for ch in "gb" + tag) + "\U000E007F") if tag else ""
        return "".join(chr(0x1F1E6 + ord(ch) - 65) for ch in c) if len(c) == 2 and c.isalpha() else ""
    by_nat = {}
    for p in players:
        if p["nat"] not in ("", "-"):
            by_nat.setdefault(p["nat"], []).append(p)
    nations = []
    for nat, ps in by_nat.items():
        if len(ps) < 11:
            continue
        gk = [p for p in ps if p["pos"] == "KL"][:3]
        out = [p for p in ps if p["pos"] != "KL"][:23]
        sq = sorted(gk + out, key=lambda p: -p["value"])
        nations.append({"name": nat, "slug": slug(nat), "flag": nflag(nat), "squad": sq, "all": ps, "total": round(sum(p["value"] for p in sq), 1)})
    nations.sort(key=lambda n: -n["total"])
    NOTE_NT = ("<p class='muted'>Resmî milli takım kadrosu değildir: ülkenin Kramponomi'deki 45 ligde oynayan oyuncularından, değeri en yüksek "
               "3 kaleci ve 23 oyuncuyla kurulan 26 kişilik kadrodur. Bu liglerin dışında oynayan oyuncular dahil değildir; uyruk, kaynaktaki "
               "birinci uyruktur.</p>")
    for i, n in enumerate(nations):
        byp = ""
        for pos in ["KL", "DF", "OS", "FV"]:
            ps = [p for p in n["squad"] if p["pos"] == pos]
            if ps:
                byp += f"<h2>{POS_NAME[pos]}</h2>{player_table(ps, rank=False)}"
        rest = [p for p in n["all"] if p not in n["squad"]][:30]
        write(["milli-takim", n["slug"]], f"{n['name']} Milli Takım Kadro Değeri {C['season']}",
              f"{n['name']} oyuncularının piyasa değerleri: en değerli 26 kişilik kadro {fmt(n['total'])}. En değerli oyuncu {n['squad'][0]['name']} ({fmt(n['squad'][0]['value'])}).",
              f"<section class='profile'><div class='pinfo'><h1>{n['flag']} {e(n['name'])} Kadro Değeri</h1><p>{len(n['all'])} oyuncu sitedeki liglerde oynuyor</p></div>"
              f"<div class='bigval'><small>En değerli 26 oyuncu</small><b>{fmt(n['total'])}</b><small>Ülkeler arasında {i+1}. sırada</small></div></section>"
              f"{NOTE_NT}{byp}" + (f"<h2>Diğer oyuncular</h2>{player_table(rest, rank=False)}" if rest else ""),
              [("Milli Takımlar", link("milli-takimlar")), (n["name"], None)])
    nrows = "".join(f"<tr><td>{i+1}</td><td class='l'><b><a href='{link('milli-takim', n['slug'])}'>{n['flag']} {e(n['name'])}</a></b></td>"
                    f"<td class='hide-s'>{len(n['all'])}</td><td class='l hide-s'>{plink(n['squad'][0])}</td><td class='r val'>{fmt(n['total'])}</td></tr>"
                    for i, n in enumerate(nations))
    write(["milli-takimlar"], f"Milli Takımların Kadro Değerleri {C['season']}",
          "Ülkelere göre en değerli 26 kişilik kadrolar: Türkiye ve dünya milli takımlarının oyuncu piyasa değerleri.",
          f"<h1>Milli Takımların Kadro Değerleri</h1>{NOTE_NT}<div class='tbl'><table><thead><tr><th>#</th><th class='l'>Ülke</th>"
          f"<th class='hide-s'>Oyuncu</th><th class='l hide-s'>En değerli</th><th class='r'>26 kişilik kadro</th></tr></thead><tbody>{nrows}</tbody></table></div>",
          [("Milli Takımlar", None)])

    far = "".join(f"<tr><td class='l'><b>{e(f['name'])}</b></td><td><span class='pos {f['pos']}'>{f['pos']}</span></td><td>{f['age']}</td>"
                  f"<td class='l hide-s'>{e(f['nat']) if f['nat'] not in ('', '-') else ''}</td>"
                  f"<td class='l'>{clink(f['club']) if f['club'] else e(f['last_club'])}</td><td>{fmt_d(f['date'])}</td>"
                  f"<td class='l hide-s'>{e(f['reason'])}</td><td class='r val'>{fmt(f['value']) if f.get('value') is not None else '-'}</td></tr>"
                  for f in free_agents)
    write(["serbest-oyuncular"], f"Serbest Oyuncular {C['season']}",
          "Kulübünden resmî olarak ayrılan ve henüz yeni kulübe imza atmayan serbest oyuncular: mevki, yaş, son kulüp ve son piyasa değeri.",
          f"<h1>Serbest Oyuncular</h1><p>Sitedeki liglerin kulüplerinden resmî açıklamayla ayrılan (sözleşme feshi, sözleşme bitişi) ve henüz yeni "
          f"kulübe imza atmayan oyuncular. Yeni kulübüyle anlaşan oyuncu listeden çıkar ve transferlere geçer.</p>"
          + (f"<div class='tbl'><table><thead><tr><th class='l'>Oyuncu</th><th>Mevki</th><th>Yaş</th><th class='l hide-s'>Uyruk</th>"
             f"<th class='l'>Son kulüp</th><th>Ayrılış</th><th class='l hide-s'>Neden</th><th class='r'>Son değer</th></tr></thead><tbody>{far}</tbody></table></div>"
             if free_agents else "<p class='muted'>Şu an listede oyuncu yok.</p>")
          + "<p class='muted'>Son değer: oyuncunun ayrıldığı kulüpteki son kaydıyla formülümüzden hesaplanan değerdir ve listeye eklendiği gün dondurulur; "
          "kulübü olmayan oyuncu için lig, kulüp gücü ve oynama süresi bilinmediği için güncellenmez. Yalnızca iki kaynakla doğrulanmış ayrılıklar eklenir.</p>",
          [("Serbest Oyuncular", None)])

    if FB:
        _opts = "".join(f"<a class='fbopt' href='{e(fb_link(k))}' target='_blank' rel='noopener'><b>{k}</b><small>{d}</small></a>" for k, d in [
            ("Hata bildirimi", "Yanlış kadro, eksik oyuncu, bozuk sayfa"), ("Öneri", "Eklememizi istediğin bir özellik ya da lig"),
            ("Değer itirazı", "Bir oyuncunun değeri sence yanlışsa"), ("Diğer", "Aklındaki her şey")])
        write(["bize-yazin"], "Bize Yazın", "Kramponomi'ye hata, öneri veya değer itirazı gönderin.",
              f"""<h1>Bize yazın</h1><p>Hata mı gördün, bir önerin mi var, bir oyuncunun değeri sence yanlış mı? Konuyu seç, form açılsın. Her mesajı okuyoruz.</p>
<div class="fbopts">{_opts}</div>
<p class="muted">Bir oyuncunun değerine itiraz etmek için oyuncu sayfasındaki <b>Bu değere itiraz et</b> bağlantısını da kullanabilirsin; oyuncunun adı forma hazır gelir.</p>
<section class="card"><h2>Kişisel verilerin</h2><p class="muted">Form Google Formlar üzerinden çalışır ve yanıtlar Google sunucularında saklanır. Adın gerekmez. E-posta adresi isteğe bağlıdır; yazarsan yalnızca sana dönüş yapmak için kullanılır, üçüncü kişilerle paylaşılmaz ve konu kapanınca silinir. Mesajına kişisel bilgi (telefon, adres vb.) yazmamanı rica ederiz.</p></section>""",
              [("Bize yazın", None)])
    write(["karsilastir"], "Karşılaştır", "İki oyuncuyu, iki kulübü ya da iki ligi piyasa değeri ve istatistikleriyle yan yana karşılaştırın.",
          """<h1>Karşılaştır</h1><div id="cmpout"><p class="muted">Karşılaştırmak için oyuncu, kulüp ya da lig sayfalarındaki <b>+ Karşılaştır</b> düğmesine bas. Aynı türden iki seçim yap: oyuncu ile oyuncu, kulüp ile kulüp ya da lig ile lig.</p></div>"""
          + "<script type='application/json' id='cmpligs'>" + json.dumps([{"slug": lg["id"], "ad": lg["name"], "alt": lg["flag"]} for lg in leagues], ensure_ascii=False).replace("<", "\\u003c") + "</script>",
          [("Karşılaştır", None)])
    _oneri = sorted((c for c in clubs if c["league"]["id"] == "super-lig"), key=lambda c: -c["total"])
    write(["bildirimler"], "Maç Hatırlatmaları", "Takımını seç; maçı başlamadan 15 dakika önce Kramponomi Android uygulaması hatırlatsın.",
          "<h1>Maç hatırlatmaları</h1><p>Takımını seç; maçı başlamadan 15 dakika önce telefonuna hatırlatma gelsin.</p>"
          "<section class='card' id='takipyok' hidden><h2>Android uygulaması gerekir</h2><p>Maç hatırlatmaları Kramponomi Android uygulamasının güncel sürümünde çalışır.</p></section>"
          "<div id='takipvar' hidden><section class='card'><h2>Takip ettiklerin</h2><p id='takipmsg' class='warn' role='status'></p><div id='takiplist'></div></section>"
          "<section class='card'><h2>Süper Lig takımları</h2>"
          + "".join(f"<button type='button' class='takipcip' data-oneri data-slug='{e(c['slug'])}' data-ad='{e(c['name'])}'>{e(c['name'])}</button>" for c in _oneri)
          + f"<p class='muted'>Başka bir ligden takım için <a href='{link('kulupler')}'>kulüp sayfasını</a> aç ve <b>Maç hatırlatması al</b> düğmesine bas.</p></section>"
          "<p class='muted'>Maç saati değişirse hatırlatma birkaç saat içinde kendini günceller. Telefonun pil tasarrufu hatırlatmayı birkaç dakika geciktirebilir. Takip listen yalnız bu telefonda durur.</p></div>" + BILDIRIM,
          [("Maç hatırlatmaları", None)], noindex=True)
    write(["gizlilik"], "Gizlilik Politikası", "Kramponomi sitesi ve uygulamasının gizlilik politikası.", f"""<h1>Gizlilik Politikası</h1>
<p class="muted">Son güncelleme: 2 Ocak 2027. Bu metin Kramponomi web sitesi ve Kramponomi Android uygulaması için geçerlidir.</p>
<section class="card"><h2>Veri sorumlusu ve geliştirici</h2><p>Kramponomi, Turqaven Interactive adıyla uygulama geliştiren <b>Ömer ANLAR</b> tarafından geliştirilir. 6698 sayılı KVKK kapsamında veri sorumlusu Ömer ANLAR'dır. İletişim: <a href="mailto:turqaveninteractive@gmail.com">turqaveninteractive@gmail.com</a></p></section>
<section class="card"><h2>Kısaca</h2><p>Kramponomi'yi kullanmak için hesap gerekmez; adını, e-postanı veya konumunu istemeyiz. Tek istisna, isteğe bağlı <b>"Kim kazanır?" tahmin oyunudur</b>: oynamak istersen Google hesabınla giriş yaparsın (aşağıda ayrıntısı var). Uygulamada reklam, takip aracı veya analiz aracı yoktur.</p></section>
<section class="card"><h2>Hangi veriler işlenir?</h2><ul>
<li><b>Barındırma:</b> Site GitHub Pages üzerinde yayınlanır. Sayfa istekleri sırasında IP adresi gibi teknik kayıtları GitHub tutar; bunlara bizim erişimimiz yoktur (GitHub gizlilik bildirimi geçerlidir).</li>
<li><b>Cihazındaki önbellek:</b> Sayfaların çevrimdışı açılabilmesi için tarayıcı/uygulama, sayfaları yalnız senin cihazında saklar. Bu veri bize gönderilmez; tarayıcı ayarlarından silebilirsin.</li>
<li><b>"Kim kazanır?" tahmin oyunu (isteğe bağlı):</b> Google ile giriş yaptığında Google'dan hesap kimliğin, e-posta adresin ve adın gelir; bunlar giriş için Supabase (Supabase Inc.; veriler Frankfurt, Almanya'daki sunucularda) üzerinde saklanır. Ayrıca seçtiğin takma ad, tahminlerin ve puanların saklanır. Sıralamada <b>yalnızca takma adın</b> ve puanın görünür; uygunsuz bulduğun bir takma adı sıralamadaki <b>"Bildir"</b> bağlantısıyla bize bildirebilirsin, bildirilen takma adlar incelenir ve uygunsuzsa değiştirilir; e-postan ve adın hiçbir yerde gösterilmez, üçüncü kişilerle paylaşılmaz, reklam için kullanılmaz. Amaç yalnızca oyunu oynatmak, puanları hesaplamak ve hileyi önlemektir (KVKK m.5/2-c, sözleşmenin ifası). Oyun sayfasındaki <b>"Hesabımı ve tahminlerimi sil"</b> düğmesiyle hesabını ve tüm verilerini istediğin an kalıcı olarak silebilirsin. Veriler yurt dışında (AB) barındırıldığı için girişte, bu metni okuduğuna dair beyandan ayrı olarak, bu aktarıma açık rızan da alınır.</li>
<li><b>Maç hatırlatmaları (isteğe bağlı, yalnız Android uygulaması):</b> Takip ettiğin takımların listesi yalnız telefonunda durur, hiçbir sunucuya gönderilmez. Uygulama günde birkaç kez sitemizdeki herkese açık maç listesini indirir ve hatırlatmayı telefonunda kurar. Bunun için bir kimlik, hesap ya da bildirim servisi kullanılmaz.</li>
<li><b>Geri bildirim formu:</b> "Bize yazın" formu Google Formlar ile çalışır. Ad istenmez; e-posta isteğe bağlıdır ve yalnız sana dönüş yapmak için kullanılır, üçüncü kişilerle paylaşılmaz, konu kapanınca silinir. Formu kullanırken Google'ın gizlilik politikası da geçerlidir.</li>
</ul></section>
<section class="card"><h2>Çocuklar</h2><p>Kramponomi çocuklara yönelik değildir ve bilerek çocuklardan kişisel veri toplamaz.</p></section>
<section class="card"><h2>Değişiklikler</h2><p>İleride reklam veya uygulama içi satın alma eklenirse, bu sayfa önceden güncellenir ve gerekli izinler (ör. kişiselleştirilmiş reklam onayı) uygulamada ayrıca sorulur.</p></section>
<section class="card"><h2>İletişim ve haklar</h2><p>6698 sayılı KVKK ve ilgili mevzuat kapsamındaki soruların ve taleplerin için {f'<a href="{link("bize-yazin")}">Bize yazın</a> sayfasını' if FB else 'geri bildirim formunu'} kullanabilir ya da <a href="mailto:turqaveninteractive@gmail.com">turqaveninteractive@gmail.com</a> adresine yazabilirsin.</p></section>""",
          [("Gizlilik Politikası", None)])
    write(["nasil-hesapliyoruz"], "Piyasa Değerlerini Nasıl Hesaplıyoruz?", "Kramponomi oyuncu değer formülü: lig, yaş, mevki, oynama süresi, performans ve seviye.",
          METHOD, [("Nasıl Hesaplıyoruz?", None)])

    # ana sayfa
    tile = lambda lg: f"<a class='tile' href='{link('lig', lg['id'])}'><span>{lg['flag']}</span><b>{e(lg['name'])}</b><small>{len(lg['clubs'])} kulüp · {len(lg['players'])} oyuncu</small></a>"
    lcards = "".join(tile(lg) for lg in leagues if lg.get("tier", 1) == 1 and not lg.get("group"))
    lower = [lg for lg in leagues if lg.get("tier", 1) > 1]
    for title, grp in ((g, [lg for lg in leagues if lg.get("group") == g]) for g in dict.fromkeys(lg["group"] for lg in leagues if lg.get("group"))):
        lcards += f"</div><h2>{title}</h2><div class='tiles'>" + "".join(tile(lg) for lg in grp)
    for title, grp in (("Türkiye alt ligleri", [lg for lg in lower if lg["country"] == "Türkiye"]),
                       ("Avrupa ikinci ligleri", [lg for lg in lower if lg["country"] != "Türkiye"])):
        if grp:
            lcards += f"</div><h2>{title}</h2><div class='tiles'>" + "".join(tile(lg) for lg in grp)
    write(["ligler"], "Ligler", "Kramponomi'deki tüm ligler: üst ligler, Avrupa ikinci ligleri ve Türkiye alt ligleri.",
          f"<h1>Ligler</h1><div class='tiles'>{lcards}</div>", [("Ligler", None)])
    # Ana sayfa: telefonda ilk ekranda maç ve en değerliler; ligler kompakt çipler.
    POPULAR = ["super-lig", "premier-lig", "la-liga", "serie-a", "bundesliga", "ligue-1", "liga-portugal", "tff-1-lig"]
    chip = lambda lg: f"<a class='lchip' href='{link('lig', lg['id'])}'><span>{lg['flag']}</span>{e(lg['short'])}</a>"
    _lgi = {lg["id"]: lg for lg in leagues}
    chips = "".join(chip(_lgi[x]) for x in POPULAR if x in _lgi) + f"<a class='lchip more' href='{link('ligler')}'>Tüm ligler ({len(leagues)}) →</a>"
    _news = news_pages.load()[:4]
    _lgs = {lg["id"]: lg for lg in leagues}
    news_html = "".join(f"<a class='ncard' href='{link('haber', n['id'])}'>"
                        + (f"<small class='ntag'>{_lgs[n['league']]['flag']} {e(_lgs[n['league']]['short'])}</small>" if n.get("league") in _lgs else "")
                        + f"<b>{e(n['title'])}</b></a>" for n in _news)
    star, nxt = mctx.get("home_star", ""), mctx.get("home_next", "")
    body = f"""<section class="hero hero-s"><h1>Kramponomi: futbolun ekonomisi</h1>
<p>{format(len(players), ',').replace(',', '.')} oyuncunun piyasa değeri, açık formülle. Son güncelleme <b>{fmt_d(VALUE_DATE)}</b>.</p></section>
<nav class="lchips" aria-label="Ligler">{chips}</nav>
<a class="takiplink" href="{link('bildirimler')}" hidden>🔔 Takımını seç, maçını kaçırma</a>{BILDIRIM}
{star}
<div class="two">{f'<section class="card"><h2>Sıradaki maçlar</h2>{nxt}<a class="more" href="{link("maclar")}">Tüm maçlar →</a></section>' if nxt else ''}
<section class="card"><h2>En değerli 10 oyuncu</h2>{player_table(players[:10], compact=True)}<a class="more" href="{link('en-degerli-oyuncular')}">Tüm liste →</a></section></div>
{f'<section class="card"><h2>Son haberler</h2><div class="nlist">{news_html}</div><a class="more" href="{link("haberler")}">Tüm haberler →</a></section>' if news_html else ''}
<div class="two"><section class="card"><h2>En değerli kulüpler</h2>{club_table(clubs[:10], compact=True)}<a class="more" href="{link('kulupler')}">Tüm kulüpler →</a></section>
<section class="card"><h2>En değerli genç yetenekler</h2>{player_table(young[:8], compact=True)}<a class="more" href="{link('genc-yetenekler')}">Tümü →</a></section></div>
<div class="two"><section class="card"><h2>Son transferler</h2><div class='tbl'><table><tbody>{''.join(trs.split('</tr>')[i] + '</tr>' for i in range(min(6, len(tr['items']))))}</tbody></table></div>
<a class="more" href="{link('transferler')}">Tüm transferler →</a></section>
<section class="card"><h2>Değerler nasıl hesaplanıyor?</h2><p>Lig, yaş, mevki, oynama süresi, performans, seviye ve kulüp gücü: her oyuncunun değeri aynı açık formülle hesaplanır, başka sitelerin rakamları kullanılmaz. Sonraki toplu güncelleme: <b>{C["next_revalue"]}</b>.</p>
<a class="more" href="{link('nasil-hesapliyoruz')}">Formülü incele →</a></section></div>"""
    write([], "Futbolcu Piyasa Değerleri, Kadro Değerleri ve Transferler", "Süper Lig ve Avrupa liglerinde futbolcuların güncel piyasa değerleri, kulüp kadro değerleri ve transferler.", body)

    # ---------- veri API'si (site ve uygulama tek kaynaktan: data/ -> docs/api/v1/) ----------
    api = os.path.join(OUT, "api", "v1")
    # maç bildirimi sunucusu için (supabase/functions/mac-bildirim): ESPN lig kodları ve kulüp adları
    os.makedirs(api, exist_ok=True)
    json.dump({"espn": ESPN_LIG, "kulup": {c["slug"]: c["name"] for c in clubs if c["league"]["id"] in ESPN_LIG}},
              open(os.path.join(api, "bildirim.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    for sub in ("lig", "kulup"):
        os.makedirs(os.path.join(api, sub), exist_ok=True)

    def jp(p):
        return {"slug": p["slug"], "name": p["name"], "num": p.get("num"), "pos": p["pos"], "age": p["age"], "nat": p["nat"],
                "apps": p.get("apps"), "sub": p.get("sub"), "goals": p.get("goals"), "assists": p.get("assists"),
                "value": p["value"], "url": URL + link("oyuncu", p["slug"])[len(BASE):]}

    def jc(c, full=False):
        d = {"slug": c["slug"], "name": c["name"], "league": c["league"]["id"], "city": c.get("city", ""),
             "stadium": c.get("stadium", ""), "total": c["total"], "avg_age": c["avg_age"], "foreign": c["foreign"],
             "players": len(c["players"]), "kit": kits.kit_for(c["slug"])[:2], "url": URL + link("kulup", c["slug"])[len(BASE):]}
        if full:
            d["squad"] = [jp(p) for p in sorted(c["players"], key=lambda p: -p["value"])]
            d["source"] = c.get("source", "")
        return d

    jleagues = [{"id": lg["id"], "name": lg["name"], "short": lg["short"], "country": lg["country"], "flag": lg["flag"],
                 "tier": lg.get("tier", 1), "group": lg.get("group"), "clubs": len(lg["clubs"]), "players": len(lg["players"])} for lg in leagues]
    payload = {"ligler.json": jleagues}
    for lg in leagues:
        payload[f"lig/{lg['id']}.json"] = {**next(x for x in jleagues if x["id"] == lg["id"]),
                                            "standings": lg["standings"], "clubs": [jc(c) for c in lg["clubs"]]}
    for c in clubs:
        payload[f"kulup/{c['slug']}.json"] = jc(c, True)
    payload["oyuncular.json"] = [{**jp(p), "club": p["club"]["slug"], "league": p["club"]["league"]["id"]} for p in players]
    blob = {k: json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for k, v in payload.items()}
    version = hashlib.sha1("".join(blob[k] for k in sorted(blob)).encode()).hexdigest()[:12]
    for k, v in blob.items():
        open(os.path.join(api, k), "w", encoding="utf-8").write(v)
    json.dump({"version": version, "data_date": TODAY.isoformat() if hasattr(TODAY, "isoformat") else str(TODAY),
               "value_date": str(VALUE_DATE), "next_revalue": C["next_revalue"], "season": C["season"],
               "counts": {"leagues": len(leagues), "clubs": len(clubs), "players": len(players)},
               "feedback": fb_link(), "feedback_prefill": {"form": FB["form"], **FB["entry"]} if FB else None,
               "files": ["ligler.json", "oyuncular.json", "lig/<id>.json", "kulup/<slug>.json"]},
              open(os.path.join(api, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False)

    # ---------- PWA: uygulama tanımı ve çevrimdışı önbellek ----------
    json.dump({"name": SN, "short_name": SN, "description": C["tagline"], "lang": L, "start_url": f"{BASE}/{L}/",
               "scope": f"{BASE}/", "display": "standalone", "background_color": "#0d0d0d", "theme_color": "#0d0d0d",
               "icons": [{"src": f"{BASE}/assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
                         {"src": f"{BASE}/assets/icon-512.png", "sizes": "512x512", "type": "image/png"}]},
              open(os.path.join(OUT, "manifest.webmanifest"), "w", encoding="utf-8"), ensure_ascii=False)
    open(os.path.join(OUT, "sw.js"), "w", encoding="utf-8").write(SW.replace("__VERSION__", version + "-" + AV).replace("__AV__", AV).replace("__BASE__", BASE))

    # arama dizini, yönlendirme, sitemap
    idx = [{"n": p["name"], "u": link("oyuncu", p["slug"]), "c": p["club"]["name"], "v": fmt(p["value"])} for p in players] + \
          [{"n": c["name"], "u": link("kulup", c["slug"]), "c": "Kulüp", "v": fmt(c["total"])} for c in clubs]
    json.dump(idx, open(os.path.join(OUT, "assets", "index.json"), "w", encoding="utf-8"), ensure_ascii=False)
    open(os.path.join(OUT, "index.html"), "w").write(f'<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url={link()}"><link rel="canonical" href="{URL}/{L}/">')
    open(os.path.join(OUT, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                                       + "".join(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in sitemap) + "</urlset>")
    open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n")
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    print(f"{len(players)} oyuncu, {len(clubs)} kulüp, {len(sitemap)} sayfa -> docs/")


# Service worker: sayfa ve API ağdan (güncel), yoksa önbellekten; statik dosyalar önbellekten.
# Sürüm veri parmak iziyle değişir: site güncellenince eski önbellek silinir.
SW = """const V = "kramponomi-__VERSION__", BASE = "__BASE__";
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(V).then(c => c.addAll([BASE + "/tr/", BASE + "/assets/style.css?v=__AV__", BASE + "/assets/search.js?v=__AV__", BASE + "/api/v1/meta.json"]))); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  const fresh = e.request.mode === "navigate" || u.pathname.includes("/api/") || u.pathname.endsWith("index.json");
  if (fresh) {
    // ağ öncelikli, ama ağ yavaşsa 2,5 sn sonra önbellekteki kopyayı göster (sekme takılmasın)
    const net = fetch(e.request).then(r => { const c = r.clone(); caches.open(V).then(x => x.put(e.request, c)); return r; });
    const slow = new Promise(res => setTimeout(res, 2500)).then(() => caches.match(e.request)).then(r => r || net);
    e.respondWith(Promise.race([net, slow]).catch(() => caches.match(e.request).then(r => r || caches.match(BASE + "/tr/"))));
  } else {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(n => { const c = n.clone(); caches.open(V).then(x => x.put(e.request, c)); return n; })));
  }
});
"""

METHOD = """<h1>Piyasa değerlerini nasıl hesaplıyoruz?</h1>
<p>Kramponomi'deki her değer, herkesin görebileceği bir formülle hesaplanır. Bir oyuncunun sayfasında değerin hangi çarpanlardan oluştuğunu tek tek görebilirsiniz.</p>
<div class="card formula">Değer = Lig tabanı × Seviye × Yaş × Mevki × Oynama süresi × Performans × Milli oyuncu × Kulüp gücü</div>
<p>Formül <b>2 Aralık 2026</b>'da yenilendi (v2). Her çarpan, 2024 yazından bu yana fiilen ödenmiş bonservis bedelleriyle test edildi: bir değişiklik ancak bu bedelleri daha iyi açıklıyorsa formüle girdi. Başka sitelerin piyasa değerleri hiçbir aşamada kullanılmaz.</p>
<h2>Çarpanlar</h2><ul>
<li><b>Lig tabanı:</b> Ligin piyasa büyüklüğü; 2026 yazında ödenmiş 231 bedele göre ayarlanır (kaynak: kulüp açıklamaları ve Vikipedi transfer listeleri; yalnız Transfermarkt'a dayanan bedeller alınmaz). Premier Lig 20,97 · La Liga 13,26 · Bundesliga 12,39 · Ligue 1 11,74 · Serie A 10,51 · Liga Portugal 8,34 · Eredivisie 6,15 · Championship 4,62 · Süper Lig 1,19 (ortanca kulüp için). Az bedel olan liglerde düzeltme bedel sayısına göre küçültülür. Bedel bulunamayan liglerin tabanları <b>tahminidir</b>: ikinci ligler ana lige ve Championship kanıtına, TFF alt ligleri Süper Lig'e göre belirlenir. Polonya (2,4), Romanya (2,4), Çekya (2,6), Ukrayna (2,6) ve İsviçre (2,8) tabanları Aralık 2026'da eklendi; bu liglerde bu yaz yeterli ödenmiş bedel olmadığı için benzer piyasa büyüklüğündeki Avusturya, Norveç, İsveç ve Danimarka'ya göre tahmin edildi. Suudi, MLS ve Brezilya kulüplerinin Avrupa'dan aldığı oyuncuların bedelleri Avrupa piyasasını yansıttığı için kullanılmaz.</li>
<li><b>Seviye:</b> Oyuncunun kalitesi; 5 kendi liginin ortalama oyuncusudur ve her +1 puan değeri 1,43 katına çıkarır. Seviye önce editörce verilir, sonra <b>bedel kanıtıyla denetlenir</b>: oyuncu için son iki yılda ödenmiş bir bonservis varsa ve oyuncu hâlâ o kulüpteyse, bedelin ima ettiği seviye hesaplanır ve editör seviyesiyle harmanlanır (25 yaş ve üstünde %50, daha gençlerde %25; gençler hızla geliştiği için eski bedel onlarda daha az belirleyicidir).</li>
<li><b>Kurala dayalı yıldız seviyesi:</b> Editörün oyuncu oyuncu seviye vermediği liglerde (Avrupa'nın diğer ligleri, Amerika, Asya, Afrika; büyük kulüplerin oyuncuları zaten kulüp kademesiyle ek alır) kişisel ek veriden gelir. Ligin oynanan haftalarının en az yarısında forma giymiş oyuncular arasında maç başına (gol + 0,7 × asist) katkısı, mevkisinin beklentisine göre ligin en iyi %5'inde olanların seviyesi +0,5, en iyi %1'inde olanların +1 artar; defans oyuncularında etki yarıdır, kaleciler dahil değildir. Bu düzenli oynayanlardan 21 yaş ve altı olanlara ayrıca +0,25 eklenir. Asist kaydı olmayan liglerde yalnız gol sayılır. Kural ödenmiş bedellerle test edildi (31 Aralık 2026): hatayı artırmadı.</li>
<li><b>Yaş:</b> Değer 21-26 yaş arasında zirve yapar. 20 yaş ve altına gelişim primi verilir, 29 yaştan sonra her yıl belirgin düşüş uygulanır.</li>
<li><b>Mevki:</b> Forvet 1,27 · Orta saha 1,25 · Defans 0,88 · Kaleci 0,76.</li>
<li><b>Oynama süresi:</b> Oyuncunun kulübündeki en çok oynayan oyuncuya göre süre payı (kaynakta dakika varsa dakikadan, yoksa maç ve yedek giriş sayısından): hiç oynamayan 0,60, takımın vazgeçilmezi 1,20.</li>
<li><b>Performans:</b> Maç başına gol ve asist katkısının, mevkisinden beklenene oranı (forvet için maç başı 0,55). Etkisi ölçülüdür: sınırlar 0,80 - 1,30; defansta etkisi yarıya iner. En az 3 maç gerekir, veri yoksa nötr (1,00). Eski formülde üst sınır 1,60'tı; çok gol atan yıldızlarda çarpanlar üst üste binip değeri şişiriyordu.</li>
<li><b>Milli oyuncu:</b> Bu sezon A milli takımda oynamış oyuncular ×1,11. Aynı lig içinde milli oyuncuların ödenmiş bedelleri formülün tahmininden ortalama %11 yüksek çıktığı için eklendi. Kaynak: ESPN (Dünya Kupası, Uluslar Ligi, hazırlık maçları); TFF alt liglerinde bu veri yoktur.</li>
<li><b>Kulüp gücü:</b> Büyük kulüpler aynı oyuncuya daha fazla öder. Süper Lig'de bunu TFF'nin resmî harcama limitleriyle ölçüyoruz: güç = (kulübün limiti / lig ortancası)^0,92 (Galatasaray 8,1, ortadaki kulüpler 1 civarı, Alanyaspor 0,64; üs 41 Süper Lig bedeliyle test edildi, en iyisi 0,92). Bu güç <b>oyuncunun takımdaki rolüne göre</b> uygulanır: üs × (0,6 + 0,4 × süre payı). Düzenli oynayan tam prim alır; yedek ve gençler kısmen alır, hiç oynamayan genç bir oyuncu büyük kulüpte olduğu için değer kazanmaz. Resmî bütçe verisi olmayan liglerde büyüklük stat kapasitesi ve puan sırasıyla tahmin edilir ve yalnız görece küçük kulüpleri aşağı çeker.</li>
<li><b>Geldiği lig:</b> Seviye, oyuncunun kendi liginin ortalamasına göre verilir. Bu yüzden başka bir lige transfer olan oyuncunun değeri yalnızca yeni ligin formülüyle hesaplanırsa çöker ya da şişer. Lig değiştiren oyuncuda transferden önceki değer başlangıç noktasıdır: transferden sonraki ilk değerlemede değerin %70'i bu eski değerden, %30'u yeni ligdeki formülden gelir; sonraki her değerlemede formülün payı 20 puan artar (%50, %70, %90, %100). Bir değerlemede değer en fazla %25 değişir. Formülün payı %100'e ulaşınca oyuncu normal formüle döner.</li>
<li><b>Üst sınır:</b> Hesaplanan değer €150 milyonu aşarsa aşan kısmın yarısı yansıtılır.</li></ul>
<h2 id="mac">Maç kazanma ihtimali</h2>
<p>Maç sayfalarındaki ihtimaller kendi modelimizle hesaplanır, bahis oranı kullanılmaz. Her takıma bir güç puanı verilir: <b>0,55 × ln(kadro değeri / lig ortalaması) + 0,45 × maç başı averaj</b>. İki takımın güç farkından beklenen goller bulunur (ev sahibi için ortalama 1,45, deplasman için 1,15 gol, güç farkına göre artar ya da azalır) ve ev sahibi galibiyeti, beraberlik ve deplasman galibiyeti ihtimalleri Poisson dağılımıyla hesaplanır. Muhtemel 11, takımın son maçtaki ilk 11'idir; resmî 11 açıklanınca o kullanılır. Son 3 maçın en az 2'sinde ilk 11'de olup son maçın kadrosunda bulunmayan oyuncular ayrıca belirtilir.</p>
<h2>Değerler ne zaman güncellenir?</h2>
<p>Piyasa değerleri her gün değişmez. Tek maçlık bir form patlaması ya da düşüşü değeri yanıltıcı şekilde oynatmasın diye değerleri yılda iki kez, <b>transfer dönemleri açılmadan önceki gece</b> toplu olarak güncelliyoruz: yaz transfer dönemi öncesi (Haziran sonu) ve kış transfer dönemi öncesi (Aralık sonu). Kadrolar, maç, gol ve asist sayıları ile puan durumları ise düzenli olarak güncellenir; bir sonraki değer güncellemesinde bu veriler hesaba katılır. Sezon ortasında kadroya eklenen yeni bir oyuncu ilk değerini eklendiği gün alır.</p>
<h2>Bu değerler ne değildir?</h2>
<p><b>Neden Kramponomi?</b> Krampon ve ekonomi kelimelerinden doğdu: sahadaki performansı piyasadaki karşılığıyla buluşturuyoruz.</p>
<p>Bu değerler bir transfer bedeli ya da kulüplerin açıkladığı rakamlar değildir. Bir oyuncunun bugünkü piyasada yaklaşık ne edeceğine dair tahminimizdir. Sözleşme süresi, maaş ve kulübün satma isteği gibi etkenler gerçek bedeli değiştirebilir.</p>
<h2>Veriler</h2><p>Kadro ve sezon istatistikleri, birden fazla açık kaynakla karşılaştırılarak düzenli güncellenir. Her kulüp sayfasının altında kaynağı ve güncelleme tarihi yazar. Bir hata görürseniz bize bildirin.</p>"""

if __name__ == "__main__":
    build()
