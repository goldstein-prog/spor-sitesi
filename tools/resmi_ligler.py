"""ESPN'in güncel sezonu kapsamadığı ligler için resmî lig sitelerinden veri aracı.

Kaynaklar (her biri ligin kendi resmî sitesi; sayfaların okuduğu veriyi okur):
  polonya-ekstraklasa  ekstraklasa.org     kulüp sayfası: kadro + maç/dakika/gol/asist; oyuncu sayfası: doğum tarihi, uyruk
  cekya-chance-liga    chanceliga.cz       kulüp kadro tablosu (mevki, uyruk, doğum) + kulüp istatistik tablosu (maç/dakika/gol/asist)
  romanya-superliga    lpf.ro              kulüp kadro kartları (mevki) + oyuncu sayfası (yaş, hafta hafta gol/dakika); mevkisi
                                           belirtilmeyen oyuncular gösterilmez (sayıları kulüp sayfasında yazılır), uyruk ve asist yok
  isvicre-super-lig    sfl.ch              lig veri servisi (kadro + maç/dakika/gol/asist, puan durumu); oyuncu sayfası: doğum tarihi

Kullanım:
  python3 tools/resmi_ligler.py init <lig|all>       kulüp dosyalarını oluşturur (boş kadro; şehir/stat Vikipedi'den, ESPN ligleri gibi)
  python3 tools/resmi_ligler.py fetch <lig|all>      kadro + istatistik -> tools/raw/<lig>/<kulüp>.txt (+ .min.json dakikalar)
  python3 tools/resmi_ligler.py apply <lig|all>      kadroları siteye uygular (seviyeler korunur) ve dakikaları yazar
  python3 tools/resmi_ligler.py standings <lig|all>  puan durumu -> data/standings/<lig>.json

Ham satır: Ad|No|Mevki|Yaş|Uyruk|Maç|Yedek|Gol|Asist (lig maçları, güncel sezon). Dakika ayrı dosyada; formül süre payını
dakikadan hesaplar (kulübün en çok oynayanına göre).
"""
import concurrent.futures, datetime, html, json, os, re, subprocess, sys, time, urllib.parse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from lp_fetch import ISO  # noqa: E402  (ISO-2 -> Türkçe ülke adı)

TODAY = datetime.date.today()
MAP_FILE = os.path.join(ROOT, "data", "resmi_ligler.json")

# --- ülke adları (sitelerin dilinden ISO-2'ye) -------------------------------------------------------------
PL_NAT = {"Polska": "PL", "Albania": "AL", "Algieria": "DZ", "Angola": "AO", "Argentyna": "AR", "Armenia": "AM", "Australia": "AU",
          "Austria": "AT", "Azerbejdżan": "AZ", "Belgia": "BE", "Białoruś": "BY", "Bośnia i Hercegowina": "BA", "Brazylia": "BR",
          "Bułgaria": "BG", "Chorwacja": "HR", "Czarnogóra": "ME", "Czechy": "CZ", "Dania": "DK", "Demokratyczna Republika Konga": "CD",
          "DR Konga": "CD", "Estonia": "EE", "Finlandia": "FI", "Francja": "FR", "Gabon": "GA", "Gambia": "GM", "Ghana": "GH",
          "Grecja": "GR", "Gruzja": "GE", "Gwinea": "GN", "Gwinea Bissau": "GW", "Gwinea Równikowa": "GQ", "Hiszpania": "ES",
          "Holandia": "NL", "Irlandia": "IE", "Islandia": "IS", "Izrael": "IL", "Japonia": "JP", "Kamerun": "CM", "Kanada": "CA",
          "Kazachstan": "KZ", "Kolumbia": "CO", "Kongo": "CG", "Korea Południowa": "KR", "Kosowo": "XK", "Kostaryka": "CR",
          "Litwa": "LT", "Łotwa": "LV", "Luksemburg": "LU", "Macedonia Północna": "MK", "Mali": "ML", "Maroko": "MA", "Meksyk": "MX",
          "Mołdawia": "MD", "Niemcy": "DE", "Nigeria": "NG", "Norwegia": "NO", "Paragwaj": "PY", "Peru": "PE", "Portugalia": "PT",
          "Republika Zielonego Przylądka": "CV", "Rumunia": "RO", "Senegal": "SN", "Serbia": "RS", "Słowacja": "SK", "Słowenia": "SI",
          "Stany Zjednoczone": "US", "USA": "US", "Szwajcaria": "CH", "Szwecja": "SE", "Togo": "TG", "Tunezja": "TN", "Turcja": "TR",
          "Ukraina": "UA", "Urugwaj": "UY", "Węgry": "HU", "Wenezuela": "VE", "Wielka Brytania": "GB", "Anglia": "GB",
          "Szkocja": "GB-SCT", "Walia": "GB-WLS", "Irlandia Północna": "GB-NIR", "Wybrzeże Kości Słoniowej": "CI", "Włochy": "IT",
          "Zambia": "ZM", "Zimbabwe": "ZW", "Ekwador": "EC", "Chile": "CL", "Cypr": "CY", "Egipt": "EG", "Etiopia": "ET",
          "Haiti": "HT", "Jamajka": "JM", "Kenia": "KE", "Liberia": "LR", "Malta": "MT", "Mozambik": "MZ", "Niger": "NE",
          "Rosja": "RU", "Sierra Leone": "SL", "Sudan": "SD", "Uganda": "UG", "Uzbekistan": "UZ", "Burkina Faso": "BF",
          "Benin": "BJ", "Curaçao": "CW", "Surinam": "SR", "Mauretania": "MR", "Komory": "KM", "Tanzania": "TZ", "Libia": "LY",
          "Iran": "IR", "Irak": "IQ", "Chiny": "CN", "Nowa Zelandia": "NZ", "Panama": "PA", "Honduras": "HN", "Gujana": "GY",
          "Kuba": "CU", "Madagaskar": "MG", "Republika Południowej Afryki": "ZA", "RPA": "ZA", "Andora": "AD", "Gibraltar": "GI",
          "Wyspy Owcze": "FO", "Lichtenstein": "LI", "San Marino": "SM", "Boliwia": "BO", "Dominikana": "DO", "Rwanda": "RW",
          "Burundi": "BI", "Czad": "TD", "Republika Środkowoafrykańska": "CF", "Gwadelupa": "GP", "Martynika": "MQ", "Tajlandia": "TH"}
