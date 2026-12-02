"""Formül testi: ödenmiş bedeller (data/fees_2026.json + calibrate.BEDELLER + ek çapalar) ile modelin karşılaştırılması.
Kullanım: python3 tools/fit.py rapor   (lig ve kulüp kademesine göre hata tablosu)
Hata = log(bedel / prim) - log(model değeri). Prim 1,15 (bedel, piyasa değerinin biraz üstündedir)."""
import json, math, os, sys, statistics as S
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(__file__))
from update_squad import key  # noqa: E402
import valuation, valuation_v2, club_strength  # noqa: E402
from calibrate import BEDELLER  # noqa: E402

EXTRA = [("Kodai Sano", 14.5), ("Sven Mijnans", 13.5), ("Marcos Leonardo", 19.5), ("Caio Henrique", 10), ("Nacho Ferri", 9),
         ("Sam Lammers", 2), ("Rafiu Durosinmi", 10.5), ("Oliver Antman", 5.2), ("Kasper Høgh", 12.8), ("Camilo Durán", 7.0),
         ("Luis Balbo", 1.5), ("Valmir Matoshi", 0.7), ("Bartosz Slisz", 3.0), ("Federico Viñas", 11.1), ("Elías Montiel", 10.3),
         ("Orbelín Pineda", 8), ("Luis Esteves", 6), ("Josh Sargent", 18.7)]


INTL = json.load(open(os.path.join(ROOT, "data", "intl.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "data", "intl.json")) else {}


def load_world():
    leagues = json.load(open(os.path.join(ROOT, "data", "leagues.json"), encoding="utf-8"))
    world = {}
    for lg in leagues:
        d = os.path.join(ROOT, "data", "clubs", lg["id"])
        if not os.path.isdir(d):
            continue
        cl = [json.load(open(os.path.join(d, f), encoding="utf-8")) for f in sorted(os.listdir(d))]
        cl = [c for c in cl if c["players"]]
        for c in cl:
            c["league"] = lg
            for p in c["players"]:
                p["intl"] = f"{key(p['name'])}@{c['slug']}" in INTL
                p["_key"] = key(p["name"])
        world[lg["id"]] = (lg, cl)
    return world


def anchors(world):
    idx = {}
    for lid, (lg, cl) in world.items():
        for c in cl:
            for p in c["players"]:
                idx.setdefault(key(p["name"]), []).append((p, c))
    fees = json.load(open(os.path.join(ROOT, "data", "fees_2026.json"), encoding="utf-8"))
    rows, seen = [], set()
    allf = [(f["player"], f["fee_eur_m"], f.get("to", "")) for f in fees] + [(n, v, "") for n, v in BEDELLER + EXTRA]
    for n, fee, to in allf:
        k = key(n)
        if k in seen or fee < 0.1:
            continue
        hits = idx.get(k)
        if not hits:
            continue
        if len(hits) > 1:  # aynı ad: gidilen kulüple eşleşeni seç
            tk = set(key(to).split())
            hits = [h for h in hits if tk & set(key(h[1]["name"]).split())] or hits[:1]
        seen.add(k)
        p, c = hits[0]
        rows.append({"name": p["name"], "fee": fee, "p": p, "c": c, "lg": c["league"]["id"]})
    return rows


def model(world, strength_fn=None, value_fn=None):
    """Her kulübe kulüp gücü atar (build.py ile aynı), değer fonksiyonunu döndürür."""
    for lid, (lg, cl) in world.items():
        raw = {}
        for c in cl:
            c["strength"] = 1.0
            raw[c["slug"]] = sum((value_fn or valuation_v2.value)(p, c, lg["base"])[0] for p in c["players"])
        st = (strength_fn or club_strength.strengths)(lid, cl, raw)
        for c in cl:
            c["strength"] = st.get(c["slug"], 1.0)


def report(world, rows, value_fn=None, P=1.15):
    vf = value_fn or valuation_v2.value  # sitedeki formül (v2)
    res = []
    for r in rows:
        v = vf(r["p"], r["c"], r["c"]["league"]["base"])[0]
        res.append((r, math.log(r["fee"] / P) - math.log(max(v, 0.01))))
    return res


def summary(res, title=""):
    e = [x for _, x in res]
    print(f"{title} n={len(e)} ortalama hata {S.mean(e):+.2f} | mutlak ortanca {S.median([abs(x) for x in e]):.2f} | RMS {math.sqrt(S.mean([x*x for x in e])):.2f}")
    by = {}
    for r, x in res:
        by.setdefault(r["lg"], []).append(x)
    for lg, xs in sorted(by.items(), key=lambda t: -len(t[1])):
        print(f"   {lg:22} n={len(xs):3} ort {S.mean(xs):+.2f} (x{math.exp(S.mean(xs)):.2f})")


if __name__ == "__main__":
    w = load_world(); model(w); rows = anchors(w)
    res = report(w, rows); summary(res, "MEVCUT FORMÜL")
    sl = [(r, x) for r, x in res if r["lg"] == "super-lig"]
    print("\nSüper Lig çapaları (kulüp gücü, hata):")
    for r, x in sorted(sl, key=lambda t: -t[0]["c"]["strength"]):
        print(f"   {r['name'][:22]:22} {r['c']['slug'][:14]:14} güç {r['c']['strength']:5.2f} bedel {r['fee']:6.2f} hata {x:+.2f}")
