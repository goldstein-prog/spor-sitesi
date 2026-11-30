"""TFF veri aracı: Türkiye alt ligleri (ESPN bu ligleri kapsamıyor).

Kaynak tff.org:
- puan cetveli ve maç listesi: Default.aspx?pageID=<lig sayfası>
- kulüp kadrosu: Default.aspx?pageId=28&kulupID=<id> (sezon + Profesyonel Takım formu gönderilir)
- maç raporu: Default.aspx?pageID=29&macId=<id> (ilk 11, yedekler, oyuna girenler, goller)
- oyuncu: Default.aspx?pageId=30&kisiId=<id> (doğum tarihi, uyruk)

Kullanım:
  python3 tools/tff_fetch.py fetch <lig>      maçları, kadroları ve oyuncuları çeker (önbellekli) -> tools/raw/<lig>/
  python3 tools/tff_fetch.py standings <lig>  puan durumu -> data/standings/<lig>.json

Hesaplanan alanlar: maç = ilk 11 + oyuna girme, yedek = oyuna girme, gol = kendi kalesine hariç.
TFF asist kaydetmez (asist boş). Mevki TFF'de yazmaz: ilk 11'deki sıradan (kaleci, defans, orta saha,
forvet sırasıyla yazılır), hiç ilk 11'e çıkmayanlarda yedek listesindeki sıradan tahmin edilir.
Sadece bu sezon en az bir maç kadrosuna (ilk 11 veya yedek) girmiş oyuncular alınır.
"""
import collections, concurrent.futures, datetime, html, json, os, re, subprocess, sys, time, urllib.parse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TFF = "https://www.tff.org/Default.aspx"
SEASON_VALUE = "26"  # TFF sezon kodu: 26 = 2026-2027
# lig id -> (TFF lig sayfası, maç raporundaki organizasyon adı parçası)
# lig id -> (TFF sayfası, organizasyon adı parçası, maç önbelleği klasörü: aynı sayfadaki gruplar paylaşır)
LEAGUES = {"tff-1-lig": ("142", "1. Lig", "tff-1-lig"),
           "tff-2-lig-beyaz": ("976&grupID=3541", "2. Lig", "tff-2-lig"),
           "tff-2-lig-kirmizi": ("976&grupID=3542", "2. Lig", "tff-2-lig"),
           "tff-3-lig-1": ("971&grupID=3543", "3. Lig", "tff-3-lig"),
           "tff-3-lig-2": ("971&grupID=3544", "3. Lig", "tff-3-lig"),
           "tff-3-lig-3": ("971&grupID=3545", "3. Lig", "tff-3-lig")}

