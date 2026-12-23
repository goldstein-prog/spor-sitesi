"""Maç verisi (ESPN): fikstür, son sonuçlar, muhtemel 11, kadro dışı uyarıları, form -> data/matches/<lig>.json

Kullanım: python3 tools/matches.py [lig ...]   (varsayılan: ESPN'deki tüm ligler)

MATCH_LEAGUES (7 üst lig): tam önizleme (muhtemel/resmî 11, kadro dışı, form).
Diğer ESPN ligleri: hafif mod, sadece fikstür ve skor (lig başına günde bir /scoreboard isteği).

Kaynak: site.api.espn.com
- takım fikstürü: /teams/<id>/schedule (oynanmış) ve ?fixture=true (oynanacak)
- maç özeti: /summary?event=<id> (kadrolar: ilk 11, diziliş, dizilişteki yer)
Muhtemel 11 = takımın son maçındaki ilk 11 ve dizilişi (resmî 11 açıklanınca o maçın kendi kadrosu kullanılır).
Kadro dışı uyarısı: son 3 maçın en az 2'sinde ilk 11'e çıkıp son maçın kadrosunda (ilk 11 + yedek) olmayan oyuncu.
Cezalı: son maçta kırmızı kart gören oyuncu (ESPN kart istatistiği). Sakatlık verisi kaynakta yok.
Tamamlanmış maç özetleri önbelleğe alınır (tools/raw/matches/events.json), değişmezler.
Biten maçların dakika dakika olayları (gol, kart, oyuncu değişikliği) ve istatistikleri de bir kez çekilip
tools/raw/matches/details.json'da saklanır; maç sayfası bunları tarayıcıdan ayrıca istek atmadan gösterir.
"""
import concurrent.futures, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from espn_fetch import API, ESPN, ROOT, get, load_map  # noqa: E402

MATCH_LEAGUES = ["super-lig", "premier-lig", "la-liga", "serie-a", "bundesliga", "ligue-1", "liga-portugal"]
DAYS_AHEAD, DAYS_BACK = 8, 8
CACHE = os.path.join(ROOT, "tools", "raw", "matches", "events.json")
OUT = os.path.join(ROOT, "data", "matches")
DETAILS = os.path.join(ROOT, "tools", "raw", "matches", "details.json")
# ESPN istatistik adı -> sitede gösterilen ad (sırasıyla)
STATS = [("possessionPct", "Topla oynama (%)"), ("totalShots", "Şut"), ("shotsOnTarget", "İsabetli şut"),
         ("wonCorners", "Korner"), ("foulsCommitted", "Faul"), ("offsides", "Ofsayt"), ("saves", "Kurtarış"),
         ("yellowCards", "Sarı kart"), ("redCards", "Kırmızı kart")]


def event_kind(t):
    t = (t or "").lower()
    if "own-goal" in t or "own goal" in t:
        return "og"
    if "penalty" in t and ("missed" in t or "saved" in t):
        return "pm"
    if "goal" in t or ("penalty" in t and "scored" in t):
        return "pg" if "penalty" in t else "g"
    if "yellow" in t and "red" in t:
        return "yr"
    if "red" in t:
        return "r"
    if "yellow" in t:
        return "y"
    if "substitution" in t:
        return "s"
    return None


def match_detail(code, eid, dcache):
    """Biten maçın olayları ve istatistikleri; bir kez çekilir, sonra önbellekten gelir."""
    if eid in dcache:
        return dcache[eid]
    j = safe_get(f"{API}/{code}/summary?event={eid}")
    comp = (j.get("header", {}).get("competitions") or [{}])[0]
    if not comp.get("status", {}).get("type", {}).get("completed"):
        return None
    side = {c["team"]["id"]: c["homeAway"] for c in comp.get("competitors", []) if c.get("team")}
    events = []
    for k in j.get("keyEvents", []):
        kind = event_kind((k.get("type") or {}).get("type"))
        if not kind:
            continue
        who = [(p.get("athlete") or {}).get("displayName", "") for p in k.get("participants") or []]
        events.append({"min": (k.get("clock") or {}).get("displayValue", ""), "half": (k.get("period") or {}).get("number", 1),
                       "k": kind, "s": side.get((k.get("team") or {}).get("id"), "home"),
                       "who": who[0] if who else "", "out": who[1] if kind == "s" and len(who) > 1 else ""})
    stats = {}
    for t in (j.get("boxscore") or {}).get("teams", []):
        ha = side.get((t.get("team") or {}).get("id"))
        vals = {x.get("name"): x.get("displayValue") for x in t.get("statistics", [])}
        if ha:
            stats[ha] = {k: vals.get(k) for k, _ in STATS}
    att = (j.get("gameInfo") or {}).get("attendance")
    res = {"events": events, "stats": stats if len(stats) == 2 else {}, "attendance": att or None}
    dcache[eid] = res
    return res