CH_NAT = {"Suisse": "CH", "Allemagne": "DE", "Autriche": "AT", "France": "FR", "Italie": "IT", "Espagne": "ES", "Portugal": "PT",
          "Belgique": "BE", "Pays-Bas": "NL", "Angleterre": "GB", "Écosse": "GB-SCT", "Pays de Galles": "GB-WLS",
          "Irlande du Nord": "GB-NIR", "Irlande": "IE", "Danemark": "DK", "Suède": "SE", "Norvège": "NO", "Finlande": "FI",
          "Islande": "IS", "Pologne": "PL", "République Tchèque": "CZ", "Tchéquie": "CZ", "Slovaquie": "SK", "Hongrie": "HU",
          "Roumanie": "RO", "Bulgarie": "BG", "Serbie": "RS", "Croatie": "HR", "Slovénie": "SI", "Bosnie-Herzégovine": "BA",
          "Monténégro": "ME", "Macédoine du Nord": "MK", "Albanie": "AL", "Kosovo": "XK", "Grèce": "GR", "Chypre": "CY",
          "Turquie": "TR", "Ukraine": "UA", "Russie": "RU", "Géorgie": "GE", "Arménie": "AM", "Azerbaïdjan": "AZ",
          "Lituanie": "LT", "Lettonie": "LV", "Estonie": "EE", "Luxembourg": "LU", "Liechtenstein": "LI", "Malte": "MT",
          "Israël": "IL", "États-Unis": "US", "Etats-Unis": "US", "Canada": "CA", "Mexique": "MX", "Argentine": "AR",
          "Brésil": "BR", "Uruguay": "UY", "Paraguay": "PY", "Chili": "CL", "Colombie": "CO", "Venezuela": "VE", "Équateur": "EC",
          "Pérou": "PE", "Bolivie": "BO", "Costa Rica": "CR", "Panama": "PA", "Honduras": "HN", "Jamaïque": "JM", "Haïti": "HT",
          "Curaçao": "CW", "Suriname": "SR", "Guinée-Bissau": "GW", "Cap-Vert": "CV", "Angola": "AO", "Mozambique": "MZ",
          "Guinée": "GN", "Sénégal": "SN", "Mali": "ML", "Côte d'Ivoire": "CI", "Ghana": "GH", "Nigeria": "NG", "Nigéria": "NG",
          "Cameroun": "CM", "République Démocratique du Congo": "CD", "RD Congo": "CD", "Congo": "CG", "Gabon": "GA",
          "Guinée équatoriale": "GQ", "Togo": "TG", "Bénin": "BJ", "Burkina Faso": "BF", "Niger": "NE", "Gambie": "GM",
          "Sierra Leone": "SL", "Liberia": "LR", "Maroc": "MA", "Algérie": "DZ", "Tunisie": "TN", "Égypte": "EG", "Libye": "LY",
          "Afrique du Sud": "ZA", "Zambie": "ZM", "Zimbabwe": "ZW", "Kenya": "KE", "Tanzanie": "TZ", "Ouganda": "UG",
          "Madagascar": "MG", "Comores": "KM", "Mauritanie": "MR", "Japon": "JP", "Corée du Sud": "KR", "Chine": "CN",
          "Australie": "AU", "Iran": "IR", "Irak": "IQ", "Arabie saoudite": "SA", "Qatar": "QA", "Ouzbékistan": "UZ",
          "Kazakhstan": "KZ", "Nouvelle-Zélande": "NZ", "Éthiopie": "ET", "Soudan": "SD", "Erythrée": "ER", "Érythrée": "ER",
          "Burundi": "BI", "Rwanda": "RW", "Tchad": "TD", "République centrafricaine": "CF", "Guadeloupe": "GP",
          "Martinique": "MQ", "Guyane": "GF", "Syrie": "SY", "Liban": "LB", "Moldavie": "MD", "Biélorussie": "BY",
          "Îles Féroé": "FO", "Andorre": "AD", "Saint-Marin": "SM", "Gibraltar": "GI", "Thaïlande": "TH", "Vietnam": "VN",
          "Philippines": "PH", "Inde": "IN", "Jordanie": "JO", "Palestine": "PS", "Sud-Soudan": "SS", "Cuba": "CU",
          "République dominicaine": "DO", "Trinité-et-Tobago": "TT", "Grenade": "GD", "Guyana": "GY", "Salvador": "SV",
          "Guatemala": "GT", "Nicaragua": "NI", "Mauritius": "MU", "Maurice": "MU", "Namibie": "NA", "Botswana": "BW",
          "Malawi": "MW", "Eswatini": "SZ", "Lesotho": "LS", "Sao Tomé-et-Principe": "ST", "Djibouti": "DJ", "Somalie": "SO", "Afghanistan": "AF"}