MONTHS = {"Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6, "Temmuz": 7,
          "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12}
NAT = {"TC": "Türkiye", "POL": "Polonya", "ITA": "İtalya", "FRA": "Fransa", "GER": "Almanya", "ESP": "İspanya",
       "POR": "Portekiz", "BRA": "Brezilya", "ARG": "Arjantin", "NED": "Hollanda", "BEL": "Belçika", "SUI": "İsviçre",
       "AUT": "Avusturya", "SWE": "İsveç", "NOR": "Norveç", "DEN": "Danimarka", "FIN": "Finlandiya", "ISL": "İzlanda",
       "ENG": "İngiltere", "SCO": "İskoçya", "WAL": "Galler", "IRL": "İrlanda", "NIR": "Kuzey İrlanda",
       "CRO": "Hırvatistan", "SRB": "Sırbistan", "BIH": "Bosna-Hersek", "MNE": "Karadağ", "MKD": "Kuzey Makedonya",
       "ALB": "Arnavutluk", "KOS": "Kosova", "SVN": "Slovenya", "SVK": "Slovakya", "CZE": "Çekya", "HUN": "Macaristan",
       "ROU": "Romanya", "BUL": "Bulgaristan", "GRE": "Yunanistan", "CYP": "Kıbrıs", "UKR": "Ukrayna", "RUS": "Rusya",
       "BLR": "Belarus", "MDA": "Moldova", "GEO": "Gürcistan", "ARM": "Ermenistan", "AZE": "Azerbaycan",
       "KAZ": "Kazakistan", "UZB": "Özbekistan", "TKM": "Türkmenistan", "KGZ": "Kırgızistan", "LTU": "Litvanya",
       "LVA": "Letonya", "EST": "Estonya", "ISR": "İsrail", "SEN": "Senegal", "CIV": "Fildişi Sahili",
       "CMR": "Kamerun", "NGA": "Nijerya", "GHA": "Gana", "MLI": "Mali", "GUI": "Gine", "GNB": "Gine-Bissau",
       "BFA": "Burkina Faso", "TOG": "Togo", "BEN": "Benin", "NIG": "Nijer", "GAM": "Gambiya", "SLE": "Sierra Leone",
       "LBR": "Liberya", "CPV": "Yeşil Burun Adaları", "MAR": "Fas", "ALG": "Cezayir", "TUN": "Tunus", "EGY": "Mısır",
       "LBY": "Libya", "COD": "Kongo DC", "CGO": "Kongo", "GAB": "Gabon", "EQG": "Ekvator Ginesi", "ANG": "Angola",
       "ZAM": "Zambiya", "ZIM": "Zimbabve", "RSA": "Güney Afrika", "KEN": "Kenya", "TAN": "Tanzanya", "UGA": "Uganda",
       "MOZ": "Mozambik", "MAD": "Madagaskar", "COM": "Komorlar", "MTN": "Moritanya", "SUD": "Sudan", "CHA": "Çad",
       "CTA": "Orta Afrika Cumhuriyeti", "BDI": "Burundi", "RWA": "Ruanda", "ETH": "Etiyopya", "USA": "ABD",
       "CAN": "Kanada", "MEX": "Meksika", "COL": "Kolombiya", "URU": "Uruguay", "PAR": "Paraguay", "CHI": "Şili",
       "PER": "Peru", "ECU": "Ekvador", "VEN": "Venezuela", "BOL": "Bolivya", "CRC": "Kosta Rika", "HON": "Honduras",
       "PAN": "Panama", "JAM": "Jamaika", "HAI": "Haiti", "CUW": "Curaçao", "SUR": "Surinam", "TRI": "Trinidad ve Tobago",
       "DOM": "Dominik Cumhuriyeti", "JPN": "Japonya", "KOR": "Güney Kore", "CHN": "Çin", "AUS": "Avustralya",
       "IRN": "İran", "IRQ": "Irak", "SYR": "Suriye", "LIB": "Lübnan", "JOR": "Ürdün", "PLE": "Filistin",
       "KSA": "Suudi Arabistan", "QAT": "Katar", "UAE": "BAE", "IDN": "Endonezya", "PHI": "Filipinler",
       "LUX": "Lüksemburg", "MLT": "Malta", "AND": "Andorra", "FRO": "Faroe Adaları", "GLP": "Guadeloupe",
       "MTQ": "Martinik", "GUF": "Fransız Guyanası", "NZL": "Yeni Zelanda", "AFG": "Afganistan", "TJK": "Tacikistan",
       "KKTC": "KKTC", "GBR": "Birleşik Krallık", "MAK": "Kuzey Makedonya", "NGR": "Nijerya",
       "RKS": "Kosova", "ROM": "Romanya", "SLO": "Slovenya", "PRK": "Kore"}


def get(url, data=None, tries=4):
    cmd = ["curl", "-sL", "-m", "60", "--fail", "-A", "Mozilla/5.0"]
    if data is not None:
        cmd += ["-H", "Content-Type: application/x-www-form-urlencoded", "--data-binary", "@-"]
    for i in range(tries):
        r = subprocess.run(cmd + [url], input=data, capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout.decode("cp1254", errors="replace")
        time.sleep(3 * (i + 1))
    raise RuntimeError(f"alınamadı: {url}")


def text(x):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x))).strip()


