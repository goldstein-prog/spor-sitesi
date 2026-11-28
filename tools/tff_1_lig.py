"""Trendyol 1. Lig içe aktarma (kaynak TFF, bkz. tools/tff_fetch.py).
Seviye puanları editör (Claude) değerlendirmesi; listede olmayan 4, 19 yaş ve altı 3.5
(seviye ölçeği tüm liglerde ortak: 5 = ortalama Süper Lig oyuncusu).
Kullanım: python3 tools/tff_fetch.py fetch tff-1-lig && python3 tools/tff_1_lig.py"""
import collections, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tools_import import P, num  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
LEAGUE = "tff-1-lig"
DEFAULT, YOUTH = 4.0, 3.5

# TFF kulüp kimliği -> (slug, ad, şehir)
META = {
    "3601": ("bursaspor", "Bursaspor", "Bursa"),
    "72": ("kayserispor", "Kayserispor", "Kayseri"),
    "9387": ("igdir-fk", "Iğdır FK", "Iğdır"),
    "34": ("batman-petrolspor", "Batman Petrolspor", "Batman"),
    "6": ("keciorengucu", "Keçiörengücü", "Ankara"),
    "8758": ("mardin-1969-spor", "Mardin 1969 Spor", "Mardin"),
    "4824": ("bodrum-fk", "Bodrum FK", "Muğla"),
    "964": ("esenler-erokspor", "Esenler Erokspor", "İstanbul"),
    "3611": ("fatih-karagumruk", "Fatih Karagümrük", "İstanbul"),
    "52": ("antalyaspor", "Antalyaspor", "Antalya"),
    "3602": ("sariyer", "Sarıyer", "İstanbul"),
    "3661": ("umraniyespor", "Ümraniyespor", "İstanbul"),
    "82": ("muglaspor", "Muğlaspor", "Muğla"),
    "130": ("bandirmaspor", "Bandırmaspor", "Balıkesir"),
    "2861": ("manisa-fk", "Manisa FK", "Manisa"),
    "2020": ("vanspor", "Vanspor", "Van"),
    "3623": ("pendikspor", "Pendikspor", "İstanbul"),
    "74": ("sivasspor", "Sivasspor", "Sivas"),
    "3617": ("istanbulspor", "İstanbulspor", "İstanbul"),
    "3593": ("boluspor", "Boluspor", "Bolu"),
}

# Editör seviyeleri: kulüp slug -> {oyuncu adı: seviye}
CLASSES = {}


def run():
    raw = os.path.join(ROOT, "tools", "raw", LEAGUE)
    matches = json.load(open(os.path.join(raw, "matches.json"), encoding="utf-8"))
    stad = collections.defaultdict(collections.Counter)
    for m in matches.values():
        if m.get("stadium") and m["teams"][0]["kulup"]:
            stad[m["teams"][0]["kulup"]][m["stadium"]] += 1
    out = os.path.join(ROOT, "data", "clubs", LEAGUE)
    os.makedirs(out, exist_ok=True)
    today = datetime.date.today().isoformat()
    for kid, (slug, name, city) in META.items():
        path = os.path.join(out, f"{slug}.json")
        old = {}
        if os.path.exists(path):
            old = {p.get("tff"): p for p in json.load(open(path, encoding="utf-8"))["players"]}
        players = []
        for line in open(os.path.join(raw, f"kulup-{kid}.txt"), encoding="utf-8"):
            if not line.strip():
                continue
            n, no, pos, age, nat, apps, sub, g, _a, tid = line.rstrip("\n").split("|")
            age = int(age)
            prev = old.get(tid, {})
            cls = CLASSES.get(slug, {}).get(n, prev.get("class", YOUTH if age <= 19 else DEFAULT))
            players.append({"name": prev.get("name", n), "num": num(no), "pos": P[pos], "age": age, "nat": nat,
                            "apps": num(apps), "sub": num(sub), "goals": num(g) if pos != "G" else None,
                            "assists": None, "minutes": None, "class": cls, "tff": tid})
        st = stad[kid].most_common(1)[0][0] if stad[kid] else ""
        club = {"slug": slug, "name": name, "city": city, "stadium": st,
                "source": "TFF maç raporları (Trendyol 1. Lig): maç, yedek, gol; TFF asist kaydetmez",
                "no_assists": True, "updated": today, "players": players}
        json.dump(club, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{slug}: {len(players)} oyuncu, stat: {st}")


if __name__ == "__main__":
    run()
