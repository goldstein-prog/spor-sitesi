"""ESPN API veri aracı: kadrolar ve puan durumları (ana veri kaynağı).

Kullanım:
  python3 tools/espn_fetch.py map <lig|all>        ESPN takım kimliklerini kulüplerimizle eşler -> data/espn_teams.json
  python3 tools/espn_fetch.py fetch <lig|all>      kadroları çeker -> tools/raw/<lig>/<kulüp>.txt
  python3 tools/espn_fetch.py diff <lig|all>       çekilen kadroyu sitedekiyle karşılaştırır (yazmaz)
  python3 tools/espn_fetch.py apply <lig|all>      kadroları siteye uygular (tools/update_squad.py; seviyeler ve değerler korunur)
  python3 tools/espn_fetch.py standings <lig|all>  puan durumunu çeker -> data/standings/<lig>.json

Ham satır biçimi: Ad|No|Mevki|Yaş|Uyruk|Maç|Yedek|Gol|Asist (lig maçları, güncel sezon).
"""
import collections, datetime, html, json, os, re, subprocess, sys, time, unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, ROOT)
from update_squad import key, match, update  # noqa: E402

ESPN = {"super-lig": "tur.1", "premier-lig": "eng.1", "la-liga": "esp.1", "serie-a": "ita.1",
        "bundesliga": "ger.1", "ligue-1": "fra.1", "liga-portugal": "por.1",
        "championship": "eng.2", "laliga-2": "esp.2", "serie-b": "ita.2", "2-bundesliga": "ger.2", "ligue-2": "fra.2",
        "eredivisie": "ned.1", "belcika-pro-lig": "bel.1", "iskocya-premiership": "sco.1", "avusturya-bundesliga": "aut.1", "yunanistan-super-lig": "gre.1", "danimarka-superliga": "den.1", "eliteserien": "nor.1", "allsvenskan": "swe.1", "rusya-premier-lig": "rus.1",
        "mls": "usa.1", "brezilya-serie-a": "bra.1", "arjantin-lpf": "arg.1", "meksika-liga-mx": "mex.1", "kolombiya-primera-a": "col.1", "sili-primera": "chi.1", "suudi-pro-lig": "ksa.1", "j1-lig": "jpn.1", "cin-super-lig": "chn.1", "a-league": "aus.1", "hindistan-super-lig": "ind.1", "guney-afrika-premiership": "rsa.1"}
# yeni oyuncuların varsayılan / genç (19 yaş ve altı) seviyesi; listede olmayan lig 5 / 4.5
DEFAULTS = {"championship": (4.5, 4.0), "2-bundesliga": (4.5, 4.0), "laliga-2": (4.0, 3.5), "serie-b": (4.0, 3.5),
            "ligue-2": (4.0, 3.5), "liga-portugal-2": (4.0, 3.5),
            "eredivisie": (4.5, 4.0), "belcika-pro-lig": (4.5, 4.0), "iskocya-premiership": (4.0, 3.5),
            "avusturya-bundesliga": (4.0, 3.5), "yunanistan-super-lig": (4.0, 3.5), "danimarka-superliga": (4.0, 3.5),
            "eliteserien": (4.0, 3.5), "allsvenskan": (4.0, 3.5), "rusya-premier-lig": (4.0, 3.5),
            "polonya-ekstraklasa": (4.0, 3.5), "cekya-chance-liga": (4.0, 3.5), "isvicre-super-lig": (4.0, 3.5), "ukrayna-premier-lig": (4.0, 3.5), "romanya-superliga": (4.0, 3.5),  # tools/resmi_ligler.py
            "mls": (4.0, 3.5), "brezilya-serie-a": (4.5, 4.0), "arjantin-lpf": (4.0, 3.5), "meksika-liga-mx": (4.0, 3.5), "kolombiya-primera-a": (3.5, 3.0), "sili-primera": (3.5, 3.0), "suudi-pro-lig": (4.5, 4.0), "j1-lig": (4.0, 3.5), "cin-super-lig": (3.5, 3.0), "a-league": (3.0, 2.5), "hindistan-super-lig": (2.5, 2.0), "guney-afrika-premiership": (3.0, 2.5)}