EXTRA_ISO = {"GB-SCT": "İskoçya", "GB-WLS": "Galler", "GB-NIR": "Kuzey İrlanda", "GB": "İngiltere", "MD": "Moldova", "LI": "Lihtenştayn",
             "GI": "Cebelitarık", "FO": "Faroe Adaları", "SM": "San Marino", "ET": "Etiyopya", "SD": "Sudan", "SS": "Güney Sudan",
             "ER": "Eritre", "BI": "Burundi", "RW": "Ruanda", "TD": "Çad", "CF": "Orta Afrika Cumhuriyeti", "GP": "Guadeloupe",
             "MQ": "Martinik", "GF": "Fransız Guyanası", "SY": "Suriye", "LB": "Lübnan", "TH": "Tayland", "VN": "Vietnam",
             "PH": "Filipinler", "IN": "Hindistan", "JO": "Ürdün", "PS": "Filistin", "TT": "Trinidad ve Tobago", "GD": "Grenada",
             "GY": "Guyana", "SV": "El Salvador", "GT": "Guatemala", "NI": "Nikaragua", "NA": "Namibya", "BW": "Botsvana",
             "MW": "Malavi", "SZ": "Esvatini", "LS": "Lesotho", "DJ": "Cibuti", "SO": "Somali", "SA": "Suudi Arabistan",
             "QA": "Katar", "UZ": "Özbekistan", "KZ": "Kazakistan", "BY": "Belarus", "CU": "Küba", "DO": "Dominik Cumhuriyeti",
             "MU": "Mauritius", "NZ": "Yeni Zelanda", "AD": "Andorra", "GE": "Gürcistan", "AF": "Afganistan"}
CZ_FLAG = {"SC": "GB-SCT"}  # chanceliga.cz bayrak kodu: sc = İskoçya (ör. Andrew Irving)
UNKNOWN = set()


def tr_country(code_or_name, table=None):
    """Sitenin ülke adı/ISO kodu -> Türkçe ad. Çifte uyruk ('A / B'): ilki (doğduğu/temsil ettiği ülke)."""
    s = (code_or_name or "").split("/")[0].strip()
    if not s or s == "-":
        return ""
    code = table.get(s) if table is not None else CZ_FLAG.get(s.upper(), s.upper())
    if code is None:
        UNKNOWN.add(s)
        return s
    name = EXTRA_ISO.get(code) or ISO.get(code)
    if not name:
        UNKNOWN.add(code)
        return code
    return name


