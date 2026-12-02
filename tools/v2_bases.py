"""Formül v2 için lig tabanlarını bedellerle ayarlar -> data/leagues_v2.json (siteye bağlı değil).
Kurallar (v1 ile aynı): bedeli olan ligler büzülmeli düzeltme n/(n+5) (n<=2 ise n/(n+10)); TFF ligleri Süper Lig'e;
ikinci ligler ana lig + Championship kanıtının yarısı; diğerleri genel düzey. Suudi/MLS/Brezilya ithal bedelleri hariç."""
import json, math, os, sys, statistics as S
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import fit, valuation_v2 as V  # noqa: E402

ROOT = fit.ROOT
EXCL = {"suudi-pro-lig", "brezilya-serie-a", "mls"}
SECOND = {"laliga-2": "la-liga", "serie-b": "serie-a", "2-bundesliga": "bundesliga", "ligue-2": "ligue-1", "liga-portugal-2": "liga-portugal"}

if __name__ == "__main__":
    w = fit.load_world(); fit.model(w)
    rows = [r for r in fit.anchors(w) if r["lg"] not in EXCL]
    raw = {}
    for r in rows:
        v = V.value(r["p"], r["c"], r["c"]["league"]["base"])[0]
        raw.setdefault(r["lg"], []).append(math.log(r["fee"] / 1.15) - math.log(max(v, .01)))
    G = S.mean(x for L in raw.values() for x in L)
    corr = {lg: G + (S.mean(L) - G) * len(L) / (len(L) + (5 if len(L) > 2 else 10)) for lg, L in raw.items() if len(L) >= 2}
    extra = (corr["championship"] - corr["premier-lig"]) / 2
    L = json.load(open(os.path.join(ROOT, "data", "leagues.json"), encoding="utf-8"))
    for l in L:
        i = l["id"]
        f = corr[i] if i in corr else corr["super-lig"] if i.startswith("tff") else corr[SECOND[i]] + extra if i in SECOND else G
        l["base_v1"] = l["base"]
        l["base"] = round(l["base"] * math.exp(f), 2)
        l["base_src"] = "bedel" if i in corr else "tahmin"
        print(f"{i:24} {l['base_v1']:7.2f} -> {l['base']:7.2f}  {l['base_src']}{' n=' + str(len(raw[i])) if i in raw else ''}")
    json.dump(L, open(os.path.join(ROOT, "data", "leagues_v2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
