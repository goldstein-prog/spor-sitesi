"""Liga Portugal 2 (Liga Portugal Meu Super) veri aracı. ESPN bu ligi kapsamıyor; kaynak Liga Portugal'ın resmî
sitesinin veri sunucusu (ligaportugal.pt sayfaları bu sunucudan okur).

Kullanım:
  python3 tools/lp_fetch.py init       kulüp dosyalarını oluşturur (boş kadro; renkler kaynaktan, stat/şehir Vikipedi'den)
  python3 tools/lp_fetch.py fetch      kadro + oyuncu istatistiği -> tools/raw/liga-portugal-2/<kulüp>.txt
  python3 tools/lp_fetch.py standings  puan durumu -> data/standings/liga-portugal-2.json
Kadroları uygulamak için: python3 tools/espn_fetch.py apply liga-portugal-2 (seviyeler korunur, isimler eşlenir).

Ham satır: Ad|No|Mevki|Yaş|Uyruk|Maç|Yedek|Gol|Asist (lig maçları, güncel sezon).
"""
import concurrent.futures, datetime, json, os, re, subprocess, sys, time, urllib.parse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
API = "https://ligaportugal-server.graypond-2573d3c7.westeurope.azurecontainerapps.io/api/v1"
LEAGUE = "liga-portugal-2"
COMP = "ligaportugalmeusuper"
SEASON = "20262027"
RAW = os.path.join(ROOT, "tools", "raw", LEAGUE)
POS = {"Guarda-Redes": "G", "Defesa": "D", "Médio": "M", "Avançado": "F"}
# ISO 3166-1 alpha-2 -> Türkçe ülke adı
ISO = {"PT": "Portekiz", "BR": "Brezilya", "ES": "İspanya", "FR": "Fransa", "IT": "İtalya", "DE": "Almanya",
       "NL": "Hollanda", "BE": "Belçika", "CH": "İsviçre", "AT": "Avusturya", "GB": "İngiltere", "IE": "İrlanda",
       "PL": "Polonya", "CZ": "Çekya", "SK": "Slovakya", "HU": "Macaristan", "RO": "Romanya", "BG": "Bulgaristan",
       "RS": "Sırbistan", "HR": "Hırvatistan", "SI": "Slovenya", "BA": "Bosna-Hersek", "ME": "Karadağ",
       "MK": "Kuzey Makedonya", "AL": "Arnavutluk", "XK": "Kosova", "GR": "Yunanistan", "CY": "Kıbrıs", "TR": "Türkiye",
       "UA": "Ukrayna", "RU": "Rusya", "GE": "Gürcistan", "AM": "Ermenistan", "AZ": "Azerbaycan", "SE": "İsveç",
       "NO": "Norveç", "DK": "Danimarka", "FI": "Finlandiya", "IS": "İzlanda", "LT": "Litvanya", "LV": "Letonya",
       "EE": "Estonya", "LU": "Lüksemburg", "AD": "Andorra", "MT": "Malta", "IL": "İsrail", "US": "ABD", "CA": "Kanada",
       "MX": "Meksika", "AR": "Arjantin", "UY": "Uruguay", "PY": "Paraguay", "CL": "Şili", "CO": "Kolombiya",
       "VE": "Venezuela", "EC": "Ekvador", "PE": "Peru", "BO": "Bolivya", "CR": "Kosta Rika", "PA": "Panama",
       "HN": "Honduras", "JM": "Jamaika", "HT": "Haiti", "CW": "Curaçao", "SR": "Surinam", "GW": "Gine-Bissau",
       "CV": "Yeşil Burun Adaları", "AO": "Angola", "MZ": "Mozambik", "ST": "São Tomé ve Príncipe", "GN": "Gine",
       "SN": "Senegal", "ML": "Mali", "CI": "Fildişi Sahili", "GH": "Gana", "NG": "Nijerya", "CM": "Kamerun",
       "CD": "Kongo DC", "CG": "Kongo", "GA": "Gabon", "GQ": "Ekvator Ginesi", "TG": "Togo", "BJ": "Benin",
       "BF": "Burkina Faso", "NE": "Nijer", "GM": "Gambiya", "SL": "Sierra Leone", "LR": "Liberya", "MA": "Fas",
       "DZ": "Cezayir", "TN": "Tunus", "EG": "Mısır", "LY": "Libya", "ZA": "Güney Afrika", "ZM": "Zambiya",
       "ZW": "Zimbabve", "KE": "Kenya", "TZ": "Tanzanya", "UG": "Uganda", "MG": "Madagaskar", "KM": "Komorlar",
       "MR": "Moritanya", "JP": "Japonya", "KR": "Güney Kore", "CN": "Çin", "AU": "Avustralya", "IR": "İran",
       "IQ": "İrak", "SA": "Suudi Arabistan", "QA": "Katar", "TL": "Doğu Timor", "UZ": "Özbekistan", "KZ": "Kazakistan", "CU": "Küba", "DO": "Dominik Cumhuriyeti", "MU": "Mauritius",
       "NZ": "Yeni Zelanda", "BY": "Belarus"}


