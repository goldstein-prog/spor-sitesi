"""Kulüp gücü çarpanı: aynı seviyedeki oyuncu büyük kulüpte piyasada daha pahalı, küçük kulüpte daha ucuzdur.

Çarpan = (kulübün ekonomik büyüklüğü / lig ortancası) ^ üs     (üs 0,92: 47 gerçek Süper Lig bedeline uyduruldu)
Ekonomik büyüklük:
- resmî bütçe verisi varsa (data/club_strength.json "leagues"; Süper Lig: TFF harcama limitleri) o,
- yoksa gösterge: kapasite^0,32 / puan sırası^0,63 (data/club_capacity.json + puan durumu). Bu katsayılar Süper Lig'de
  TFF limitleri üzerine uyduruldu (R² 0,64). Kapasitesi bilinmeyen kulübe lig ortancası verilir.
  Göstergeli liglerde çarpan en fazla 1'dir ve referans ligin üst çeyreğidir: üst çeyrek kulüpleri değişmez, altındakiler
  büyüklük farkı oranında aşağı iner (küçük kulüplerin şişmesini önler). Gösterge farkları SL'deki gerçek limit
  yayılımına göre x1,25 genişletilir. Çarpan yalnızca kadro değeri (kulüp gücü olmadan) ligin üst çeyreğinin altındaki
  kulüplere uygulanır; ağırlık üst çeyrek sınırında 0, ligin en düşük kadrosunda 1 (tam çarpan): görece düşük değerli kulüpler.
"""
import json, math, os

ROOT = os.path.dirname(os.path.abspath(__file__))
CAP_W, RANK_W = 0.32, 0.63
STRETCH = 1.25   # Süper Lig: std(log limit) / std(log gösterge); gösterge farkları gerçek bütçe farklarından dar kalıyor
REF_Q = 0.75     # göstergeli liglerde referans: ligin üst çeyreğindeki kulüp (tabanlar çoğunlukla bu düzeydeki kulüplerin bedellerinden)


def _load(name, default):
    p = os.path.join(ROOT, "data", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


CS = _load("club_strength.json", {"exponent": 0.92, "leagues": {}})
CAP = _load("club_capacity.json", {})
for _s, _c in _load("club_capacity_manual.json", {}).items():
    if not _s.startswith("_"):
        CAP[_s] = {"capacity": _c, "source": "elle"}


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def strengths(league_id, clubs, raw=None):
    """clubs: [{slug, name}], raw: {slug: kulüp gücü olmadan kadro değeri} -> {slug: çarpan}"""
    official = CS["leagues"].get(league_id)
    size = {}
    if official:
        size = {c["slug"]: official[c["slug"]] for c in clubs if official.get(c["slug"])}
    else:
        st = _load(os.path.join("standings", f"{league_id}.json"), {}).get("rows", [])
        rank = {r["team"]: i + 1 for i, r in enumerate(st)}
        caps = [CAP[c["slug"]]["capacity"] for c in clubs if (CAP.get(c["slug"]) or {}).get("capacity")]
        mcap = _median(caps) if caps else 10000
        for c in clubs:
            cap = (CAP.get(c["slug"]) or {}).get("capacity") or mcap
            r = rank.get(c["name"], (len(clubs) + 1) / 2)
            size[c["slug"]] = math.exp(STRETCH * (CAP_W * math.log(cap) - RANK_W * math.log(r)))
    if not size:
        return {}
    if official:
        med = _median(list(size.values()))
        return {s: round((v / med) ** CS["exponent"], 3) for s, v in size.items()}
    # gösterge yalnızca aşağı çeker: üst çeyrek olduğu gibi kalır, altındakiler büyüklük farkı oranında düşer
    vs = sorted(size.values())
    ref = vs[min(len(vs) - 1, int(REF_Q * len(vs)))]
    out = {s: min(1.0, (v / ref) ** CS["exponent"]) for s, v in size.items()}
    if raw:  # yalnızca kadro değeri ligin üst çeyreğinin altındaki kulüplere, aşağı indikçe artan ağırlıkla
        rv = sorted(raw.values())
        rmed, rmin = rv[min(len(rv) - 1, int(REF_Q * len(rv)))], rv[0]
        for s in out:
            w = min(1.0, max(0.0, (rmed - raw.get(s, rmed)) / (rmed - rmin))) if rmed > rmin else 0.0
            out[s] = out[s] ** w
    return {s: round(v, 3) for s, v in out.items()}
