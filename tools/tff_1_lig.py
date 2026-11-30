"""Trendyol 1. Lig içe aktarma (kaynak TFF, bkz. tools/tff_fetch.py).
Seviye puanları editör (Claude) değerlendirmesi; listede olmayan 4, 19 yaş ve altı 3.5
(seviye ölçeği tüm liglerde ortak: 5 = ortalama Süper Lig oyuncusu).
Kullanım: python3 tools/tff_fetch.py fetch tff-1-lig && python3 tools/tff_1_lig.py"""
import collections, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tools_import import NAT as EN_NAT, P, num  # noqa: E402
from tff_fetch import NAT as TFF_NAT, tr_title  # noqa: E402
from update_squad import key  # noqa: E402


def wiki_pos(slug):
    """Vikipedi kadrosu (tools/raw/wiki/<slug>.json) -> eşleştirme fonksiyonu (ad, forma no) -> mevki"""
    p = os.path.join(ROOT, "tools", "raw", "wiki", f"{slug}.json")
    sq = json.load(open(p, encoding="utf-8")).get("squad", []) if os.path.exists(p) else []
    rows = [(no, pos, key(n)) for no, pos, n in sq]

    def find(name, no):
        k = key(name)
        hit = [pos for _, pos, n in rows if n == k]
        if not hit:
            ks = set(k.split())
            hit = [pos for wno, pos, n in rows if wno == str(no) and (set(n.split()) & ks)]
        if not hit:
            hit = [pos for _, pos, n in rows if len(n.split()) > 1 and set(n.split()) <= ks]
        return hit[0] if len(set(hit)) == 1 else None
    return find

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

# Yabancı oyuncuların TFF'deki resmi uzun adı -> kullanılan adı (ESPN'de eşleşmeyenler)
NAMES = {
    "Juergen Farid Elitim Sepulveda": "Juergen Elitim", "Lincoln Henrique Oliveria dos Santos": "Lincoln",
    "Alexander Gerard van de Streek": "Sander van de Streek", "Pedro Filipe Barbosa Moreira": "Pedro Moreira",
    "Nuno Miguel da Costa Joia": "Nuno da Costa", "Lucas Pedro Alves de Lima": "Lucas Lima",
    "Matheus Doria Macedo": "Doria", "Fernando Andrade dos Santos": "Fernando Andrade",
    "Braian Jose Samudio Segovia": "Braian Samudio", "Yassine Otmane Benrahou": "Yassine Benrahou",
    "Pascal Georges Noha Lemina": "Noha Lemina", "Amilton Minervino da Silva": "Amilton",
    "Sergio Duvan Cordova Lezama": "Sergio Córdova", "Douglas Willian da Silva Souza": "Douglas",
    "Wellington Ferreira Nascimento": "Wellington Nascimento", "Jefferson Nogueira Junior": "Jefferson",
    "Okwuchukwu Francis Ezeh": "Francis Ezeh", "Kevin Andres Cuesta Rodriguez": "Kevin Cuesta",
    "Fernando Roberto Escobar Rodriguez": "Fernando Escobar", "Waldir Alenis Vargas Valentin": "Waldir Vargas",
    "Oluwakorede David Osundina": "David Osundina", "Olarenwaju Kayode": "Olanrewaju Kayode",
    "Robın Yalçın": "Robin Yalçın", "Erdogan Yesilyurt": "Erdoğan Yeşilyurt", "Mucahit Albayrak": "Mücahit Albayrak",
}

