"""Lig değiştiren oyuncunun değer kuralını ödenmiş bedellerle sınar (valuation_v2.P["carry_gamma"]).
Soru: oyuncu A ligindeki kulüpten B ligindeki kulübe geçince fiyatı lig/kulüp çarpanının (Lig tabanı x Kulüp gücü) oranıyla
mı değişir (gamma = 1, eski kural), yoksa eski fiyatından kopmaz mı (gamma < 1)?
Veri: aynı oyuncunun ardışık iki bedeli (data/fees_2026.json + data/fees_history.json), iki alıcı kulüp de sitede ve farklı
liglerde; artı Richarlison (Tottenham'daki değeri €21 mn, Trabzonspor 10 mn € sabit bedel ödedi).
Model: log(ikinci bedel / ilk bedel) = gamma x log(yeni çarpan / eski çarpan). Kullanım: python3 tools/transfer_carry.py"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import fit  # noqa: E402
from update_squad import key  # noqa: E402

ROOT = fit.ROOT
STOP = {"fc", "sk", "fk", "cf", "afc", "sc", "jk", "as", "ac", "club", "s", "l", "j", "k"}


def pairs(w):
    clubs = {key(c["name"]): c for lid, (lg, cl) in w.items() for c in cl}

    def find(n):
        k = key(n)
        if k in clubs:
            return clubs[k]
        ks = set(k.split()) - STOP
        return next((c for ck, c in clubs.items() if ks and ks <= set(ck.split())), None)

    fees = [dict(x, season=x.get("season") or 2026.6) for f in ("fees_2026.json", "fees_history.json")
            for x in json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8"))]
    by = {}
    for x in fees:
        by.setdefault(key(x["player"]), []).append(x)
    out = []
    for k, L in by.items():
        L = sorted({(x["from"], x["to"], x["season"]): x for x in L}.values(), key=lambda x: x["season"])
        for a, b in zip(L, L[1:]):
            ca, cb = find(a["to"]), find(b["to"])
            if not ca or not cb or ca["league"]["id"] == cb["league"]["id"]:
                continue
            fa = ca["league"]["base"] * (ca.get("strength") or 1)
            fb = cb["league"]["base"] * (cb.get("strength") or 1)
            out.append((k, ca["slug"], cb["slug"], a["fee_eur_m"], b["fee_eur_m"], math.log(fb / fa), math.log(b["fee_eur_m"] / a["fee_eur_m"])))
    return out


if __name__ == "__main__":
    w = fit.load_world(); fit.model(w)
    P = pairs(w)
    for o in sorted(P, key=lambda o: o[5]):
        print(f"  {o[0][:22]:22} {o[1][:16]:16} -> {o[2][:16]:16} {o[3]:6.1f} -> {o[4]:6.1f}  çarpan oranı {math.exp(o[5]):5.2f}")
    pts = [(o[5], o[6]) for o in P] + [(math.log(1.19 * 1.799 / 20.97), math.log(10 / 1.15 / 21))]  # Richarlison
    g = lambda ps: sum(x * y for x, y in ps) / sum(x * x for x, y in ps)
    print(f"\n{len(pts)} geçiş | gamma: aşağı {g([p for p in pts if p[0] < 0]):.2f}, yukarı {g([p for p in pts if p[0] > 0]):.2f}, tümü {g(pts):.2f}")
    for gam in (1.0, .6, .5, .4, .3, .2, 0):
        e = [y - gam * x for x, y in pts]
        print(f"  gamma {gam:.1f}: RMS {math.sqrt(sum(v * v for v in e) / len(e)):.3f}")