# --- ortak yardımcılar ----------------------------------------------------------------------------------------
def curl(url, headers=(), tries=4):
    args = ["curl", "-sL", "-m", "40", "--fail", "-A", "Mozilla/5.0"]
    for h in headers:
        args += ["-H", h]
    for i in range(tries):
        r = subprocess.run(args + [url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout.decode("utf-8", "replace")
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"alınamadı: {url}")


def age_of(d):
    """'YYYY-MM-DD...' ya da 'DD.MM.YYYY' -> yaş."""
    if not d:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", d) or None
    if m:
        y, mo, da = map(int, m.groups())
    else:
        m = re.match(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", d.strip())
        if not m:
            return None
        da, mo, y = map(int, m.groups())
    return TODAY.year - y - ((TODAY.month, TODAY.day) < (mo, da))


def next_f(page):
    """Next.js (app router) sayfasındaki sunucu verisini tek metin olarak döndürür."""
    parts = re.findall(r'self.__next_f.push\(\[1,"(.*?)"\]\)', page, re.S)
    return "".join(json.loads('"' + p + '"') for p in parts)


def cells(row):
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
            for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]


def i0(x):
    try:
        return int(str(x).replace("\xa0", "").replace(" ", ""))
    except (TypeError, ValueError):
        return 0


# --- Polonya: ekstraklasa.org ---------------------------------------------------------------------------------
class Polonya:
    id = "polonya-ekstraklasa"
    SITE = "https://ekstraklasa.org"
    POS = {"goalkeeper": "G", "defender": "D", "midfielder": "M", "forward": "F", "attacker": "F"}
    source = "Ekstraklasa resmî sitesi (ekstraklasa.org)"

    def teams(self):
        t = next_f(curl(f"{self.SITE}/tabela/"))
        i = t.find('"rows":[{"rank"')
        rows = json.JSONDecoder().raw_decode(t[i + 7:])[0]
        return [{"key": r["href"].strip("/").split("/")[-1], "name": r["teamName"], "row": r} for r in rows]

    def squad(self, key):
        t = next_f(curl(f"{self.SITE}/kluby/{key}/"))
        i = t.find('"initialPlayerStats":')
        arr = json.JSONDecoder().raw_decode(t[i + len('"initialPlayerStats":'):])[0]
        out = []
        prof = {}
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            for slug, pr in zip([p.get("slug") for p in arr],
                                ex.map(lambda p: self.profile(p["slug"]) if p.get("slug") and p.get("position") else {}, arr)):
                prof[slug] = pr
        for p in arr:
            pos = self.POS.get(p.get("position") or "")
            if not pos:
                continue
            s = p.get("stats") or {}
            pr = prof.get(p.get("slug")) or {}
            dn = p.get("display_name") or ""
            name = dn if dn and not re.match(r"^\w{1,2}\. ", dn) else f"{p.get('first_name', '')} {p.get('last_name', '')}".strip()
            out.append({"name": name, "num": pr.get("num"), "pos": pos, "age": age_of(pr.get("birth")),
                        "nat": tr_country(pr.get("nat"), PL_NAT), "apps": i0(s.get("appearances")), "sub": i0(s.get("total_sub_on")),
                        "goals": i0(s.get("goals")), "assists": i0(s.get("goal_assist")), "minutes": i0(s.get("mins_played"))})
        return out

    def profile(self, slug):
        t = next_f(curl(f"{self.SITE}/zawodnik/{slug}/"))
        i = t.find(f'"playerSlug":"{slug}"')
        if i < 0:
            return {}
        seg = t[i:i + 6000]
        b = re.search(r'"birthDate":"([^"]*)"', seg)
        n = re.search(r'"nationalityName":"([^"]*)"', seg)
        sh = re.search(r'"seasonThemeById":\{"[^"]+":\{[^{}]*?"shirtNumber":(\d+)', seg)
        return {"birth": b.group(1) if b else None, "nat": n.group(1) if n else "", "num": int(sh.group(1)) if sh else None}

    def standings(self):
        return [{"key": t["key"], "o": t["row"]["played"], "w": t["row"]["won"], "d": t["row"]["drawn"], "l": t["row"]["lost"],
                 "av": t["row"]["goalDifference"], "p": t["row"]["points"]} for t in self.teams()]


# --- Çekya: chanceliga.cz ---------------------------------------------------------------------------------------
class Cekya:
    id = "cekya-chance-liga"
    SITE = "https://www.chanceliga.cz"
    SEASON = "2027"  # sitenin sezon kodu: 2026/2027
    POS = {"B": "G", "O": "D", "Z": "M", "U": "F"}
    source = "Chance Liga resmî sitesi (chanceliga.cz)"

    def _table(self, page):
        best = []
        for tb in re.findall(r"<table.*?</table>", page, re.S):
            rows = re.findall(r"<tr.*?</tr>", tb, re.S)
            if len(rows) > len(best):
                best = rows
        return best

    def teams(self):
        page = curl(f"{self.SITE}/tabulka")
        out, seen = [], set()
        tb = re.findall(r"<table.*?</table>", page, re.S)
        for r in re.findall(r"<tr.*?</tr>", tb[0] if tb else "", re.S)[1:]:  # ilk tablo: genel puan durumu
            m = re.search(r'href="/klub/(\d+)-([^"]+)"[^>]*>\s*<img[^>]*alt="([^"]+)"', r)
            if m and m.group(1) not in seen:
                seen.add(m.group(1))
                c = cells(r)
                out.append({"key": f"{m.group(1)}-{m.group(2)}", "id": m.group(1), "name": html.unescape(m.group(3)), "cells": c})
        return out

    def squad(self, key):
        cid = key.split("-")[0]
        page = curl(f"{self.SITE}/klub/{self.SEASON}/kadr/{key}")
        roster = {}
        for r in re.findall(r"<tr.*?</tr>", page, re.S):
            c = cells(r)
            if len(c) < 9 or c[2] not in self.POS:
                continue
            flag = re.search(r"flag-icon-small-([a-z]{2})", r)
            roster[c[1]] = {"num": i0(c[0]) or None, "pos": self.POS[c[2]], "age": age_of(c[4]),
                            "nat": tr_country(flag.group(1) if flag else ""), "apps": i0(c[7]), "goals": i0(c[8])}
        q = urllib.parse.urlencode({"unit": 1, "status": 0, "parameter": 1, "season": self.SEASON, "game_limit": 0, "nationality": "",
                                    "age": 0, "position": 0, "order": 0, "order_dir": 0, "list_number": 0, "club": cid})
        stats = {}
        rows = self._table(curl(f"{self.SITE}/statistiky?{q}"))
        head = cells(rows[0]) if rows else []
        ix = {h: k for k, h in enumerate(head)}
        for r in rows[1:]:
            c = cells(r)
            if len(c) == len(head) and "MIN" in ix:
                stats[c[ix["Hráč"]]] = {"apps": i0(c[ix["Z"]]), "minutes": i0(c[ix["MIN"]]), "goals": i0(c[ix["G"]]), "assists": i0(c[ix["A"]])}
        out = []
        for name, p in roster.items():
            s = stats.get(name)
            if s is None:  # istatistik tablosunda yok: oynamadı (kaleciler dahil maç sayısı kadro tablosunda)
                s = {"apps": p["apps"], "minutes": p["apps"] * 90 if p["pos"] == "G" else (0 if not p["apps"] else None),
                     "goals": p["goals"], "assists": 0}
            out.append({"name": name, "num": p["num"], "pos": p["pos"], "age": p["age"], "nat": p["nat"], "sub": 0, **s})
        return out

    def standings(self):
        out = []
        for t in self.teams():
            c = t["cells"]
            gf, ga = (c[4].split(":") + ["0"])[:2]
            out.append({"key": t["key"], "o": i0(c[3]), "av": i0(gf) - i0(ga), "p": i0(c[5])})
        return out


# --- İsviçre: sfl.ch ---------------------------------------------------------------------------------------------
class Isvicre:
    id = "isvicre-super-lig"
    SITE = "https://sfl.ch"
    API = "https://origins-webex-orchestrator.origins-digital.com/trpc"
    COMP = "e0lck99w8meo9qoalfrxgo33o"  # Super League (sfl.ch sayfa verisindeki yarışma kimliği)
    HDR = ("x-account-key: Os-hXumIK", "Origin: https://sfl.ch", "Referer: https://sfl.ch/")  # sitenin kendi istemci anahtarı
    POS = {"Goalkeeper": "G", "Defender": "D", "Midfielder": "M", "Forward": "F", "Attacker": "F"}
    NAMES = {"fc-bale-1893": "FC Basel", "bsc-young-boys": "BSC Young Boys", "servette-fc": "Servette FC", "fc-lugano": "FC Lugano",
             "fc-lucerne": "FC Luzern", "fc-lausanne-sport": "FC Lausanne-Sport", "fc-saint-gall-1879": "FC St. Gallen",
             "fc-sion": "FC Sion", "fc-zurich": "FC Zürich", "grasshopper-club-zurich": "Grasshopper Club Zürich",
             "fc-winterthour": "FC Winterthur", "fc-thoune": "FC Thun", "fc-aarau": "FC Aarau", "fc-vaduz": "FC Vaduz",
             "neuchatel-xamax-fcs": "Neuchâtel Xamax", "fc-stade-lausanne-ouchy": "FC Stade Lausanne-Ouchy",
             "etoile-carouge-fc": "Étoile Carouge", "fc-wil-1900": "FC Wil", "fc-rapperswil-jona": "FC Rapperswil-Jona",
             "fc-stade-nyonnais": "FC Stade Nyonnais"}
    source = "Swiss Football League resmî sitesi (sfl.ch)"

    def call(self, proc, inp):
        u = f"{self.API}/{proc}?input={urllib.parse.quote(json.dumps(inp))}"
        return json.loads(curl(u, self.HDR))["result"]["data"]

    def teams(self):
        st = self.call("rankings.getOne", {"competitionProviderId": self.COMP, "language": "fr"})["rankings"]
        rows = st[0]["rankings"]  # normal sezon tablosu
        return [{"key": r["teamSlug"], "id": r["teamId"], "name": self.NAMES.get(r["teamSlug"], r["teamSlug"]), "row": r} for r in rows]

    def birth(self, slug):
        page = curl(f"{self.SITE}/players/{slug}")
        m = re.search(r'"birthDate":\s*"([^"]+)"', page)
        return m.group(1) if m else None

    def squad(self, key, team_id=None):
        team_id = team_id or next(t["id"] for t in self.teams() if t["key"] == key)
        data = self.call("team.getTeamPlayerStats", {"competitionProviderId": self.COMP, "teamProviderId": team_id, "language": "fr"})
        pl = [p for p in (data if isinstance(data, list) else data.get("players", [])) if p.get("type") == "player" and not p.get("hasLeftTeam")]
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            births = list(ex.map(lambda p: self.birth(p["slug"]) if p.get("slug") else None, pl))
        out = []
        for p, b in zip(pl, births):
            pos = self.POS.get(p.get("position") or "")
            if not pos:
                continue
            out.append({"name": f"{p.get('firstName', '')} {p.get('lastName', '')}".strip(), "num": p.get("jerseyNumber"), "pos": pos,
                        "age": age_of(b), "nat": tr_country(p.get("nationality"), CH_NAT), "apps": i0(p.get("gamesPlayed")), "sub": 0,
                        "goals": i0(p.get("goals")), "assists": i0(p.get("assists")), "minutes": i0(p.get("timePlayed"))})
        return out

    def standings(self):
        return [{"key": t["key"], "o": t["row"]["gamesPlayed"], "w": t["row"]["gamesWon"], "d": t["row"]["gamesDraw"],
                 "l": t["row"]["gamesLost"], "av": t["row"]["goalDifference"], "p": t["row"]["points"]} for t in self.teams()]


# --- Ukrayna: upl.ua ------------------------------------------------------------------------------------------------
class Ukrayna:
    id = "ukrayna-premier-lig"
    SITE = "https://www.upl.ua/en"
    SEASON, TOUR = "36", "432"  # sitenin kimlikleri: 2026/27 sezonu, Ukrayna Premier Ligi (yeni sezonda güncellenmeli)
    POS = {"Goalkeeper": "G", "Defender": "D", "Midfielder": "M", "Forward": "F"}
    source = "Ukrayna Premier Ligi resmî sitesi (upl.ua)"
    no_assists = True  # kaynakta asist yok
    short = {}  # kulüp kimliği -> maç satırlarındaki kısa ad (ör. Polissya)

    def teams(self):
        page = curl(f"{self.SITE}/tournaments/championship/{self.TOUR}")
        tb = re.findall(r"<table.*?</table>", page, re.S)
        out = []
        for r in re.findall(r"<tr.*?</tr>", tb[0] if tb else "", re.S)[1:]:
            m = re.search(r"clubs/view/(\d+)", r)
            c = cells(r)
            if m and len(c) >= 10:
                name = re.sub(r"[«»\"]", "", c[1]).strip()
                self.short[m.group(1)] = re.search(r"«([^»]+)»", c[1]).group(1) if "«" in c[1] else name.split()[0]
                out.append({"key": m.group(1), "id": m.group(1), "name": name, "cells": c})
        return out

    def stats(self, pid):
        """(maç, dakika, gol, son maç satırı) — bu sezon Ukrayna Premier Ligi."""
        page = curl(f"{self.SITE}/people/view/{pid}?season={self.SEASON}&tournament={self.TOUR}")
        t = re.search(r'id="tournament".*?<option value="(\d+)" selected', page, re.S)
        if not t or t.group(1) != self.TOUR:  # bu sezon Premier Lig'de kaydı yok
            return 0, 0, 0, ""
        m = re.search(r"Matches:\s*(\d+).*?Minutes:\s*(\d+).*?Scored:\s*(\d+)", page, re.S)
        rows = re.findall(r"<tr data-key.*?</tr>", page, re.S)
        last = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", rows[0]))) if rows else ""
        return (*(int(x) for x in m.groups()), last) if m else (0, 0, 0, last)

    def squad(self, key):
        page = curl(f"{self.SITE}/clubs/view/{key}")
        items = re.split(r'<div class="list-page-item item-list"', page)[1:]
        pl = []
        for it in items:
            role = re.search(r'<div class="role">([^<]+)</div>', it)
            pid = re.search(r'/en/people/view/(\d+)"><div>(.*?)</div></a>', it, re.S)
            if not role or not pid:
                continue
            num = re.search(r'<div class="number">\s*(\d+)\s*</div>', it)
            b = re.search(r'<div class="date">([^<]+)</div>', it)
            ctry = re.search(r'<div class="country">([^<]+)</div>', it)
            name = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", pid.group(2)))).strip()
            pl.append({"pid": pid.group(1), "name": name, "revoked": bool(re.search(r'No auth">\s*Revoked', it)), "num": int(num.group(1)) if num else None,
                       "pos": self.POS.get(role.group(1).strip()), "age": age_of(b.group(1) if b else ""),
                       "nat": html.unescape(ctry.group(1)).replace("`", "'").strip() if ctry else ""})
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            st = list(ex.map(lambda p: self.stats(p["pid"]), pl))
        # "Revoked" kaydı sitede hem kulüpten ayrılanlarda hem de kaydı yenilenen oyuncularda görünüyor (ör. Krasnopir
        # Polissya'da oynamaya devam ediyor). Kaydı düşmüş oyuncu, son lig maçı bu kulüpteyse kadroda sayılır.
        if not self.short:
            self.teams()
        short = self.short.get(key) or ""
        out, seen = [], set()
        for p, (apps, mins, g, last) in zip(pl, st):
            if not p["pos"] or not p["name"] or p["pid"] in seen:
                continue
            if p["revoked"] and not (apps and short and short.lower() in last.lower()):
                continue
            seen.add(p["pid"])
            out.append({"name": p["name"], "num": p["num"], "pos": p["pos"], "age": p["age"], "nat": UA_NAT.get(p["nat"], p["nat"]),
                        "apps": apps, "sub": 0, "goals": g, "assists": 0, "minutes": mins})
        return out

    def standings(self):
        return [{"key": t["key"], "o": i0(t["cells"][2]), "w": i0(t["cells"][3]), "d": i0(t["cells"][4]), "l": i0(t["cells"][5]),
                 "av": i0(t["cells"][6]) - i0(t["cells"][7]), "p": i0(t["cells"][9])} for t in self.teams()]


# upl.ua İngilizce ülke adları -> tools_import.NAT'ın tanıdığı yazım (kalanlar update_squad'da Türkçeye çevrilir)
UA_NAT = {"Cote d'Ivoire": "Ivory Coast", "Bosnia and Herzegovina": "Bosnia and Herzegovina", "Korea": "South Korea",
          "Czechia": "Czech Republic", "USA": "United States", "DR Congo": "DR Congo"}

class Romanya:
    """lpf.ro: kadro kartlarında mevki, oyuncu sayfasında yaş + tur/rövanş haftalarına göre gol ve dakika (asist, uyruk yok).
    Kaynakta mevkisi '-' olan oyuncular gösterilmez; sayıları kulüp dosyasına 'hidden_players' olarak yazılır."""
    id = "romanya-superliga"
    SITE = "https://lpf.ro"
    POS = {"Portar": "G", "Fundaș": "D", "Mijlocaș": "M", "Atacant": "F"}
    source = "Romanya Profesyonel Futbol Ligi resmî sitesi (lpf.ro)"
    no_assists = True
    hidden = {}

    def teams(self):
        page = curl(f"{self.SITE}/cluburi/fc-arges/27/clasament")  # her kulübün sayfasında tam lig tablosu var
        page = re.sub(r'title="<table.*?</table>"', "", page, flags=re.S)  # form ipuçlarındaki iç tablolar
        tb = re.search(r'<table class="clasament_general.*?</table>', page, re.S)
        out = []
        for r in re.findall(r'<tr class="echipa_row.*?</tr>', tb.group(0) if tb else "", re.S):
            m = re.search(r'href="cluburi/([^"]+/\d+)" title="([^"]+)"', r)
            c = [x for x in cells(r)]
            if m:
                out.append({"key": m.group(1), "id": m.group(1), "name": html.unescape(m.group(2)).strip(), "cells": c})
        return out

    def player(self, href):
        page = curl(f"{self.SITE}/{href}")
        def box(label):
            m = re.search(r'cs-heading">' + label + r'</td>\s*<td class="cs-white">([^<]*)</td>', page)
            return m.group(1).strip() if m else ""
        age = re.match(r"(\d+)", box("Vârsta"))
        mins = goals = apps = 0
        for row in re.findall(r'<tr><td class="text-left"[^>]*>(Goluri|Minute jucate)</td>(.*?)</tr>', page, re.S):
            vals = [re.sub(r"<[^>]+>", "", v).strip() for v in re.findall(r"<td[^>]*>(.*?)</td>", row[1], re.S)]
            if row[0] == "Goluri":
                goals += sum(i0(v) for v in vals)
            else:
                mins += sum(i0(v) for v in vals)
                apps += sum(1 for v in vals if i0(v) > 0)
        return int(age.group(1)) if age else None, apps, mins, goals

    def squad(self, key):
        page = curl(f"{self.SITE}/cluburi/{key}")
        cards = re.findall(r'href="(jucator/[^"]+/\d+)"><div class="player-card">\s*<div class="player-name"><span>(.*?)</span>(.*?)</div>'
                           r'\s*<div class="player-role">([^<]*)</div>\s*<div class="player-number">([^<]*)</div>', page, re.S)
        keep, hidden = [], 0
        for href, sur, given, role, num in cards:
            pos = self.POS.get(role.strip())
            if not pos:
                hidden += 1
                continue
            name = " ".join(w.capitalize() for w in (html.unescape(given).split() + html.unescape(sur).split()))
            name = "-".join(x[:1].upper() + x[1:] for x in name.split("-"))
            keep.append((href, name, pos, i0(num) or None))
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            st = list(ex.map(lambda k: self.player(k[0]), keep))
        out = []
        for (href, name, pos, num), (age, apps, mins, g) in zip(keep, st):
            if age is None:
                hidden += 1
                continue
            out.append({"name": name, "num": num, "pos": pos, "age": age, "nat": "", "apps": apps, "sub": 0, "goals": g,
                        "assists": 0, "minutes": mins})
        self.hidden[key] = hidden
        return out

    def standings(self):
        # sütunlar: grafik, sıra, logo, takım, MJ, V, E, Î, GM, GP, Formă, G(averaj), P
        return [{"key": t["key"], "o": i0(t["cells"][4]), "w": i0(t["cells"][5]), "d": i0(t["cells"][6]), "l": i0(t["cells"][7]),
                 "av": i0(t["cells"][8]) - i0(t["cells"][9]), "p": i0(t["cells"][-1])} for t in self.teams()]


LEAGUES = {c.id: c for c in (Polonya(), Cekya(), Isvicre(), Ukrayna(), Romanya())}


# --- komutlar ------------------------------------------------------------------------------------------------------
def load_map():
    return json.load(open(MAP_FILE, encoding="utf-8")) if os.path.exists(MAP_FILE) else {}


def do_init(lg):
    import espn_new_league as enl, club_capacity
    src = LEAGUES[lg]
    out = os.path.join(ROOT, "data", "clubs", lg)
    os.makedirs(out, exist_ok=True)
    existing = {f[:-5] for d in os.listdir(os.path.join(ROOT, "data", "clubs")) if d != lg
                for f in os.listdir(os.path.join(ROOT, "data", "clubs", d))}
    mp = load_map()
    mp[lg] = {}
    for t in src.teams():
        slug = enl.ALIASES.get(enl.key(t["name"]), enl.slugify(t["name"]))
        if slug in existing:
            slug += "-" + lg.split("-")[0][:2]
        mp[lg][slug] = {"key": t["key"], "id": t.get("id"), "name": t["name"]}
        path = os.path.join(out, f"{slug}.json")
        if os.path.exists(path):
            continue
        info = {**(enl.wiki_info(t["name"]) if enl.WIKI else {"wiki": None, "stadium": "", "city": ""}), **enl.OVERRIDES.get(slug, {})}
        json.dump({"slug": slug, "name": t["name"], "city": info["city"], "stadium": info["stadium"], "source": src.source,
                   "updated": "", "players": []}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if info.get("capacity"):
            caps = json.load(open(club_capacity.OUT, encoding="utf-8"))
            caps.setdefault(slug, {"capacity": info["capacity"], "source": f"en:{info['wiki']}"})
            json.dump(caps, open(club_capacity.OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{lg}/{slug}: şehir={info['city']} stat={info['stadium']} kapasite={info.get('capacity')} wiki={info.get('wiki')}", flush=True)
        time.sleep(1)
    json.dump(mp, open(MAP_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def raw_path(lg, slug, ext="txt"):
    return os.path.join(ROOT, "tools", "raw", lg, f"{slug}.{ext}")


def do_fetch(lg):
    src = LEAGUES[lg]
    os.makedirs(os.path.join(ROOT, "tools", "raw", lg), exist_ok=True)
    force = "--yeniden" in sys.argv
    for slug, t in load_map()[lg].items():
        rp = raw_path(lg, slug)
        if not force and os.path.exists(rp) and datetime.date.fromtimestamp(os.path.getmtime(rp)) == TODAY:
            continue
        pl = src.squad(t["key"], t["id"]) if isinstance(src, Isvicre) else src.squad(t["key"])
        lines, mins = [], {}
        for p in pl:
            if p["age"] is None:
                print(f"  yaşı yok, atlandı: {p['name']}")
                continue
            g = "" if p["pos"] == "G" else str(p["goals"] or 0)
            a = "" if p["pos"] == "G" or getattr(src, "no_assists", False) else str(p["assists"] or 0)
            lines.append("|".join([p["name"], str(p["num"] or ""), p["pos"], str(p["age"]), p["nat"], str(p["apps"]),
                                   str(p["sub"] or 0), g, a]))
            mins[p["name"]] = p["minutes"]
        open(rp, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        json.dump(mins, open(raw_path(lg, slug, "min.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        if hasattr(src, "hidden"):  # kaynakta bilgisi eksik olduğu için gösterilmeyen oyuncu sayısı
            open(raw_path(lg, slug, "gizli"), "w").write(str(src.hidden.get(t["key"], 0)))
        print(f"{lg}/{slug}: {len(lines)} oyuncu", flush=True)
    if UNKNOWN:
        print("bilinmeyen ülke:", sorted(UNKNOWN))


def do_apply(lg):
    from espn_fetch import DEFAULTS
    from update_squad import key, update
    for slug in load_map()[lg]:
        rp = raw_path(lg, slug)
        if not os.path.exists(rp):
            continue
        update(lg, slug, rp, *DEFAULTS.get(lg, (5.0, 4.5)))
        mins = {key(n): m for n, m in json.load(open(raw_path(lg, slug, "min.json"), encoding="utf-8")).items()}
        path = os.path.join(ROOT, "data", "clubs", lg, f"{slug}.json")
        c = json.load(open(path, encoding="utf-8"))
        for p in c["players"]:
            p["minutes"] = mins.get(key(p["name"]))
        # dakika bilinmeyen tek oyuncu varsa kulüpte süre payı maç sayısından hesaplansın (karışık ölçü olmasın)
        if any(p["minutes"] is None for p in c["players"]):
            for p in c["players"]:
                p["minutes"] = None
        c["source"] = LEAGUES[lg].source
        if os.path.exists(raw_path(lg, slug, "gizli")):
            c["hidden_players"] = int(open(raw_path(lg, slug, "gizli")).read() or 0)
        if getattr(LEAGUES[lg], "no_assists", False):
            c["no_assists"] = True
        json.dump(c, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def do_standings(lg):
    mp = load_map()[lg]
    inv = {t["key"]: t["name"] for t in mp.values()}
    names = {t["key"]: json.load(open(os.path.join(ROOT, "data", "clubs", lg, f"{s}.json"), encoding="utf-8"))["name"]
             for s, t in mp.items()}
    rows = []
    for r in LEAGUES[lg].standings():
        k = r.pop("key")
        rows.append({"team": names.get(k, inv.get(k, k)), **r})
    if len(rows) != len(mp):
        raise RuntimeError(f"{lg}: puan durumu {len(rows)} takım, kulüp dosyası {len(mp)}")
    week = max(r["o"] for r in rows)
    json.dump({"updated": TODAY.isoformat(), "week": week, "rows": rows},
              open(os.path.join(ROOT, "data", "standings", f"{lg}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{lg}: {len(rows)} takım, {week}. hafta")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cmd, lg = args[0], args[1]
    fn = {"init": do_init, "fetch": do_fetch, "apply": do_apply, "standings": do_standings}[cmd]
    for league in (LEAGUES if lg == "all" else [lg]):
        fn(league)