API = "https://site.api.espn.com/apis/site/v2/sports/soccer"
STAND = "https://site.api.espn.com/apis/v2/sports/soccer"
# ESPN'de bu sezonun verisi için ek sorgu: MLS kadrosu sezon belirtilmezse istatistiksiz geliyor; Kolombiya'da normal sezon ayrı tür
ROSTER_Q = {"mls": "?season=2026"}
STAND_Q = {"kolombiya-primera-a": "?seasontype=5"}
MAP_FILE = os.path.join(ROOT, "data", "espn_teams.json")
# Eşleşmeyen ESPN adları (normalize) -> kulüp slug'ı
MANUAL = {"istanbul basaksehir": "basaksehir", "rizespor": "caykur-rizespor", "amedspor": "amed-sportif-faaliyetler",
          "wolverhampton wanderers": "wolves", "brighton hove albion": "brighton", "internazionale": "inter",
          "athletic club": "athletic-club", "bayern munich": "bayern-munich", "cologne": "fc-koln",
          "estrela da amadora": "estrela", "estrela": "estrela",
          "amed sfk": "amed-sportif-faaliyetler", "erzurum bb": "erzurumspor-fk", "fc cologne": "fc-koln", "stade rennais": "rennes"}

# ESPN'deki doğrulanmış kayıt hataları: (lig, kulüp, ESPN adı) -> düzeltilmiş alanlar (iki kaynakla doğrulandı)
FIXES = {
    ("super-lig", "gaziantep-fk", "Alexandru Maxim"): {"pos": "M", "age": 36},  # ESPN kaydı 2007 doğumlu bir kaleciyle karışmış; d. 8.7.1990, orta saha
    ("liga-portugal", "arouca", "Ivan Martínez"): {"pos": "F", "age": 28},  # Iván Martínez Gonzálvez, d. 17.8.1998, forvet
}

# ESPN kadrosu gerçeğin gerisinde kaldığında (iki kaynakla doğrulanmış resmî transfer işlendi ama ESPN güncellenmedi ya da
# ESPN oyuncuyu resmî ayrılık olmadan listeden çıkardı): ham veriden düşülecek / sitedeki kayıttan korunacak oyuncular.
DROP = {
    ("premier-lig", "tottenham-hotspur", "Richarlison"),  # 24.12.2026 Trabzonspor'a transfer (ESPN + KAP); ESPN hâlâ Tottenham'da
    ("mls", "lafc", "Hugo Lloris"),  # 11.12.2026 futbolu bıraktı (LAFC resmî açıklaması + Reuters/AP)
    ("guney-afrika-premiership", "mamelodi-sundowns", "Arthur"),  # Arthur Sales 1.1.2027'de hayatını kaybetti (kulüp açıklaması)
}
KEEP = {
    ("super-lig", "trabzonspor", "Richarlison"),  # aynı transfer
    ("super-lig", "eyupspor", "Jawad El Yamiq"),  # ESPN kadrodan çıkardı; resmî ayrılık yok (31.12.2026 kontrol)
}


def get(url, tries=4):
    for i in range(tries):
        r = subprocess.run(["curl", "-sL", "-m", "30", "--fail", url], capture_output=True)
        if r.returncode == 0:
            return json.loads(r.stdout)
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"alınamadı: {url}")


def norm(n):
    n = key(n)
    n = re.sub(r"\b(fc|cf|ac|sc|sk|as|ssc|afc|cd|ud|rc|rcd|ca|sl|fk|vfl|vfb|tsg|sv|bsc|ogc|1|04|05|1899|1900|1907|1909|1913|calcio|club|de|futebol|sad|jk|as)\b", " ", n)
    return " ".join(n.split())


