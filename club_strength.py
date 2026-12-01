"""Kulüp gücü çarpanı: aynı seviyedeki oyuncu büyük kulüpte piyasada daha pahalı, küçük kulüpte daha ucuzdur.

Çarpan = (kulübün ekonomik büyüklüğü / lig ortancası) ^ üs     (üs 0,92: 47 gerçek Süper Lig bedeline uyduruldu)
Ekonomik büyüklük:
- resmî bütçe verisi varsa (data/club_strength.json "leagues"; Süper Lig: TFF harcama limitleri) o,
- yoksa gösterge: kapasite^0,32 / puan sırası^0,63 (data/club_capacity.json + puan durumu). Bu katsayılar Süper Lig'de
  TFF limitleri üzerine uyduruldu (R² 0,64). Kapasitesi bilinmeyen kulübe lig ortancası verilir.
  Göstergeli liglerde çarpan en fazla 1'dir: yalnızca lig ortancasının altındaki kulüpleri aşağı çeker.
"""
import json, math, os

ROOT = os.path.dirname(os.path.abspath(__file__))
CAP_W, RANK_W = 0.32, 0.63


def _load(name, default):
    p = os.path.join(ROOT, "data", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


CS = _load("club_strength.json", {"exponent": 0.92, "leagues": {}})
CAP = _load("club_capacity.json", {})


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def strengths(league_id, clubs):
    """clubs: [{slug, name}] -> {slug: çarpan}"""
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
            size[c["slug"]] = math.exp(CAP_W * math.log(cap) - RANK_W * math.log(r))
    if not size:
        return {}
    med = _median(list(size.values()))
    out = {s: round((v / med) ** CS["exponent"], 3) for s, v in size.items()}
    if not official:  # gösterge yalnızca aşağı çeker: küçük kulüplerin şişmesini önler, büyükleri ayrıca yükseltmez
        out = {s: min(1.0, v) for s, v in out.items()}
    return out