def add_details(code, matches):
    dcache = json.load(open(DETAILS, encoding="utf-8")) if os.path.exists(DETAILS) else {}
    done = [m for m in matches if m["completed"]]
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda m: match_detail(code, m["id"], dcache), done))
    for m, d in zip(done, res):
        if d:
            d.setdefault("date", m["date"])
            m["detail"] = {k: v for k, v in d.items() if k != "date"}
    # sitede artık görünmeyen eski maçlar silinir, dosya büyümez
    old = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=DAYS_BACK + 3)).isoformat()
    dcache = {k: v for k, v in dcache.items() if v.get("date", "9") >= old[:10]}
    os.makedirs(os.path.dirname(DETAILS), exist_ok=True)
    json.dump(dcache, open(DETAILS, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


def safe_get(url):
    try:
        return get(url)
    except RuntimeError:
        return {}


def team_events(code, tid):
    out = []
    for q in ("", "?fixture=true"):
        for e in safe_get(f"{API}/{code}/teams/{tid}/schedule{q}").get("events", []):
            c = e["competitions"][0]
            teams = {x["homeAway"]: x for x in c["competitors"]}
            if "home" not in teams or "away" not in teams:
                continue
            st = c.get("status", e.get("status", {})).get("type", {})
            score = lambda x: (x.get("score") or {}).get("displayValue") if isinstance(x.get("score"), dict) else x.get("score")
            out.append({"id": e["id"], "date": e["date"], "state": st.get("state"), "status": st.get("name"), "completed": st.get("completed", False),
                        "home": teams["home"]["team"]["id"], "away": teams["away"]["team"]["id"],
                        "hs": score(teams["home"]), "as": score(teams["away"]),
                        "venue": (c.get("venue") or {}).get("fullName", "")})
    return out


def lineup(code, eid, cache):
    if eid in cache:
        return cache[eid]
    j = safe_get(f"{API}/{code}/summary?event={eid}")
    res = {}
    for r in j.get("rosters", []):
        players = []
        for p in r.get("roster", []):
            stats = {s.get("name"): s.get("value") for s in (p.get("stats") or [])}
            players.append({"name": p["athlete"]["displayName"], "jersey": p.get("jersey"), "starter": p.get("starter", False),
                            "place": int(p["formationPlace"]) if str(p.get("formationPlace") or "").isdigit() else None,
                            "pos": (p.get("position") or {}).get("abbreviation", ""),
                            "red": bool(stats.get("redCards"))})
        res[r["team"]["id"]] = {"formation": r.get("formation"), "players": players}
    status = (j.get("header", {}).get("competitions") or [{}])[0].get("status", {}).get("type", {})
    if status.get("completed") and res:
        cache[eid] = res
    return res


def form(evs, tid):
    out = []
    for e in sorted([e for e in evs if e["completed"]], key=lambda e: e["date"])[-5:]:
        try:
            h, a = int(e["hs"]), int(e["as"])
        except (TypeError, ValueError):
            continue
        mine, other = (h, a) if e["home"] == tid else (a, h)
        out.append("G" if mine > other else "B" if mine == other else "M")
    return out


def team_view(code, tid, evs, cache, official=None):
    done = sorted([e for e in evs if e["completed"]], key=lambda e: e["date"])
    last = [lineup(code, e["id"], cache).get(tid) for e in done[-3:]]
    last = [x for x in last if x]
    if official:  # resmî kadro açıklandı
        src, lu = "resmî", official
    elif last:
        src, lu = "son maç", last[-1]
    else:
        return {"source": None, "formation": None, "xi": [], "out": [], "banned": []}
    xi = sorted([p for p in lu["players"] if p["starter"]], key=lambda p: p["place"] or 99)
    out, banned = [], []
    if not official and len(last) >= 2:
        in_last = {p["name"] for p in last[-1]["players"]}
        starts = {}
        for l in last:
            for p in l["players"]:
                if p["starter"]:
                    starts[p["name"]] = starts.get(p["name"], 0) + 1
        out = [n for n, c in starts.items() if c >= 2 and n not in in_last]
    if last:
        banned = [p["name"] for p in last[-1]["players"] if p["red"]]
    if not official:
        xi = [p for p in xi if p["name"] not in banned]
    return {"source": src, "formation": lu.get("formation"), "xi": [{"name": p["name"], "jersey": p["jersey"], "place": p["place"],
            "pos": p["pos"]} for p in xi], "out": out, "banned": banned}


def run_light(league):
    """Sadece fikstür/skor: /scoreboard?dates=YYYYMMDD (tarih aralığı sorgusu ESPN'de çalışmıyor, gün gün)."""
    code = ESPN[league]
    inv = {v["id"]: s for s, v in load_map().get(league, {}).items()}
    now = datetime.datetime.now(datetime.timezone.utc)
    days = [(now + datetime.timedelta(days=i)).strftime("%Y%m%d") for i in range(-DAYS_BACK, DAYS_AHEAD + 1)]
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        boards = list(ex.map(lambda d: safe_get(f"{API}/{code}/scoreboard?dates={d}"), days))
    if not any(b.get("events") is not None for b in boards):
        print(f"{league}: ESPN yanıt vermedi, eski dosya korunuyor")
        return
    events = {}
    for b in boards:
        for e in b.get("events", []):
            c = e["competitions"][0]
            teams = {x["homeAway"]: x for x in c["competitors"]}
            if "home" not in teams or "away" not in teams:
                continue
            h, a = teams["home"]["team"]["id"], teams["away"]["team"]["id"]
            if h not in inv or a not in inv:
                continue
            st = c.get("status", {}).get("type", {})
            d = datetime.datetime.fromisoformat(e["date"].replace("Z", "+00:00"))
            if not (now - datetime.timedelta(days=DAYS_BACK) <= d <= now + datetime.timedelta(days=DAYS_AHEAD)):
                continue
            events[e["id"]] = {"id": e["id"], "league": league, "date": e["date"], "state": st.get("state"),
                               "status": st.get("name"), "completed": st.get("completed", False), "home": inv[h], "away": inv[a],
                               "hs": teams["home"].get("score"), "as": teams["away"].get("score"),
                               "venue": (c.get("venue") or {}).get("fullName", ""), "light": True}
    matches = sorted(events.values(), key=lambda m: m["date"])
    add_details(code, matches)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"updated": now.isoformat(timespec="minutes"), "matches": matches},
              open(os.path.join(OUT, f"{league}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    up = sum(1 for m in matches if not m["completed"])
    print(f"{league}: {len(matches)} maç ({up} oynanacak, hafif)")


def run(league):
    code = ESPN[league]
    mp = load_map().get(league, {})
    inv = {v["id"]: s for s, v in mp.items()}
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    now = datetime.datetime.now(datetime.timezone.utc)
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        per_team = dict(zip(inv, ex.map(lambda t: team_events(code, t), inv)))
    events = {}
    for tid, evs in per_team.items():
        for e in evs:
            if e["home"] in inv and e["away"] in inv:
                events[e["id"]] = e
    matches = []
    for e in sorted(events.values(), key=lambda e: e["date"]):
        d = datetime.datetime.fromisoformat(e["date"].replace("Z", "+00:00"))
        if not (now - datetime.timedelta(days=DAYS_BACK) <= d <= now + datetime.timedelta(days=DAYS_AHEAD)):
            continue
        m = {"id": e["id"], "league": league, "date": e["date"], "state": e["state"], "status": e["status"], "completed": e["completed"],
             "home": inv[e["home"]], "away": inv[e["away"]], "hs": e["hs"], "as": e["as"], "venue": e["venue"]}
        if not e["completed"]:
            official = lineup(code, e["id"], cache) if d - now < datetime.timedelta(hours=3) else {}
            for side, tid in (("home_team", e["home"]), ("away_team", e["away"])):
                prior = [x for x in per_team[tid] if x["date"] < e["date"]]
                m[side] = {**team_view(code, tid, prior, cache, (official or {}).get(tid)), "form": form(prior, tid)}
        matches.append(m)
    add_details(code, matches)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    os.makedirs(OUT, exist_ok=True)
    json.dump({"updated": now.isoformat(timespec="minutes"), "matches": matches},
              open(os.path.join(OUT, f"{league}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    up = sum(1 for m in matches if not m["completed"])
    print(f"{league}: {len(matches)} maç ({up} oynanacak)")


if __name__ == "__main__":
    for lg in sys.argv[1:] or list(ESPN):
        (run if lg in MATCH_LEAGUES else run_light)(lg)
