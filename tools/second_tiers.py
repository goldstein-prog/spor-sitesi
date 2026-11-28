"""Avrupa ikinci ligleri (ESPN) için editör seviyeleri. Listede olmayanlar espn_fetch.DEFAULTS'taki varsayılanı alır.
Kullanım: python3 tools/second_tiers.py  (kulüp dosyalarındaki seviyeleri bu listeye göre ayarlar)"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from update_squad import key  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")

CLASSES = {
    "championship": {
        "west-ham-united": {"Jarrod Bowen": 6.5, "Max Kilman": 6, "Valentín Castellanos": 6, "Konstantinos Mavropanos": 5.5,
                            "Joël Piroe": 5.5, "Manor Solomon": 5.5, "Arne Engels": 5.5, "Mads Hermansen": 5.5,
                            "Kyle Walker-Peters": 5.5, "Divine Mukasa": 5},
        "wolves": {"André": 6, "Marshall Munetsi": 5.5, "José Sá": 5.5, "Hugo Bueno": 5.5, "Ladislav Krejcí": 5.5,
                   "Mateus Mané": 5.5, "Fernando López": 5.5, "Rodrigo Gomes": 5.5, "Kieran Trippier": 5, "Jordan James": 5},
        "burnley": {"Reo Hatate": 5.5, "Zeki Amdouni": 5.5, "Largie Ramazani": 5.5, "Hjalmar Ekdal": 5.5, "Kyle Walker": 5,
                    "Marcus Edwards": 5, "Josh Laurent": 5, "Lucas Pires": 5},
        "southampton": {"James Ward-Prowse": 5.5, "Finn Azaz": 5.5, "Kuryu Matsuki": 5.5, "Flynn Downes": 5.5,
                        "Ryan Manning": 5, "Daniel Peretz": 5},
        "sheffield-united": {"Kalvin Phillips": 5, "Ben Brereton Díaz": 5, "Japhet Tanganga": 5, "Oliver Arblaster": 5},
        "birmingham-city": {"Jay Stansfield": 5.5, "Demarai Gray": 5, "Tomoki Iwata": 5, "Christoph Klarer": 5},
        "middlesbrough": {"Riley McGree": 5, "Sebastian Berhalter": 5, "Max Arfsten": 5, "Adilson Malanda": 5},
        "derby-county": {"Sammie Szmodics": 5},
        "stoke-city": {"Róbert Bozeník": 5},
        "watford": {"Edo Kayembe": 5, "Martín Payero": 5},
        "charlton-athletic": {"Oliver Skipp": 5},
        "queens-park-rangers": {"Glen Kamara": 5},
        "swansea-city": {"Adam Idah": 5},
        "blackburn-rovers": {"Todd Cantwell": 5},
    },
}


def apply():
    for lg, clubs in CLASSES.items():
        for slug, d in clubs.items():
            p = os.path.join(ROOT, "data", "clubs", lg, f"{slug}.json")
            c = json.load(open(p, encoding="utf-8"))
            want = {key(n): v for n, v in d.items()}
            hit = set()
            for pl in c["players"]:
                if key(pl["name"]) in want:
                    pl["class"] = float(want[key(pl["name"])])
                    hit.add(key(pl["name"]))
            json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            miss = [n for n in d if key(n) not in hit]
            if miss:
                print(f"{lg}/{slug}: bulunamadı {miss}")


if __name__ == "__main__":
    apply()