def clubs(league):
    d = os.path.join(ROOT, "data", "clubs", league)
    return {f[:-5]: json.load(open(os.path.join(d, f), encoding="utf-8")) for f in sorted(os.listdir(d)) if f.endswith(".json")}


def load_map():
    return json.load(open(MAP_FILE, encoding="utf-8")) if os.path.exists(MAP_FILE) else {}


def do_map(league):
    allmap = load_map()
    ours = clubs(league)
    by = {norm(c["name"]): s for s, c in ours.items()}
    by.update({norm(s.replace("-", " ")): s for s in ours})
    teams = get(f"{API}/{ESPN[league]}/teams")["sports"][0]["leagues"][0]["teams"]
    m, miss = {}, []
    for t in teams:
        t = t["team"]
        nm = t["displayName"]
        k = norm(nm)
        s = MANUAL.get(key(nm)) or by.get(k) or next((v for kk, v in by.items() if kk and k and (kk in k or k in kk)), None)
        if s in ours:
            m[s] = {"id": t["id"], "espn": nm}
        else:
            miss.append(nm)
    allmap[league] = dict(sorted(m.items()))
    json.dump(allmap, open(MAP_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    unmapped = sorted(set(ours) - set(m))
    print(f"{league}: {len(m)}/{len(ours)} eşlendi" + (f"; ESPN'de eşleşmeyen: {miss}" if miss else "") +
          (f"; bizde eşleşmeyen: {unmapped}" if unmapped else ""))


def stat(a):
    cats = (a.get("statistics") or {}).get("splits", {}).get("categories", [])
    d = {s["name"]: s.get("value") for c in cats for s in c.get("stats", [])}
    f = lambda x: "" if d.get(x) is None else str(int(d[x]))
    return f("appearances"), f("subIns"), f("totalGoals"), f("goalAssists")


def raw_path(league, slug):
    return os.path.join(ROOT, "tools", "raw", league, f"{slug}.txt")


def do_fetch(league):
    m = load_map().get(league, {})
    if not m:
        sys.exit(f"{league}: önce 'map' çalıştırın")
    os.makedirs(os.path.join(ROOT, "tools", "raw", league), exist_ok=True)
    for slug, t in m.items():
        j = get(f"{API}/{ESPN[league]}/teams/{t['id']}/roster{ROSTER_Q.get(league, '')}")
        season = (j.get("season") or {}).get("year")
        lines = []
        for a in j.get("athletes", []):
            pos = (a.get("position") or {}).get("abbreviation", "")[:1]
            if pos not in "GDMF" or not pos:
                continue
            apps, sub, g, ast = stat(a)
            name = html.unescape(a["displayName"])
            fx = FIXES.get((league, slug, name), {})
            pos, age = fx.get("pos", pos), fx.get("age", a.get("age") or "")
            lines.append("|".join([name, a.get("jersey") or "", pos, str(age),
                                   a.get("citizenship") or "", apps, sub, g, ast]))
        lines = patch_lines(league, slug, lines)
        open(raw_path(league, slug), "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"{league}/{slug}: {len(lines)} oyuncu (sezon {season})")
        time.sleep(0.3)


def patch_lines(league, slug, lines):
    lines = [l for l in lines if (league, slug, l.split("|")[0]) not in DROP]
    have = {l.split("|")[0] for l in lines}
    keep = [n for (lg, sl, n) in KEEP if lg == league and sl == slug and n not in have]
    if keep:
        c = clubs(league).get(slug)
        for p in (c or {}).get("players", []):
            if p["name"] in keep:
                f = lambda x: "" if x is None else str(x)
                lines.append("|".join([p["name"], f(p.get("num")), {"KL": "G", "DF": "D", "OS": "M", "FV": "F"}[p["pos"]], f(p.get("age")),
                                       p.get("nat") or "", f(p.get("apps")), f(p.get("sub")), f(p.get("goals")), f(p.get("assists"))]))
    return lines


def parse_raw(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        if line.strip():
            p = (line.rstrip("\n").split("|") + [""] * 9)[:9]
            out[key(p[0])] = p
    return out


def do_diff(league):
    rep = []
    for slug, c in clubs(league).items():
        rp = raw_path(league, slug)
        if not os.path.exists(rp):
            rep.append(f"{slug}: ham veri yok")
            continue
        new = parse_raw(rp)
        old = {key(p["name"]): p for p in c["players"]}
        num = lambda x: int(x) if x.strip().isdigit() else None
        for k, v in new.items():
            if num(v[3]) is None and k in old:
                v[3] = str(old[k]["age"])
        m = match(old, [(k, num(v[3]), num(v[1])) for k, v in new.items() if num(v[3]) is not None])
        alias = [f"{old[o]['name']}={new[k][0]}" for k, o in m.items() if k != o]
        gone = [old[o]["name"] for o in old if o not in m.values()]
        came = [v[0] for k, v in new.items() if k not in m and v[3] and
                (int(v[5] or 0) + int(v[6] or 0) > 0 or int(v[3]) > 21)]
        changed = sum(1 for k, o in m.items() if ("" if old[o].get("apps") is None else str(old[o]["apps"])) != new[k][5])
        if gone or came or changed or alias:
            rep.append(f"{slug}: maçı değişen {changed}" + (f"; eşlenen yazım: {alias}" if alias else "") +
                       (f"; YENİ: {came}" if came else "") + (f"; AYRILAN: {gone}" if gone else ""))
    print(f"== {league}\n" + ("\n".join(rep) or "değişiklik yok"))


def do_apply(league):
    for slug in clubs(league):
        rp = raw_path(league, slug)
        if os.path.exists(rp):
            update(league, slug, rp, *DEFAULTS.get(league, (5.0, 4.5)))


def do_standings(league):
    j = get(f"{STAND}/{ESPN[league]}/standings{STAND_Q.get(league, '')}")
    # konferans/grup ligleri (MLS, Arjantin): gruplar tek tabloda, puana göre
    multi = len(j["children"]) > 1
    entries = [e for ch in j["children"] for e in ch["standings"]["entries"]]
    inv = {v["id"]: s for s, v in load_map().get(league, {}).items()}
    ours = clubs(league)
    rows = []
    sv = lambda e, n: next((s["value"] for s in e["stats"] if s["name"] == n), 0) or 0
    order = (lambda e: (-sv(e, "points"), -sv(e, "pointDifferential"))) if multi else (lambda e: sv(e, "rank"))
    for e in sorted(entries, key=order):
        st = {s["name"]: s.get("value") for s in e["stats"]}
        s = inv.get(e["team"]["id"])
        name = ours[s]["name"] if s else e["team"]["displayName"]
        rows.append({"team": name, "o": int(st["gamesPlayed"]), "av": int(st["pointDifferential"]), "p": int(st["points"])})
    week = collections.Counter(r["o"] for r in rows).most_common(1)[0][0]
    path = os.path.join(ROOT, "data", "standings", f"{league}.json")
    json.dump({"updated": datetime.date.today().isoformat(), "week": week, "rows": rows},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    unknown = [r["team"] for r in rows if r["team"] not in {c["name"] for c in ours.values()}]
    print(f"{league}: {len(rows)} takım, {week}. hafta" + (f"; eşleşmeyen: {unknown}" if unknown else ""))


if __name__ == "__main__":
    cmd, lg = sys.argv[1], sys.argv[2]
    fn = {"map": do_map, "fetch": do_fetch, "diff": do_diff, "apply": do_apply, "standings": do_standings}[cmd]
    for league in (ESPN if lg == "all" else [lg]):
        fn(league)
