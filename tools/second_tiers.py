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
    "2-bundesliga": {
        "vfl-wolfsburg": {"Joakim Maehle": 5.5, "Maximilian Arnold": 5.5, "Fabian Reese": 5.5, "Vinicius Souza": 5.5,
                          "Robert Glatzel": 5, "Hauke Wahl": 5, "Yannick Gerhardt": 5, "Saël Kumbedi": 5, "Alexander Bernhardsson": 5},
        "st-pauli": {"Eric Smith": 5.5, "Connor Metcalfe": 5, "Branimir Hrgota": 5, "Joel Chima Fujita": 5, "Martijn Kaars": 5, "Ben Voll": 5},
        "fc-heidenheim": {"Patrick Mainka": 5, "Jan Schöppner": 5, "Mathias Honsak": 5},
        "vfl-bochum": {"Timo Horn": 5, "Philipp Hofmann": 5, "Koji Miyoshi": 5, "Gerrit Holtmann": 5},
        "hertha-berlin": {"Josip Brekalo": 5.5, "Jon Dagur Thorsteinsson": 5, "Paul Seguin": 5},
        "hannover": {"Marcel Hartel": 5.5, "Boris Tomiak": 5},
        "kaiserslautern": {"Marlon Ritter": 5, "Semih Sahin": 5},
    },
    "laliga-2": {
        "girona": {"Yáser Asprilla": 5.5, "Abel Ruiz": 5.5, "Vladyslav Vanat": 5.5, "Paulo Gazzaniga": 5, "Alejandro Francés": 5,
                   "Álex Moreno": 5, "Fran Beltrán": 5, "Carles Pérez": 5},
        "mallorca": {"Sergi Darder": 5.5, "Pablo Torre": 5.5, "Antonio Raíllo": 5, "Martin Valjent": 5, "Zito Luvumbo": 5,
                     "Antonio Sánchez": 5, "Adrián Liso": 5, "Arnau Tenas": 5},
        "las-palmas": {"Kirian Rodríguez": 5, "Manu Fuster": 5, "Iván Jaime": 5, "Enzo Loiodice": 5, "Taisei Miyashiro": 5, "Jesé": 4.5},
        "leganes": {"Álvaro Morata": 5.5, "Luca Zidane": 4.5, "Dani Rodríguez": 4.5},
        "almeria": {"Sergio Arribas": 5.5, "Léo Baptistão": 5},
        "real-valladolid": {"Julien Ponceau": 4.5},
        "real-oviedo": {"Aarón Escandell": 4.5, "David Costas": 4.5},
    },
    "serie-b": {
        "sampdoria": {"Gennaro Tutino": 5, "Tjas Begic": 5, "Yari Verschaeren": 5},
        "pisa": {"Andrea Petagna": 5, "Matteo Tramoni": 5},
        "hellas-verona": {"Abdou Harroui": 5, "Antoine Bernede": 5, "Daniel Mosquera": 5, "Dailon Livramento": 5},
        "cremonese": {"Jari Vandeputte": 5, "Morten Thorsby": 5, "Federico Bonazzoli": 5, "Federico Baschirotto": 5},
        "palermo": {"Joel Pohjanpalo": 5.5, "Mattia Perin": 5, "Filippo Ranocchia": 5, "Tommaso Augello": 5},
    },
    "ligue-2": {
        "nantes": {"Mathieu Cafaro": 5, "Ignatius Ganago": 5, "Johann Lepenant": 5, "Kelvin Amian": 5},
        "saint-etienne": {"Zuriko Davitashvili": 5.5, "Irvin Cardona": 5},
        "metz": {"Téji Savanier": 5, "Bouna Sarr": 4.5},
        "stade-de-reims": {"Mohamed Daramy": 5},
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
