"""API-Football (TFF kulüpleri için kullanılmaz: adlar "spor" ekleri yüzünden yanlış eşleşiyor)
 (ücretsiz paket: günde 100 istek; yalnız 2022-2024 sezonları) ile kulüp stat/şehir/kapasite bilgisi.
Bu sezonun kadro/puan verisi için KULLANILMAZ (ücretsiz paket vermiyor; geçen sezon verisi eklenmez).
Anahtar ortamda saklı; ağ vekili ekler (koddaki değer yer tutucu).
Kullanım: python3 tools/apifootball.py venues <bizim lig> [<bizim lig> ...]   (önbellekli: aynı istek tekrar atılmaz)
          python3 tools/apifootball.py kota"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from update_squad import key  # noqa: E402
import difflib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(ROOT, "tools", "raw", "apifootball")
API = "https://v3.football.api-sports.io"
# bizim lig -> (API-Football lig no, ücretsiz pakette açık en yeni sezon)
LEAGUES = {"eredivisie": (88, 2024), "belcika-pro-lig": (144, 2024), "iskocya-premiership": (179, 2024),
           "avusturya-bundesliga": (218, 2024), "yunanistan-super-lig": (197, 2024), "danimarka-superliga": (119, 2024),
           "eliteserien": (103, 2024), "allsvenskan": (113, 2024), "rusya-premier-lig": (235, 2024)}


def get(path):
    os.makedirs(RAW, exist_ok=True)
    fn = os.path.join(RAW, path.strip("/").replace("/", "_").replace("?", "__").replace("&", "_").replace("=", "-") + ".json")
    if os.path.exists(fn):
        return json.load(open(fn, encoding="utf-8"))
    r = subprocess.run(["curl", "-s", "-m", "30", "-H", "x-apisports-key: proxy-injected", API + path], capture_output=True, text=True)
    j = json.loads(r.stdout or "{}")
    if j.get("errors"):
        print("API hatası:", j["errors"])
        return j
    json.dump(j, open(fn, "w", encoding="utf-8"), ensure_ascii=False)
    time.sleep(12)  # dakikada 10 istek sınırı; aşılırsa hesap askıya alınıyor (1 Ara 2026'da oldu)
    return j


def best(name, teams):
    k = key(name)
    scored = [(difflib.SequenceMatcher(None, k, key(t["team"]["name"])).ratio(), t) for t in teams]
    for t in teams:  # içerme (ör. "Feyenoord Rotterdam" ~ "Feyenoord")
        tk = key(t["team"]["name"])
        if tk and (tk in k or k in tk):
            scored.append((0.95, t))
    s, t = max(scored, key=lambda x: x[0]) if scored else (0, None)
    return t if s >= 0.75 else None


MATCH = []
SEARCH = "--aramasiz" not in sys.argv


def venues(leagues):
    caps_p = os.path.join(ROOT, "data", "club_capacity.json")
    caps = json.load(open(caps_p, encoding="utf-8"))
    for lg in leagues:
        lid, season = LEAGUES[lg]
        if lg.startswith("tff"):  # kulüpler ligler arasında inip çıktığından Türkiye'nin tüm kademeleri ve son 3 sezon
            seen, teams = set(), []
            for l2 in (203, 204, 205, 552):
                for s2 in (2024, 2023, 2022):
                    for t in get(f"/teams?league={l2}&season={s2}").get("response", []):
                        if t["team"]["id"] not in seen:
                            seen.add(t["team"]["id"]); teams.append(t)
        else:
            teams = get(f"/teams?league={lid}&season={season}").get("response", [])
        d = os.path.join(ROOT, "data", "clubs", lg)
        miss = []
        for f in sorted(os.listdir(d)):
            c = json.load(open(os.path.join(d, f), encoding="utf-8"))
            t = best(c["name"], teams)
            if not t and SEARCH:  # o sezon ligde değilse adla ara (1 istek)
                q = max(c["name"].replace(".", " ").split(), key=len)
                t = best(c["name"], [x for x in get(f"/teams?search={q}").get("response", []) if x["team"].get("country") == (teams[0]["team"].get("country") if teams else None)])
            if t:
                MATCH.append((lg, c["name"], t["team"]["name"], (t["venue"] or {}).get("capacity")))
            if not t:
                miss.append(c["name"])
                continue
            v = t["venue"] or {}
            ch = False
            if not c.get("city") and v.get("city"):
                c["city"] = v["city"].split(",")[0].strip(); ch = True
            if not c.get("stadium") and v.get("name"):
                c["stadium"] = v["name"]; ch = True
            if ch:
                json.dump(c, open(os.path.join(d, f), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            if not (caps.get(c["slug"]) or {}).get("capacity") and v.get("capacity"):
                caps[c["slug"]] = {"capacity": v["capacity"], "source": f"api-football:{t['team']['id']}"}
        print(f"{lg}: {len(os.listdir(d)) - len(miss)}/{len(os.listdir(d))} eşleşti; eşleşmeyen: {miss}")
    json.dump(caps, open(caps_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for m in MATCH:
        if key(m[1]) != key(m[2]):
            print("  kontrol:", m)


if __name__ == "__main__":
    if sys.argv[1] == "kota":
        r = subprocess.run(["curl", "-s", "-H", "x-apisports-key: proxy-injected", API + "/status"], capture_output=True, text=True)
        j = json.loads(r.stdout)
        print(j["response"]["requests"] if isinstance(j.get("response"), dict) else j)
    else:
        venues([a for a in sys.argv[2:] if not a.startswith("--")])