def tr_title(name, turkish):
    """'ADEM GELDİ' -> 'Adem Geldi'. Yabancı adlarda TFF noktasız I'yı i için kullanır."""
    small = {"da", "de", "do", "dos", "das", "di", "del", "van", "von", "der", "den", "la", "le", "el", "bin", "ben"}
    out = []
    for w in name.split():
        w = w.replace("İ", "i").replace("I", "ı" if turkish else "i").lower()
        parts = []
        for p in w.split("-"):
            if p in small and out:
                parts.append(p)
            else:
                first = p[:1].replace("i", "İ").replace("ı", "I").upper() if turkish else p[:1].upper()
                parts.append(first + p[1:])
        out.append("-".join(parts))
    return " ".join(out)


def raw_dir(league):
    d = os.path.join(ROOT, "tools", "raw", league)
    os.makedirs(d, exist_ok=True)
    return d


def cache(league, name, default):
    p = os.path.join(raw_dir(league), name)
    return (json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default), p


def league_page(league):
    return get(f"{TFF}?pageID={LEAGUES[league][0]}")


def parse_table(s):
    rows = []
    for m in re.finditer(r"<tr[^>]*>(.*?)</tr>", s, re.S):
        k = re.findall(r"kulupI[dD]=(\d+)", m.group(1))
        cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", m.group(1), re.S)]
        if k and len(cells) >= 9 and re.match(r"^\d+\.", cells[0]):
            rank, name = cells[0].split(".", 1)
            rows.append({"kulup": k[0], "rank": int(rank), "tff": name.strip(), "o": int(cells[1]),
                         "av": int(cells[7]), "p": int(cells[8])})
    seen, out = set(), []
    for r in rows:
        if r["kulup"] not in seen:
            seen.add(r["kulup"])
            out.append(r)
    return out


def parse_match(s):
    pre = "ctl00_MPane_m_29_194_ctnr_m_29_194_"
    org = re.search(pre + r'MacBilgiDisplay1_dtMacBilgisi_lblOrganizasyonAdi">([^<]*)<', s)
    kul = [re.search(pre + rf'MacBilgiDisplay1_dtMacBilgisi_lnkTakim{i}" href="[^"]*kulupId=(\d+)', s) for i in (1, 2)]
    score = [re.search(pre + rf'MacBilgiDisplay1_dtMacBilgisi_lblTakim{i}Skor">([^<]*)<', s) for i in (1, 2)]
    stad = re.search(pre + r'MacBilgiDisplay1_dtMacBilgisi_lnkStad"[^>]*>([^<]*)<', s)
    m = {"org": text(org.group(1)) if org else "", "stadium": text(stad.group(1)).split(" - ")[0] if stad else "", "teams": [], "played": bool(score[0] and score[0].group(1).strip())}
    for i in (1, 2):
        t = {"kulup": kul[i - 1].group(1) if kul[i - 1] else None, "xi": [], "bench": [], "on": [], "goals": []}
        g = pre + f"grdTakim{i}_"
        for part, key in (("rptKadrolar", "xi"), ("rptYedekler", "bench")):
            for no, kid, name in re.findall(g + part + r'_ctl\d+_formaNo">([^<]*)</span>\s*<a id="[^"]*" href="[^"]*kisiId=(\d+)">([^<]*)</a>', s):
                t[key].append([kid, html.unescape(name).strip(), no.strip().rstrip(".")])
        t["on"] = re.findall(g + r'rptGirenler_ctl\d+_lblGiren" href="[^"]*kisiId=(\d+)"', s)
        for kid, lbl in re.findall(g + r'rptGoller_ctl\d+_lblGol" href="[^"]*kisiId=(\d+)">([^<]*)<', s):
            if "(K)" not in lbl:
                t["goals"].append(kid)
        m["teams"].append(t)
    return m