# Editör seviyeleri: kulüp slug -> {oyuncu adı: seviye}
CLASSES = {
    "bursaspor": {"Kelechi Iheanacho": 6.5, "Halil Akbunar": 5, "Lewis Baker": 5, "Lincoln": 5, "Juergen Elitim": 5,
                  "Toral Bayramov": 5, "Amine Boutrah": 4.5, "Soner Aydoğdu": 4.5, "Zeki Yavru": 4.5, "Barış Gök": 4.5,
                  "Ertuğrul Ersoy": 4.5, "Kerem Matışlı": 4},
    "kayserispor": {"Daniel Moreno Mosquera": 5, "Taulan Sulejmanov": 5, "Florent Hasani": 5, "Görkem Sağlam": 5,
                    "Jemal Tabidze": 5, "Denis Radu": 5, "Marco-Alexandru Dulca": 5, "Mamadi Camara": 5,
                    "Gökhan Değirmenci": 4.5, "Benhur Keser": 4.5, "Semih Güler": 4.5, "Sinan Kurt": 4.5,
                    "Oğulcan Çağlayan": 4.5, "Mehmet Murat Uçar": 4.5},
    "antalyaspor": {"Sander van de Streek": 5, "Soner Dikmen": 5, "Bünyamin Balcı": 5, "Ramzi Safuri": 5,
                    "Doğukan Sinik": 5, "Jesper Ceesay": 5, "Erdoğan Yeşilyurt": 4.5, "Samet Karakoç": 4.5,
                    "Nuno da Costa": 4.5, "Ahmet Sağat": 4.5, "Pedro Moreira": 4.5, "Fotios Pseftis": 4.5,
                    "Hasan Yakub İlçin": 4.5, "Mevlüt Şimşek": 4, "Ensar Buğra Tivsiz": 4},
    "fatih-karagumruk": {"Marco Silvestri": 5, "Davide Biraschi": 5, "Cenk Tosun": 5, "Daniele Verde": 5,
                         "Emmanouil Siopis": 5, "Aleksandar Pesic": 5, "Emre Akbaba": 4.5, "Ahmed Traore": 4.5,
                         "Tiago Süer Barbaros Çukur": 4.5, "Çağtay Kurukalıp": 4.5, "Muhammed Emin Sarıkaya": 4.5},
    "sivasspor": {"Charilaos Charisis": 5, "Aaron Appindangoyé": 4.5, "Uğur Çiftçi": 4.5,
                  "Valon Ethemi": 4.5, "Yusuf Cihat Çelik": 4.5, "Mert Çelik": 4.5},
    "igdir-fk": {"Leandro Bacuna": 5, "Felix Afena-Gyan": 5, "Giovanni Crociata": 5, "Jakub Szumski": 4.5,
                 "Serdar Gürler": 4.5, "Alim Öztürk": 4.5, "Dino Hotic": 4.5, "Douglas": 4.5},
    "keciorengucu": {"Mame Biram Diouf": 4.5, "Odise Roshi": 4.5},
    "bodrum-fk": {"Vincent Aboubakar": 5.5, "Arlind Ajeti": 4.5, "Florian Loshaj": 4.5, "Fernando Andrade": 4.5,
                  "Diogo Sousa": 4.5},
    "esenler-erokspor": {"Guélor Kanga": 4.5, "Luccas Claro": 4.5, "Yusuf Erdoğan": 4.5, "Kubilay Kanatsızkuş": 4.5,
                         "Altin Zeqiri": 4.5, "Mikail Okyar": 4.5, "Nicolas Janvier": 4.5},
    "bandirmaspor": {"Gianni Bruno": 4.5, "Rémi Mulumba": 4.5, "Muhammed Gümüşkaya": 4.5, "Lucas Lima": 4.5},
    "batman-petrolspor": {"Pedrinho": 4.5, "Mickaël Biron": 4.5, "Doria": 4.5},
    "manisa-fk": {"Cheickne Sylla": 4.5, "Julien Anziani": 4.5},
    "mardin-1969-spor": {"Olanrewaju Kayode": 4.5, "Emre Taşdemir": 4.5, "Mallik Wilks": 4.5},
    "umraniyespor": {"Santeri Hostikka": 4.5, "Cebio Soukou": 4.5, "Serkan Göksu": 4.5, "Berat Yılmaz": 4.5},
    "pendikspor": {"Thuram": 4.5, "Jonson Clarke-Harris": 4.5, "Damir Hrelja": 4.5, "Vinko Soldo": 4.5},
    "sariyer": {"Efecan Karaca": 4.5, "Andre Biyogo Poko": 4.5, "Emeka Eze": 4.5, "Mamadou Thiam": 4.5,
                "Joseph Attamah": 4.5, "Marcos Silva": 4.5},
    "vanspor": {"Ilias Alhaft": 4.5, "Jurgen Bardhi": 4.5, "Richairo Zivkovic": 4.5, "Ozan Kökcü": 4.5, "Naby Oularé": 4.5},
    "istanbulspor": {"Ilian Iliev": 4.5, "Alieu Cham": 4.5, "Ali Akman": 4.5, "Aytaç Kara": 4.5, "Mamadou Fall": 4.5},
    "muglaspor": {"Daniel Avramovski": 4.5},
}


