"""Diğer Avrupa, Amerika, Asya ve Afrika ligleri için editör kulüp kademeleri: büyük kulüplerin oyuncularına varsayılan seviyenin üstüne ek.
Seviye = varsayılan (espn_fetch.DEFAULTS; 19 yaş ve altı genç varsayılanı) + kulüp eki. PLAYERS ile tek tek ayar yapılabilir.
Kullanım: python3 tools/europe_tiers.py   (yalnızca bu listedeki liglerin kulüp dosyalarını günceller)

Gerekçe: bu liglerde oyuncu başına editör seviyesi henüz yok; kulüp kademesi, Avrupa kupalarındaki düzenli varlık ve
kulübün piyasadaki alım/satım gücü (ör. 2026 yazında ödenen bedeller) üzerinden editörce belirlenir."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from espn_fetch import DEFAULTS  # noqa: E402
from update_squad import key  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

CLUB_BONUS = {
    "eredivisie": {"psv-eindhoven": 1.0, "ajax-amsterdam": 1.0, "feyenoord-rotterdam": 1.0, "az-alkmaar": 0.5, "fc-twente": 0.5, "fc-utrecht": 0.5},
    "belcika-pro-lig": {"club-brugge": 1.0, "anderlecht": 0.5, "racing-genk": 0.5, "union-st-gilloise": 0.5, "kaa-gent": 0.5, "antwerp": 0.5, "standard-liege": 0.5},
    "iskocya-premiership": {"celtic": 1.0, "rangers": 1.0},
    "avusturya-bundesliga": {"rb-salzburg": 1.0, "sk-sturm-graz": 0.5, "rapid-vienna": 0.5, "lask-linz": 0.5, "austria-vienna": 0.5},
    "yunanistan-super-lig": {"olympiacos": 1.0, "paok": 1.0, "panathinaikos": 1.0, "aek-athens": 1.0, "aris": 0.5},
    "danimarka-superliga": {"fc-kobenhavn": 1.0, "fc-midtjylland": 1.0, "brondby-if": 0.5, "fc-nordsjaelland": 0.5, "agf": 0.5},
    "eliteserien": {"bodoglimt": 1.0, "molde": 0.5, "rosenborg": 0.5, "sk-brann": 0.5},
    "allsvenskan": {"malmo-ff": 1.0, "djurgarden": 0.5, "hammarby-if": 0.5, "aik": 0.5, "if-elfsborg": 0.5, "bk-hacken": 0.5},
    "mls": {"inter-miami-cf": 1.0, "lafc": 0.5, "la-galaxy": 0.5, "atlanta-united-fc": 0.5, "seattle-sounders-fc": 0.5, "columbus-crew": 0.5},
    "brezilya-serie-a": {"flamengo": 1.0, "palmeiras": 1.0, "botafogo": 0.5, "cruzeiro": 0.5, "corinthians": 0.5, "sao-paulo": 0.5,
                         "atletico-mg": 0.5, "fluminense": 0.5, "internacional": 0.5, "gremio": 0.5, "red-bull-bragantino": 0.5},
    "arjantin-lpf": {"river-plate": 1.0, "boca-juniors": 1.0, "racing-club": 0.5, "independiente": 0.5, "estudiantes-de-la-plata": 0.5,
                     "velez-sarsfield": 0.5, "talleres-cordoba": 0.5},
    "meksika-liga-mx": {"america": 1.0, "monterrey": 1.0, "tigres-uanl": 1.0, "cruz-azul": 0.5, "guadalajara": 0.5, "toluca": 0.5, "pachuca": 0.5},
    "kolombiya-primera-a": {"atletico-nacional": 1.0, "millonarios": 0.5, "america-de-cali": 0.5, "atletico-junior": 0.5, "independiente-santa-fe": 0.5},
    "sili-primera": {"colo-colo": 1.0, "universidad-de-chile": 0.5, "universidad-catolica": 0.5},
    "suudi-pro-lig": {"al-hilal": 1.0, "al-nassr": 1.0, "al-ahli": 1.0, "al-ittihad": 1.0, "al-qadsiah": 1.0, "al-shabab": 0.5, "al-ettifaq": 0.5},
    "j1-lig": {"vissel-kobe": 0.5, "kashima-antlers": 0.5, "urawa-red-diamonds": 0.5, "sanfrecce-hiroshima": 0.5, "kawasaki-frontale": 0.5, "yokohama-f-marinos": 0.5},
    "cin-super-lig": {"shanghai-port-fc": 0.5, "shanghai-shenhua-fc": 0.5, "shandong-taishan": 0.5, "chengdu-rongcheng": 0.5, "beijing-guoan": 0.5},
    "a-league": {"melbourne-city-fc": 0.5, "sydney-fc": 0.5, "auckland-fc": 0.5},
    "hindistan-super-lig": {"mohun-bagan-super-giant": 0.5, "fc-goa": 0.5, "bengaluru-fc": 0.5, "mumbai-city-fc": 0.5},
    "guney-afrika-premiership": {"mamelodi-sundowns": 1.0, "orlando-pirates": 0.5, "kaizer-chiefs": 0.5},
    "polonya-ekstraklasa": {"legia-warszawa": 1.0, "lech-poznan": 1.0, "rakow-czestochowa": 0.5, "jagiellonia-bialystok": 0.5,
                            "pogon-szczecin": 0.5},
    "cekya-chance-liga": {"sk-slavia-praha": 1.0, "ac-sparta-praha": 1.0, "fc-viktoria-plzen": 1.0, "fc-banik-ostrava": 0.5},
    "ukrayna-premier-lig": {"shakhtar-donetsk": 1.0, "dynamo-kyiv": 1.0, "polissya-zhytomyr": 0.5},
    "romanya-superliga": {"fcsb": 1.0, "fc-cfr-cluj": 0.5, "universitatea-craiova": 0.5, "fc-rapid": 0.5},
    "isvicre-super-lig": {"fc-basel": 1.0, "bsc-young-boys": 1.0, "servette-fc": 0.5, "fc-lugano": 0.5},
    "rusya-premier-lig": {"zenit-st-petersburg": 1.0, "krasnodar": 1.0, "spartak-moscow": 0.5, "cska-moscow": 0.5,
                          "lokomotiv-moscow": 0.5, "dinamo-moscow": 0.5},
}
PLAYERS = {}  # {lig: {kulüp: {oyuncu: seviye}}}
# Kulüpten bağımsız yıldız seviyeleri (lig içinde ada göre; bulunamayan atlanır). Ölçek diğer liglerle aynı:
# Bu liglerin kendi ölçeği (lig tabanı ayrı): varsayılan 4-4,5, ligin yıldızı 5,5-6,5. Üst liglerdeki 7-10 ölçeğiyle
# karşılaştırılmaz; ligin tabanı zaten daha düşük.
STARS = {
    "suudi-pro-lig": {"Cristiano Ronaldo": 6.5, "Karim Benzema": 6, "Tijjani Reijnders": 6.5, "Crysencio Summerville": 6, "Ollie Watkins": 6,
                      "Francisco Trincão": 6, "Riyad Mahrez": 5.5, "Ivan Toney": 5.5, "Franck Kessié": 5.5, "Édouard Mendy": 5.5,
                      "Merih Demiral": 5.5, "Roger Ibáñez": 5.5, "Galeno": 5.5, "Enzo Millot": 5.5, "Rúben Neves": 5.5,
                      "Kalidou Koulibaly": 5.5, "Theo Hernández": 6, "Darwin Núñez": 5.5, "Malcom": 5.5, "Sergej Milinković-Savić": 5.5,
                      "Yassine Bounou": 5.5, "João Félix": 6, "Kingsley Coman": 5.5, "Mateo Retegui": 5.5, "Julián Quiñones": 5,
                      "Iñigo Martínez": 5, "N'Golo Kanté": 5, "Fabinho": 5, "Marcelo Brozović": 5, "Sadio Mané": 5,
                      "Eduard Spertsyan": 5, "Samú Costa": 5, "Jan-Carlo Simic": 5, "Mohamed Simakan": 5.5, "Houssem Aouar": 5,
                      "Steven Bergwijn": 5, "Aleksandar Mitrović": 5.5, "Nahitan Nández": 5, "Moussa Dembélé": 5},
    "mls": {"Lionel Messi": 6.5, "Son Heung-Min": 6, "Rodrigo De Paul": 5.5, "Thomas Müller": 5, "Luis Suárez": 5,
            "Josh Sargent": 5.5, "Denis Bouanga": 5.5, "Hirving Lozano": 5, "Emil Forsberg": 4.5, "Riqui Puig": 5, "Evander": 5,
            "Breel Embolo": 5, "Germán Berterame": 5, "Miguel Almirón": 5},
    "brezilya-serie-a": {"Lucas Paquetá": 6, "Giorgian De Arrascaeta": 5.5, "Pedro": 5.5, "Jorginho": 5, "Vitor Roque": 5.5,
                         "Andreas Pereira": 5, "Danilo": 5, "Alex Sandro": 5, "Samuel Lino": 5.5, "Gerson": 5.5, "Luiz Henrique": 5.5,
                         "Raphael Veiga": 5, "Matheus Pereira": 5, "Hulk": 4.5, "Memphis Depay": 5, "Alexander Barboza": 4.5},
    "meksika-liga-mx": {"Orbelín Pineda": 5, "Federico Viñas": 5, "Elías Montiel": 5, "Luís Esteves": 4.5, "Sergio Canales": 5,
                        "Sergio Ramos": 5, "Allan Saint-Maximin": 5, "Ángel Correa": 5, "Lucas Ocampos": 5, "Juan Brunetta": 5},
}


# Kurala dayalı yıldız seviyesi (31 Ara 2026, değer güncellemesi görevi): editörün tek tek seviye vermediği oyuncular için
# kişisel ek veriden belirlenir. Ligin oynanan haftalarının en az %50'sinde oynamış (KL hariç) oyuncular arasında
# maç başı (gol + 0,7 x asist) / mevki beklentisi oranı ligin en iyi %5'indeyse +0,5, en iyi %1'indeyse +1,0
# (defans yarı etkili); bu düzenli oynayanlardan 21 yaş ve altı olanlara +0,25. Asist verisi olmayan liglerde yalnız gol.
STAR_RULE = True
EXPECTED_GA = {"FV": .55, "OS": .3, "DF": .08, "KL": 0}


def star_bonus(clubs, week):
    rows = []
    for c in clubs:
        na = bool(c.get("no_assists"))
        for p in c["players"]:
            apps = p.get("apps")
            if p.get("pos") == "KL" or not apps or week <= 0 or apps < .5 * week or p.get("goals") is None:
                continue
            exp = EXPECTED_GA[p["pos"]] * (.7 if na else 1)
            ga = (p["goals"] or 0) + (0 if na else .7 * (p.get("assists") or 0))
            rows.append((ga / apps / exp, c["slug"], p["name"], p["pos"], p.get("age") or 99))
    rows.sort(reverse=True)
    n = len(rows)
    top1, top5 = max(1, round(n * .01)), max(1, round(n * .05))
    out = {}
    for i, (r, cs, nm, pos, age) in enumerate(rows):
        b = 1.0 if i < top1 else .5 if i < top5 else 0.0
        if pos == "DF":
            b /= 2
        if age <= 21:
            b += .25
        if b:
            out[(cs, nm)] = b
    return out


def apply():
    for lg, bonus in CLUB_BONUS.items():
        default, youth = DEFAULTS[lg]
        sp = os.path.join(ROOT, "data", "standings", f"{lg}.json")
        week = json.load(open(sp, encoding="utf-8")).get("week", 0) if os.path.exists(sp) else 0
        d = os.path.join(ROOT, "data", "clubs", lg)
        files = sorted(os.listdir(d))
        allc = [json.load(open(os.path.join(d, f), encoding="utf-8")) for f in files]
        sb = star_bonus(allc, week) if STAR_RULE else {}
        for f, c in zip(files, allc):
            b = bonus.get(c["slug"], 0.0)
            own = PLAYERS.get(lg, {}).get(c["slug"], {})
            stars = {key(n): v for n, v in STARS.get(lg, {}).items()}
            # ESPN bazı kulüplerde maç sayılarını eksik veriyor (ör. Arjantin'de 16 haftada en çok 2 maç): bu kulüplerde
            # istatistik "doğrulanamadı" sayılır (oynama süresi temkinli varsayım, performans nötr)
            mx = max([int(p.get("apps") or 0) for p in c["players"]] or [0])
            if c["players"] and week >= 6 and mx < 0.5 * week:
                for p in c["players"]:
                    p["apps"] = p["sub"] = p["goals"] = p["assists"] = None
                c["stats_note"] = "ESPN istatistikleri eksik"
                print(f"  {c['slug']}: istatistik eksik (en çok {mx} maç / {week} hafta)")
            for p in c["players"]:
                base = (youth if (p.get("age") or 99) <= 19 else default) + b + sb.get((c["slug"], p["name"]), 0.0)
                p["class"] = own.get(p["name"], stars.get(key(p["name"]), base))
            json.dump(c, open(os.path.join(d, f), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(lg, "tamam", f"(yıldız kuralı: {len(sb)} oyuncu)" if sb else "")


if __name__ == "__main__":
    apply()