def squad(kulup):
    url = f"{TFF}?pageId=28&kulupID={kulup}"
    s = get(url)
    form = s[s.find("<form"):]
    data = {}
    for x in re.findall(r"<input[^>]*>", form):
        n = re.search(r'name="([^"]+)"', x)
        t = re.search(r'type="([^"]+)"', x)
        if not n or (t and t.group(1) in ("submit", "image", "checkbox", "radio")):
            continue
        v = re.search(r'value="([^"]*)"', x)
        data[n.group(1)] = html.unescape(v.group(1)) if v else ""
    p = "ctl00$MPane$m_28_196_ctnr$m_28_196$"
    data.update({p + "btnAra": "Ara", p + "SezonSelector1$combo_value": SEASON_VALUE, p + "cmbTakimlar_value": "P",
                 "__EVENTTARGET": "", "__EVENTARGUMENT": ""})
    s = get(url, urllib.parse.urlencode(data, encoding="cp1254").encode())
    return {k: html.unescape(n).strip() for k, n in re.findall(r'grdKadro_ctl01_ctl\d+_lnkOyuncu" href="[^"]*kisiId=(\d+)"[^>]*>([^<]*)<', s)}


def person(kid):
    s = get(f"{TFF}?pageId=30&kisiId={kid}")
    pre = "OyuncuDisplay1_oyuncuBilgileri_"
    dob = re.search(pre + r'Label2">([^<]*)<', s)
    nat = re.search(pre + r'Label3">([^<]*)<', s)
    d = None
    if dob:
        x = dob.group(1).split()
        if len(x) == 3 and x[1] in MONTHS:
            d = f"{int(x[2]):04d}-{MONTHS[x[1]]:02d}-{int(x[0]):02d}"
    return {"dob": d, "nat": nat.group(1).strip() if nat else ""}


def age(dob, today=None):
    if not dob:
        return None
    today = today or datetime.date.today()
    y, m, d = map(int, dob.split("-"))
    return today.year - y - ((today.month, today.day) < (m, d))