def run(league=LEAGUE, meta=META, classes=CLASSES, names=NAMES, label="Trendyol 1. Lig", default=DEFAULT, youth=YOUTH):
    """Ortak TFF içe aktarma (diğer TFF ligleri de bunu kullanır)."""
    from tff_fetch import LEAGUES
    raw = os.path.join(ROOT, "tools", "raw", league)
    mraw = os.path.join(ROOT, "tools", "raw", LEAGUES[league][2])
    matches = {k: v for k, v in json.load(open(os.path.join(mraw, "matches.json"), encoding="utf-8")).items() if not k.startswith("_")}
    espn = json.load(open(os.path.join(raw, "espn.json"), encoding="utf-8"))
    # mevki sırasıyla yazılmış ilk 11'ler (kaleciden sonra forma numarasına göre sıralı olanlar hariç)
    slots = collections.defaultdict(list)
    for m in matches.values():
        for t in m["teams"]:
            nos = [int(x[2]) if x[2].isdigit() else 0 for x in t["xi"][1:]]
            if nos != sorted(nos):
                for i, x in enumerate(t["xi"]):
                    slots[x[0]].append(i)
    stad = collections.defaultdict(collections.Counter)
    for m in matches.values():
        if m.get("stadium") and m["teams"][0]["kulup"]:
            stad[m["teams"][0]["kulup"]][m["stadium"]] += 1
    out = os.path.join(ROOT, "data", "clubs", league)
    os.makedirs(out, exist_ok=True)
    today = datetime.date.today().isoformat()
    for kid, (slug, name, city) in meta.items():
        path = os.path.join(out, f"{slug}.json")
        old = {}
        if os.path.exists(path):
            old = {p.get("tff"): p for p in json.load(open(path, encoding="utf-8"))["players"]}
        players = []
        wpos = wiki_pos(slug)
        for line in open(os.path.join(raw, f"kulup-{kid}.txt"), encoding="utf-8"):
            if not line.strip():
                continue
            n, no, pos, age, nat, apps, sub, g, _a, tid = line.rstrip("\n").split("|")
            age = int(age)
            e = espn.get(tid)
            src = "TFF"
            if pos != "G":
                w = wpos(n, no) or wpos(NAMES.get(n, n), no) or (wpos(e["name"], no) if e and e.get("name") else None)
                if e and e.get("pos") in ("G", "D", "M", "F"):
                    pos, src = e["pos"], "ESPN"
                elif w and w != "G":
                    pos, src = w, "Vikipedi"
                elif len(slots[tid]) >= 2:
                    avg = sum(slots[tid]) / len(slots[tid])
                    pos, src = ("D" if avg < 5 else "M" if avg < 7.6 else "F"), "TFF ilk 11"
                else:
                    pos, src = "M", "tahmin"
            nat = TFF_NAT.get(nat, nat)  # eski ham dosyalarda kalan kodlar
            if e:
                # uyrukta TFF lisansı esas (yabancı sayısı buna göre); ESPN sadece belirsiz kodlarda
                if e.get("nat") and nat in ("Birleşik Krallık", "Kore", ""):
                    nat = EN_NAT.get(e["nat"], e["nat"])
                if nat != "Türkiye" and e.get("name"):
                    n = e["name"]
            n = names.get(n, n)
            prev = old.get(tid, {})
            cls = classes.get(slug, {}).get(n, prev.get("class", youth if age <= 19 else default))
            players.append({"name": prev.get("name", n), "num": num(no), "pos": P[pos], "age": age, "nat": nat,
                            "apps": num(apps), "sub": num(sub), "goals": num(g) if pos != "G" else None,
                            "assists": None, "minutes": None, "class": cls, "tff": tid, "pos_src": src})
        if not players:  # kadrosu olmayan kulüp (ör. ligden çekilmiş): sadece puan durumunda görünür
            if os.path.exists(path):
                os.remove(path)
            print(f"{slug}: kadro yok, atlandı")
            continue
        st = tr_title(stad[kid].most_common(1)[0][0].rstrip(" -"), True) if stad[kid] else ""
        club = {"slug": slug, "name": name, "city": city, "stadium": st,
                "source": f"TFF maç raporları ({label}): maç, yedek, gol; TFF asist kaydetmez",
                "no_assists": True, "updated": today, "players": players}
        json.dump(club, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        src = collections.Counter(p["pos_src"] for p in players)
        print(f"{slug}: {len(players)} oyuncu, stat: {st}, mevki kaynağı: {dict(src)}")


if __name__ == "__main__":
    run()