def get(path, tries=4):
    for i in range(tries):
        r = subprocess.run(["curl", "-sL", "-m", "40", "-A", "Mozilla/5.0", f"{API}/{path}"], capture_output=True)
        try:
            j = json.loads(r.stdout)
            if not (isinstance(j, dict) and j.get("status") == "error"):
                return j
        except ValueError:
            pass
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"alınamadı: {path}")


def teams():
    return get(f"competition/teams?season={SEASON}&competition={COMP}")


def age(b):
    if not b:
        return None
    y, m, d = map(int, b.split("-"))
    t = datetime.date.today()
    return t.year - y - ((t.month, t.day) < (m, d))


def map_file():
    return os.path.join(ROOT, "data", "lp_teams.json")


def do_init():
    import espn_new_league as enl
    out = os.path.join(ROOT, "data", "clubs", LEAGUE)
    os.makedirs(out, exist_ok=True)
    kits_p = os.path.join(ROOT, "data", "kits.json")
    kits = json.load(open(kits_p, encoding="utf-8"))
    names = {"L. Lourosa FC": "Lusitânia Lourosa", "U. Leiria": "União de Leiria", "SCU Torreense": "Torreense",
             "SC Farense": "Farense", "CD Feirense": "Feirense", "CD Tondela": "Tondela", "FC Felgueiras": "Felgueiras",
             "FC Penafiel": "Penafiel", "FC Vizela": "Vizela", "GD Chaves": "Chaves", "Leixões SC": "Leixões",
             "Amarante FC": "Amarante", "SL Benfica B": "Benfica B", "Sporting CP B": "Sporting CP B", "FC Porto B": "FC Porto B"}
    mp = {}
    existing = {f[:-5] for d in os.listdir(os.path.join(ROOT, "data", "clubs")) for f in os.listdir(os.path.join(ROOT, "data", "clubs", d))}
    for t in teams():
        name = names.get(t["name"], t["name"])
        slug = enl.slugify(name)
        if slug in existing and not os.path.exists(os.path.join(out, f"{slug}.json")):
            slug += "-pt"
        mp[slug] = {"id": t["id"], "external_id": t["external_id"], "lp": t["name"]}
        path = os.path.join(out, f"{slug}.json")
        if not os.path.exists(path):
            info = {**enl.wiki_info(t["fullName"].split(",")[0] if t.get("fullName") else name), **enl.OVERRIDES.get(slug, {})}
            json.dump({"slug": slug, "name": name, "city": info["city"], "stadium": info["stadium"],
                       "source": "Liga Portugal resmî verisi (Liga Portugal 2)", "updated": "", "players": []},
                      open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(f"{slug}: şehir={info['city']} stat={info['stadium']} wiki={info['wiki']}", flush=True)
        a, b = t.get("teamColour"), t.get("teamSecondaryColour")
        if slug not in kits and a and b and a.lower() != b.lower():
            kits[slug] = [a.lower(), b.lower(), "duz"]
    json.dump(kits, open(kits_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(mp, open(map_file(), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def player_stats(p):
    ext = p["external_id"]
    ms = [m for m in get(f"player/{ext}/matches?season={SEASON}") if m.get("competitionName", "").endswith("Meu Super")
          and not m.get("notPlayedFixture") and not m.get("canceledFixture")]
    sub = sum(1 for m in ms if m.get("intervenientFixtureTypeId") != 1 or m.get("subbedInMinute"))
    g = a = 0
    if ms:
        for grp in get(f"player/{ext}/competition/statistics?season={SEASON}&competition={COMP}"):
            for s in grp.get("playerStatisticsInformation", []):
                if s["statisticDescription"] == "Goals_Nb":
                    g = int(s["playerTotal"] or 0)
                elif s["statisticDescription"] == "Assists_Nb":
                    a = int(s["playerTotal"] or 0)
    return len(ms), sub, g, a


def do_fetch():
    os.makedirs(RAW, exist_ok=True)
    mp = json.load(open(map_file(), encoding="utf-8"))
    unknown = set()
    force = "--yeniden" in sys.argv  # varsayılan: bugün çekilmiş kulüpleri atla (kesintide kaldığı yerden devam)
    today = datetime.date.today()
    for slug, t in mp.items():
        rp = os.path.join(RAW, f"{slug}.txt")
        if not force and os.path.exists(rp) and datetime.date.fromtimestamp(os.path.getmtime(rp)) == today:
            continue
        sq = [p for p in get(f"team/squad?id={t['external_id']}&season={SEASON}")["players"] if not p.get("hideFromSquad")]
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            stats = list(ex.map(player_stats, sq))
        lines = []
        for p, (apps, sub, g, a) in zip(sq, stats):
            pos = POS.get(p.get("position"))
            ag = age(p.get("birthday"))
            if not pos or ag is None:
                continue
            nat = ISO.get(p.get("countryIso") or "", p.get("countryIso") or "")
            if p.get("countryIso") and p["countryIso"] not in ISO:
                unknown.add(p["countryIso"])
            name = p.get("name") or p.get("fullName")
            lines.append("|".join([name, str(p.get("shirtNumber") or ""), pos, str(ag), nat, str(apps), str(sub),
                                   "" if pos == "G" else str(g), "" if pos == "G" else str(a)]))
        open(os.path.join(RAW, f"{slug}.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"{slug}: {len(lines)} oyuncu", flush=True)
    if unknown:
        print("bilinmeyen ülke kodları:", sorted(unknown))


def do_standings():
    mp = json.load(open(map_file(), encoding="utf-8"))
    names = {v["lp"]: json.load(open(os.path.join(ROOT, "data", "clubs", LEAGUE, f"{s}.json"), encoding="utf-8"))["name"]
             for s, v in mp.items()}
    rows = {}
    for t in mp.values():
        for r in get(f"team/standings?competition={COMP}&season={SEASON}&id={t['external_id']}"):
            rows[r["team_name"]] = r
    if len(rows) != len(mp):
        raise RuntimeError(f"puan durumu eksik: {len(rows)}/{len(mp)}")
    out = [{"team": names.get(r["team_name"], r["team_name"]), "o": r["played"], "w": r["total_wins"], "d": r["total_draws"],
            "l": r["total_loses"], "av": r["totals_goals_difference"], "p": r["points"]}
           for r in sorted(rows.values(), key=lambda r: r["absolutePosition"])]
    week = max(r["o"] for r in out)
    json.dump({"updated": datetime.date.today().isoformat(), "week": week, "rows": out},
              open(os.path.join(ROOT, "data", "standings", f"{LEAGUE}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{LEAGUE}: {len(out)} takım, {week}. hafta")


if __name__ == "__main__":
    {"init": do_init, "fetch": do_fetch, "standings": do_standings}[sys.argv[1]]()