def do_fetch(league):
    page = league_page(league)
    table = parse_table(page)
    ids = sorted(set(re.findall(r"pageI[dD]=29&(?:amp;)?mac[Ii][dD]=(\d+)", page)), key=int)
    matches, mp = cache(LEAGUES[league][2], "matches.json", {})
    today = datetime.date.today().isoformat()
    checked = matches.pop("_bugun_oynanmamis", {})  # bugün kontrol edilip oynanmamış çıkan maçlar
    if checked.get("tarih") != today:
        checked = {"tarih": today, "ids": []}
    todo = [mid for mid in ids if mid not in matches and mid not in checked["ids"]]
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        for i, (mid, m) in enumerate(zip(todo, ex.map(lambda x: parse_match(get(f"{TFF}?pageID=29&macId={x}")), todo))):
            if m["played"] and m["teams"][0]["xi"]:
                matches[mid] = m
            else:
                checked["ids"].append(mid)
            if i % 25 == 0:
                json.dump(matches, open(mp, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({**matches, "_bugun_oynanmamis": checked}, open(mp, "w", encoding="utf-8"), ensure_ascii=False)
    mine = {r["kulup"] for r in table}
    matches = {k: v for k, v in matches.items() if LEAGUES[league][1] in v["org"] and v["teams"][0]["kulup"] in mine}
    print(f"{league}: {len(matches)} oynanmış maç")

    clubs = {}
    for r in table:
        clubs[r["kulup"]] = squad(r["kulup"])
    json.dump({"table": table, "squads": clubs}, open(os.path.join(raw_dir(league), "squads.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    build_raw(league, table, clubs, matches)


def build_raw(league, table, clubs, matches):
    # oyuncu istatistikleri (kulübe göre: devre arası transferinde iki kulüpte ayrı sayılır)
    st = collections.defaultdict(lambda: {"apps": 0, "sub": 0, "goals": 0, "slots": [], "bench": [], "nos": collections.Counter(), "name": ""})
    for m in matches.values():
        for t in m["teams"]:
            on = set(t["on"])
            for i, (kid, name, no) in enumerate(t["xi"]):
                p = st[(t["kulup"], kid)]
                p["apps"] += 1
                p["slots"].append(i)
                p["nos"][no] += 1
                p["name"] = name
            for i, (kid, name, no) in enumerate(t["bench"]):
                p = st[(t["kulup"], kid)]
                p["bench"].append(i / max(1, len(t["bench"]) - 1))
                p["nos"][no] += 1
                p["name"] = name
                if kid in on:
                    p["apps"] += 1
                    p["sub"] += 1
            for kid in t["goals"]:
                st[(t["kulup"], kid)]["goals"] += 1

    people, pp = cache(league, "players.json", {})
    todo = sorted({kid for (_, kid) in st if kid not in people})
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        for i, (kid, info) in enumerate(zip(todo, ex.map(person, todo))):
            people[kid] = info
            if i % 25 == 0:
                json.dump(people, open(pp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(people, open(pp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)

    for r in table:
        lines = []
        sq = set(clubs.get(r["kulup"], {}))
        used = {kid for (k, kid) in st if k == r["kulup"]}
        if not used or len(sq & used) < .6 * len(used):
            # TFF kadro listesi eksik geliyor: kulübün son 6 maçının kadrosundakiler güncel kadro sayılır
            mine = sorted((int(mid), t) for mid, m in matches.items() for t in m["teams"] if t["kulup"] == r["kulup"])
            sq = {x[0] for _, t in mine[-6:] for x in t["xi"] + t["bench"]}
        for (kulup, kid), p in st.items():
            if kulup != r["kulup"] or kid not in sq:
                continue  # kulüpten ayrılmış oyuncu (güncel kadroda yok)
            info = people.get(kid, {})
            a = age(info.get("dob"))
            if a is None:
                continue
            turk = info.get("nat") in ("TC", "KKTC")
            lines.append("|".join([tr_title(p["name"], turk), p["nos"].most_common(1)[0][0], position(p), str(a),
                                   NAT.get(info.get("nat"), info.get("nat") or ""), str(p["apps"]), str(p["sub"]),
                                   str(p["goals"]), "", kid]))
        order = {"G": 0, "D": 1, "M": 2, "F": 3}
        lines.sort(key=lambda l: (order[l.split("|")[2]], -int(l.split("|")[5])))
        open(os.path.join(raw_dir(league), f"kulup-{r['kulup']}.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"{league}/{r['kulup']} {r['tff']}: {len(lines)} oyuncu")
    unknown = sorted({v["nat"] for v in people.values() if v.get("nat") and v["nat"] not in NAT})
    if unknown:
        print("bilinmeyen uyruk kodları:", unknown)


ESPN_SEARCH = "https://site.web.api.espn.com/apis/search/v2?limit=5&type=player&query="
ESPN_ATHLETE = "https://site.web.api.espn.com/apis/common/v3/sports/soccer/athletes/"


def espn_json(url):
    r = subprocess.run(["curl", "-sL", "-m", "30", "--fail", url], capture_output=True)
    try:
        return json.loads(r.stdout) if r.returncode == 0 else {}
    except ValueError:
        return {}


def espn_match(name, dob):
    """TFF adı + doğum tarihi -> ESPN kaydı (sadece doğum tarihi birebir tutarsa)."""
    w = name.split()
    tries = [name] + ([f"{w[0]} {w[-1]}"] if len(w) > 2 else []) + ([" ".join(w[:2])] if len(w) > 2 else [])
    seen = set()
    for q in tries:
        j = espn_json(ESPN_SEARCH + urllib.parse.quote(q))
        for r in j.get("results", []):
            if r.get("type") != "player":
                continue
            for c in r.get("contents", []):
                aid = c.get("uid", "").split("a:")[-1]
                if not aid or aid in seen:
                    continue
                seen.add(aid)
                a = espn_json(ESPN_ATHLETE + aid).get("athlete", {})
                d = (a.get("displayDOB") or "").split("/")
                if len(d) == 3 and f"{int(d[2]):04d}-{int(d[1]):02d}-{int(d[0]):02d}" == dob:
                    return {"id": aid, "name": a.get("displayName"), "pos": (a.get("position") or {}).get("abbreviation", ""),
                            "nat": a.get("citizenship", "")}
    return None


def do_espn(league):
    """Saha oyuncularının mevki ve uyruğunu ESPN'den doğum tarihi eşleşmesiyle doğrular -> espn.json"""
    people = json.load(open(os.path.join(raw_dir(league), "players.json"), encoding="utf-8"))
    names = {}
    for f in os.listdir(raw_dir(league)):
        if f.startswith("kulup-"):
            for l in open(os.path.join(raw_dir(league), f), encoding="utf-8"):
                x = l.rstrip("\n").split("|")
                if len(x) >= 10:
                    names[x[9]] = x[0]
    found, fp = cache(league, "espn.json", {})
    todo = [k for k in names if k not in found and people.get(k, {}).get("dob")]
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        for i, (k, r) in enumerate(zip(todo, ex.map(lambda k: espn_match(names[k], people[k]["dob"]), todo))):
            found[k] = r
            if i % 25 == 0:
                json.dump(found, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(found, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"{league}: ESPN eşleşmesi {sum(1 for v in found.values() if v)}/{len(found)}")


def position(p):
    if p["slots"]:
        if p["slots"].count(0) * 2 >= len(p["slots"]):
            return "G"
        avg = sum(p["slots"]) / len(p["slots"])
        return "D" if avg < 5 else "M" if avg < 7.6 else "F"
    if p["bench"] and min(p["bench"]) == 0 and p["bench"].count(0) * 2 >= len(p["bench"]):
        return "G"
    avg = sum(p["bench"]) / len(p["bench"]) if p["bench"] else .5
    return "D" if avg < .4 else "M" if avg < .7 else "F"


def do_standings(league, names):
    table = parse_table(league_page(league))
    week = collections.Counter(r["o"] for r in table).most_common(1)[0][0]
    rows = [{"team": names.get(r["kulup"], r["tff"]), "o": r["o"], "av": r["av"], "p": r["p"]} for r in table]
    path = os.path.join(ROOT, "data", "standings", f"{league}.json")
    json.dump({"updated": datetime.date.today().isoformat(), "week": week, "rows": rows},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{league}: {len(rows)} takım, {week}. hafta")


if __name__ == "__main__":
    cmd, lg = sys.argv[1], sys.argv[2]
    if cmd == "fetch":
        do_fetch(lg)
    elif cmd == "espn":
        do_espn(lg)
    elif cmd == "raw":  # önbellekten ham dosyaları yeniden üretir (indirme yok, oyuncu sayfaları hariç)
        sq = json.load(open(os.path.join(raw_dir(lg), "squads.json"), encoding="utf-8"))
        m = json.load(open(os.path.join(raw_dir(LEAGUES[lg][2]), "matches.json"), encoding="utf-8"))
        mine = {r["kulup"] for r in sq["table"]}
        m = {k: v for k, v in m.items() if not k.startswith("_") and LEAGUES[lg][1] in v["org"] and v["teams"][0]["kulup"] in mine}
        build_raw(lg, sq["table"], sq["squads"], m)
    elif cmd == "standings":
        sys.path.insert(0, os.path.dirname(__file__))
        import importlib
        mod = importlib.import_module("tff_1_lig" if lg == "tff-1-lig" else "tff_2_lig" if lg.startswith("tff-2") else "tff_3_lig")
        meta = getattr(mod, "META", None) or getattr(mod, "GROUPS")[lg]
        do_standings(lg, {k: v[1] for k, v in meta.items()})
