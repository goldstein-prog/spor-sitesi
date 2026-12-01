"""Diğer Avrupa ligleri için editör kulüp kademeleri: büyük kulüplerin oyuncularına varsayılan seviyenin üstüne ek.
Seviye = varsayılan (espn_fetch.DEFAULTS; 19 yaş ve altı genç varsayılanı) + kulüp eki. PLAYERS ile tek tek ayar yapılabilir.
Kullanım: python3 tools/europe_tiers.py   (yalnızca bu listedeki liglerin kulüp dosyalarını günceller)

Gerekçe: bu liglerde oyuncu başına editör seviyesi henüz yok; kulüp kademesi, Avrupa kupalarındaki düzenli varlık ve
kulübün piyasadaki alım/satım gücü (ör. 2026 yazında ödenen bedeller) üzerinden editörce belirlenir."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from espn_fetch import DEFAULTS  # noqa: E402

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
    "rusya-premier-lig": {"zenit-st-petersburg": 1.0, "krasnodar": 1.0, "spartak-moscow": 0.5, "cska-moscow": 0.5,
                          "lokomotiv-moscow": 0.5, "dinamo-moscow": 0.5},
}
PLAYERS = {}  # {lig: {kulüp: {oyuncu: seviye}}}


def apply():
    for lg, bonus in CLUB_BONUS.items():
        default, youth = DEFAULTS[lg]
        d = os.path.join(ROOT, "data", "clubs", lg)
        for f in sorted(os.listdir(d)):
            c = json.load(open(os.path.join(d, f), encoding="utf-8"))
            b = bonus.get(c["slug"], 0.0)
            own = PLAYERS.get(lg, {}).get(c["slug"], {})
            for p in c["players"]:
                p["class"] = own.get(p["name"], (youth if (p.get("age") or 99) <= 19 else default) + b)
            json.dump(c, open(os.path.join(d, f), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(lg, "tamam")


if __name__ == "__main__":
    apply()
