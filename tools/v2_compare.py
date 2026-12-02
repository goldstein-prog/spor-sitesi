"""v1 (sitedeki) ile v2 (taslak) karşılaştırması: python3 tools/v2_compare.py <lig> [ilk_n_oyuncu]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import fit, valuation, valuation_v2 as V  # noqa: E402

lg = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 15
B2 = {l["id"]: l["base"] for l in json.load(open(os.path.join(fit.ROOT, "data", "leagues_v2.json"), encoding="utf-8"))}
w = fit.load_world(); fit.model(w)
league, clubs = w[lg]
rows, players = [], []
for c in clubs:
    t1 = sum(valuation.value(p, c, league["base"])[0] for p in c["players"])
    t2 = sum(V.value(p, c, B2[lg])[0] for p in c["players"])
    rows.append((c["name"], t1, t2))
    for p in c["players"]:
        players.append((p["name"], c["name"], valuation.value(p, c, league["base"])[0], V.value(p, c, B2[lg])[0]))
rows.sort(key=lambda r: -r[2])
print(f"{league['name']}: toplam {sum(r[1] for r in rows):.0f} -> {sum(r[2] for r in rows):.0f} mn €")
for nm, a, b in rows:
    print(f"  {nm[:24]:24} {a:7.1f} -> {b:7.1f}  ({(b / a - 1) * 100:+.0f}%)")
print("En değerli oyuncular (v2):")
for nm, cl, a, b in sorted(players, key=lambda x: -x[3])[:n]:
    print(f"  {nm[:22]:22} {cl[:14]:14} {a:6.1f} -> {b:6.1f}")
