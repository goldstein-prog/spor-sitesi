"""Bu sezon A milli takımda oynayan oyuncular (ESPN oyuncu özeti: istatistik süzgecindeki takımlar arasında milli takım).
Çıktı: data/intl.json  {oyuncu_slug@kulüp_slug: {"nt": "Denmark", "comps": [...]}}  + kulüp roster önbelleği.
Kullanım: python3 tools/intl.py <lig> [<lig> ...] | all     (önbellekli, kaldığı yerden devam eder)"""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from espn_fetch import ESPN, API, load_map  # noqa: E402
from update_squad import key  # noqa: E402

OUT = os.path.join(ROOT, "data", "intl.json")
CACHE = os.path.join(ROOT, "tools", "raw", "intl_cache.json")
OV = "https://site.web.api.espn.com/apis/common/v3/sports/soccer/athletes/{}/overview"
YOUTH = re.compile(r"\bU-?\d{2}\b|Olympic|Under", re.I)


def get(u):
    for i in range(4):
        r = subprocess.run(["curl", "-s", "-m", "20", u], capture_output=True, text=True)
        try:
            return json.loads(r.stdout)
        except Exception:
            time.sleep(2 * (i + 1))
    return {}


def overview(aid, club_espn_ids):
    j = get(OV.format(aid))
    f = [x for x in (j.get("statistics") or {}).get("filters", []) if x["name"] == "team"]
    nts = []
    for o in (f[0]["options"] if f else []):
        comps = [m["displayValue"] for m in o.get("menu", {}).get("options", [])]
        intl_comp = any(re.search(r"(?i)world cup|nations league|international friendly|european championship|\beuro 20|copa am|africa cup|asian cup|gold cup", c)
                        and not re.search(r"(?i)women|club", c) for c in comps)
        if o["value"] not in club_espn_ids and intl_comp and not YOUTH.search(o["displayValue"]):
            nts.append({"nt": o["displayValue"], "comps": comps})
    return nts[0] if nts else None


def run(leagues):
    data = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    m = load_map()
    club_ids = {v["id"] for lg in m.values() for v in lg.values()}
    for lg in leagues:
        if lg not in ESPN or lg not in m:
            continue
        jobs = []
        for slug, t in m[lg].items():
            p = os.path.join(ROOT, "data", "clubs", lg, f"{slug}.json")
            if not os.path.exists(p):
                continue
            club = json.load(open(p, encoding="utf-8"))
            ck = f"roster:{lg}:{slug}"
            if ck not in cache:
                q = "?season=2026" if lg == "mls" else ""
                r = get(f"{API}/{ESPN[lg]}/teams/{t['id']}/roster{q}")
                cache[ck] = [(a["id"], a["displayName"]) for a in r.get("athletes", [])]
            byname = {key(n): i for i, n in cache[ck]}
            for pl in club["players"]:
                aid = byname.get(key(pl["name"]))
                if aid and f"ov:{aid}" not in cache:
                    jobs.append(aid)
        with ThreadPoolExecutor(6) as ex:
            for aid, res in zip(jobs, ex.map(lambda a: overview(a, club_ids), jobs)):
                cache[f"ov:{aid}"] = res
        for slug, t in m[lg].items():
            p = os.path.join(ROOT, "data", "clubs", lg, f"{slug}.json")
            if not os.path.exists(p):
                continue
            club = json.load(open(p, encoding="utf-8"))
            byname = {key(n): i for i, n in cache.get(f"roster:{lg}:{slug}", [])}
            for pl in club["players"]:
                aid = byname.get(key(pl["name"]))
                r = cache.get(f"ov:{aid}") if aid else None
                k = f"{key(pl['name'])}@{slug}"
                if r:
                    data[k] = r
                else:
                    data.pop(k, None)
        json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
        json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(lg, len(jobs), "yeni sorgu; milli:", sum(1 for k in data if k.endswith(tuple("@" + s for s in m[lg]))), flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    run(list(ESPN) if a == ["all"] else a)
