"""Yeni ESPN ligi açar: kulüp dosyaları (boş kadro), forma renkleri (ESPN), stat ve şehir (İngilizce Vikipedi).
Sonra: python3 tools/espn_fetch.py map|fetch|apply|standings <lig>
Kullanım: python3 tools/espn_new_league.py <lig>"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import wiki  # noqa: E402
from espn_fetch import API, ESPN, ROOT, get  # noqa: E402
from update_squad import key  # noqa: E402

CITY_TR = {"London": "Londra", "Munich": "Münih", "Cologne": "Köln", "Nuremberg": "Nürnberg", "Hanover": "Hannover",
           "Seville": "Sevilla", "Saragossa": "Zaragoza", "Corunna": "La Coruña", "Genoa": "Cenova", "Turin": "Torino",
           "Milan": "Milano", "Naples": "Napoli", "Venice": "Venedik", "Florence": "Floransa", "Rome": "Roma",
           "Padua": "Padova", "Mantua": "Mantova", "Brunswick": "Braunschweig"}


# Vikipedi'den yanlış/eksik gelenler: slug -> alanlar
OVERRIDES = {
    "birmingham-city": {"city": "Birmingham"}, "derby-county": {"city": "Derby"},
    "queens-park-rangers": {"city": "Londra"}, "west-ham-united": {"city": "Londra"},
    "millwall": {"city": "Londra"}, "charlton-athletic": {"city": "Londra", "stadium": "The Valley"},
    "bolton-wanderers": {"city": "Bolton"}, "preston-north-end": {"city": "Preston"},
    "wrexham": {"stadium": "Racecourse Ground"},
    "real-sociedad-ii": {"city": "San Sebastián", "stadium": "Zubieta"},
    "dunkerque": {"city": "Dunkerque"}, "st-pauli": {"city": "Hamburg"}, "red-star-fc": {"city": "Paris"},
}


def slugify(n):
    return re.sub(r"-+", "-", key(n.replace("-", " ")).replace(" ", "-")).strip("-")


def plain(x):
    x = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", x)
    x = re.sub(r"\{\{[^{}]*\}\}|<[^>]+>|'''?", "", x)
    return x.split("\n")[0].strip(" ,")


def wiki_info(name):
    j = wiki.api({"action": "query", "list": "search", "srsearch": f"{name} football club", "srlimit": 5}, "en")
    for r in j.get("query", {}).get("search", []):
        title, text = wiki.wikitext(r["title"], "en")
        if not title or not re.search(r"(?i)\{\{\s*infobox football club", text):
            continue
        if not (set(key(name).split()) & set(key(title).split())):
            continue
        g = re.search(r"\|\s*(?:ground|stadium)\s*=\s*(.*)", text)
        c = re.search(r"based in (?:the (?:city|town) of )?\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", text)
        city = (c.group(2) or c.group(1)).split(",")[0].strip() if c else ""
        return {"wiki": title, "stadium": plain(g.group(1)) if g else "", "city": CITY_TR.get(city, city)}
        time.sleep(1)
    return {"wiki": None, "stadium": "", "city": ""}


ALIASES = {k: v for k, v in json.load(open(os.path.join(ROOT, "data", "club_aliases.json"), encoding="utf-8")).items()
           if not k.startswith("_")}


def run(league):
    teams = get(f"{API}/{ESPN[league]}/teams")["sports"][0]["leagues"][0]["teams"]
    out = os.path.join(ROOT, "data", "clubs", league)
    os.makedirs(out, exist_ok=True)
    existing = {f[:-5] for d in os.listdir(os.path.join(ROOT, "data", "clubs")) for f in os.listdir(os.path.join(ROOT, "data", "clubs", d))}
    kits_p = os.path.join(ROOT, "data", "kits.json")
    kits = json.load(open(kits_p, encoding="utf-8"))
    for t in teams:
        t = t["team"]
        slug = ALIASES.get(key(t["displayName"]), slugify(t["displayName"]))
        path = os.path.join(out, f"{slug}.json")
        if os.path.exists(path):
            continue
        if slug in existing:
            print(f"UYARI: {slug} başka ligde var, atlandı")
            continue
        info = {**wiki_info(t["displayName"]), **OVERRIDES.get(slug, {})}
        club = {"slug": slug, "name": t["displayName"], "city": info["city"], "stadium": info["stadium"],
                "source": f"ESPN kadro istatistikleri ({ESPN[league]})", "updated": "", "players": []}
        json.dump(club, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        a, b = t.get("color"), t.get("alternateColor")
        if slug not in kits and a and b and a.lower() != b.lower():
            kits[slug] = ["#" + a.lower(), "#" + b.lower(), "duz"]
        print(f"{league}/{slug}: şehir={info['city']} stat={info['stadium']} wiki={info['wiki']}", flush=True)
    json.dump(kits, open(kits_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def fill(league):
    """Şehri veya statı boş kalan kulüpleri Vikipedi'den tamamlar."""
    d = os.path.join(ROOT, "data", "clubs", league)
    for f in sorted(os.listdir(d)):
        c = json.load(open(os.path.join(d, f), encoding="utf-8"))
        if c["city"] and c["stadium"]:
            continue
        info = {**wiki_info(c["name"]), **OVERRIDES.get(c["slug"], {})}
        c["city"] = c["city"] or info["city"]
        c["stadium"] = c["stadium"] or info["stadium"]
        json.dump(c, open(os.path.join(d, f), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{league}/{c['slug']}: şehir={c['city']} stat={c['stadium']}", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    for lg in a[1:] if a[0] == "fill" else a:
        fill(lg) if a[0] == "fill" else run(lg)
