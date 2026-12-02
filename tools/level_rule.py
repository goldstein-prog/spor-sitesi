"""Seviye kuralı: editör seviyesini (class) veriyle denetler.
1) Ödenmiş bedeli olan oyuncular için "bedelin ima ettiği seviye": v2 değeri = bedel/1,15 olacak seviye.
2) Bu seviyeyi sadece nesnel verilerle tahmin eden sırt regresyonu: milli oyuncu, süre payı, gol katkısı oranı, yaş,
   mevki, kulüp gücü (log), lig tabanı (log). Dışarıda bırakmalı doğrulama ile hatası ölçülür.
3) Herkese uygulanır; editör seviyesi kuraldan 1'den fazla sapan oyuncular işaretlenir -> data/level_flags.json
Kullanım: python3 tools/level_rule.py [lig]   (lig verilirse o ligin işaretlilerini yazdırır)"""
import json, math, os, statistics as S, sys
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import fit, valuation as v1, valuation_v2 as V  # noqa: E402

ROOT = fit.ROOT
B2 = {l["id"]: l["base"] for l in json.load(open(os.path.join(ROOT, "data", "leagues_v2.json"), encoding="utf-8"))}
EXCL = {"suudi-pro-lig", "brezilya-serie-a", "mls"}


def feats(p, c):
    _, share = v1.time_f(p, c)
    exp = v1.EXPECTED_GA[p["pos"]]
    ga = None
    if exp and p.get("goals") is not None and (p.get("apps") or 0) >= 3:
        ga = ((p["goals"] or 0) + .7 * (p.get("assists") or 0)) / p["apps"] / exp
    a = p["age"]
    return {"sabit": 1, "milli": 1 if p.get("intl") else 0, "sure": share,
            "katki": math.log(.25 + min(ga, 3)) if ga is not None else 0, "katki_yok": 1 if ga is None else 0,
            "genc": 1 if a <= 21 else 0, "yasli": max(0, a - 29) / 5,
            "kulup": math.log(c.get("strength") or 1.0), "lig": math.log(B2[c["league"]["id"]] / 10),
            "KL": 1 if p["pos"] == "KL" else 0, "DF": 1 if p["pos"] == "DF" else 0, "FV": 1 if p["pos"] == "FV" else 0}


def implied(r):
    p = dict(r["p"]); p["class"] = 5
    v5 = V.value(p, r["c"], B2[r["lg"]])[0]
    return 5 + (math.log(r["fee"] / 1.15) - math.log(max(v5, .01))) / math.log(V.P["class_k"])


def ridge(X, y, lam=3.0):
    ks = list(X[0]); n = len(ks)
    A = [[sum(x[a] * x[b] for x in X) + (lam if a == b and a != "sabit" else 0) for b in ks] + [sum(x[a] * t for x, t in zip(X, y))] for a in ks]
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(A[r][i])); A[i], A[piv] = A[piv], A[i]
        for r in range(n):
            if r != i and A[i][i]:
                f = A[r][i] / A[i][i]; A[r] = [u - f * w for u, w in zip(A[r], A[i])]
    return {k: A[i][n] / A[i][i] for i, k in enumerate(ks)}


def pred(b, x):
    return sum(b[k] * x[k] for k in b)


if __name__ == "__main__":
    w = fit.load_world(); fit.model(w)
    rows = [r for r in fit.anchors(w) if r["lg"] not in EXCL]
    X = [feats(r["p"], r["c"]) for r in rows]; y = [implied(r) for r in rows]
    b = ridge(X, y)
    loo = [y[i] - pred(ridge(X[:i] + X[i + 1:], y[:i] + y[i + 1:]), X[i]) for i in range(len(y))]
    ed = [r["p"]["class"] - t for r, t in zip(rows, y)]
    print(f"{len(y)} bedel | kural (dışarıda bırakmalı) seviye hatası RMS {math.sqrt(S.mean([e * e for e in loo])):.2f}"
          f" | editör seviyesi hatası RMS {math.sqrt(S.mean([e * e for e in ed])):.2f} | ortalama sapma {S.mean(ed):+.2f}")
    print("katsayılar:", {k: round(v, 2) for k, v in b.items()})
    flags = {}
    for lid, (lg, cl) in w.items():
        for c in cl:
            for p in c["players"]:
                rule = round(pred(b, feats(p, c)) * 2) / 2
                if abs(p["class"] - rule) > 1:
                    flags.setdefault(lid, []).append({"oyuncu": p["name"], "kulup": c["slug"], "editor": p["class"], "kural": rule,
                                                      "yas": p["age"], "mevki": p["pos"], "mac": p.get("apps"), "milli": bool(p.get("intl"))})
    json.dump({"katsayilar": b, "isaretli": flags}, open(os.path.join(ROOT, "data", "level_flags.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tot = sum(len(cl2["players"]) for _, cl in w.values() for cl2 in cl)
    print(f"işaretli: {sum(len(v) for v in flags.values())} / {tot} oyuncu")
    for lid, L in sorted(flags.items(), key=lambda t: -len(t[1])):
        print(f"  {lid:24} {len(L)}")
    if len(sys.argv) > 1:
        for f in sorted(flags.get(sys.argv[1], []), key=lambda f: -(abs(f["editor"] - f["kural"]))):
            print(f"   {f['oyuncu'][:22]:22} {f['kulup'][:14]:14} editör {f['editor']:<4} kural {f['kural']:<4} yaş {f['yas']} {f['mevki']} maç {f['mac']} {'milli' if f['milli'] else ''}")
