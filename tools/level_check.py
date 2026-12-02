"""Seviye denetimi (kanıta dayalı): oyuncu için ödenmiş bir bonservis varsa ve oyuncu hâlâ bedeli ödeyen kulüpteyse,
o bedelin ima ettiği seviye hesaplanır (v2 formülü, yaş farkı düzeltilmiş). Editör seviyesi bundan 1 puandan fazla
saparsa işaretlenir. Bedeli olmayan oyuncuda editör seviyesi geçerli kalır (kanıt yoksa görüş değiştirilmez).
Kaynak: data/fees_2026.json (2026 yazı) + data/fees_history.json (2024 yazı - 2025/26) + tools/fit.py çapaları.
Kullanım: python3 tools/level_check.py [lig]   -> data/level_flags.json"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import fit, valuation as v1, valuation_v2 as V  # noqa: E402
from update_squad import key  # noqa: E402

ROOT = fit.ROOT
B2 = {l["id"]: l["base"] for l in json.load(open(os.path.join(ROOT, "data", "leagues_v2.json"), encoding="utf-8"))}
NOW = 2026.92


def same_club(a, b):
    ka, kb = set(key(a).split()) - {"fc", "sk", "fk", "cf", "afc", "sc", "jk", "as", "ac", "football", "club"}, set(key(b).split())
    return bool(ka & kb)


def implied(p, c, fee, season):
    q = dict(p); q["class"] = 5
    v5 = V.value(q, c, B2[c["league"]["id"]])[0]
    yrs = max(0.0, NOW - season)
    adj = v1.age_f(p["age"]) / v1.age_f(max(16, round(p["age"] - yrs)))  # bedel ödendiğinden bu yana yaş etkisi
    return 5 + (math.log(fee * adj / 1.15) - math.log(max(v5, .01))) / math.log(V.P["class_k"])


if __name__ == "__main__":
    V.EVID.clear()  # ima edilen seviye, eski kanıt harmanlaması olmadan hesaplanmalı (döngüsel olmasın)
    w = fit.load_world(); fit.model(w)
    idx = {}
    for lid, (lg, cl) in w.items():
        for c in cl:
            for p in c["players"]:
                idx.setdefault(key(p["name"]), []).append((p, c))
    ev = []
    for f in json.load(open(os.path.join(ROOT, "data", "fees_2026.json"), encoding="utf-8")):
        ev.append((f["player"], f["to"], f["fee_eur_m"], 2026.6))
    for f in json.load(open(os.path.join(ROOT, "data", "fees_history.json"), encoding="utf-8")):
        ev.append((f["player"], f["to"], f["fee_eur_m"], f["season"]))
    ev += [(n, None, fee, 2026.6) for n, fee in fit.BEDELLER + fit.EXTRA]  # 2026 yazı çapaları (kulüp yazılı değil: ad tekse)
    best = {}
    for n, to, fee, season in ev:
        hits = idx.get(key(n), []) or idx.get(key(n).replace("aleksey", "alexey").replace("aleksandr", "alexander"), [])
        for p, c in hits:
            if (to is None and len(hits) == 1) or (to and (same_club(c["name"], to) or same_club(to, c["name"]))):
                k = (p["name"], c["slug"])
                if k not in best or best[k][3] < season:  # en yeni bedel
                    best[k] = (p, c, fee, season)
    flags, checked, evid = {}, 0, {}
    for (nm, cs), (p, c, fee, season) in best.items():
        if fee < .3:
            continue
        checked += 1
        imp = round(implied(p, c, fee, season) * 2) / 2
        evid[f"{key(nm)}@{cs}"] = {"kanit": imp, "bedel": fee, "sezon": season}
        if abs(p["class"] - imp) > 1:
            flags.setdefault(c["league"]["id"], []).append({"oyuncu": nm, "kulup": cs, "editor": p["class"], "kanit": imp,
                                                           "bedel": fee, "sezon": season, "yas": p["age"], "mac": p.get("apps")})
    json.dump(flags, open(os.path.join(ROOT, "data", "level_flags.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(evid, open(os.path.join(ROOT, "data", "level_evidence.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"bedel kanıtı olan oyuncu: {checked}; seviyesi 1'den fazla sapan: {sum(len(v) for v in flags.values())}")
    for lid, L in sorted(flags.items(), key=lambda t: -len(t[1])):
        print(f"  {lid:22} {len(L)}")
    lg = sys.argv[1] if len(sys.argv) > 1 else None
    for lid, L in flags.items():
        if lg and lid != lg:
            continue
        for f in sorted(L, key=lambda f: -abs(f["editor"] - f["kanit"])):
            print(f"   {lid[:10]:10} {f['oyuncu'][:22]:22} {f['kulup'][:14]:14} editör {f['editor']:<4} kanıt {f['kanit']:<4} (bedel {f['bedel']:.1f} mn, {int(f['sezon'])}, yaş {f['yas']}, maç {f['mac']})")
