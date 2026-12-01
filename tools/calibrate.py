"""Formül kalibrasyonu: seviye çarpanı ve üst lig tabanlarını, fiilen ödenmiş bonservis bedellerine uydurur.

Kullanım: python3 tools/calibrate.py [değerler.json]   (öneri yazdırır; hiçbir dosyayı değiştirmez)
Varsayılan girdi: data/values.json. Önerileri valuation.class_f (seviye çarpanı) ve data/leagues.json'a (base) elle
uygulayıp `python3 build.py --revalue` çalıştırın; transfer dönemi öncesi toplu güncellemeden ayrı yapılmamalı.

Model: değer = taban(lig) x [yaş x mevki x süre x performans] x k^(seviye-5)
log(bedel / P) - log(diğer çarpanlar) = log taban(lig) + (seviye-5) x log k  -> en küçük kareler (lig sabit etkili)
P: bonservis primi (bedel ile piyasa değeri arasındaki fark): 1,15; Premier Lig'de iç pazar primi nedeniyle 1,5.
Alt ligler (bedel verisi yok): taban_yeni = taban_eski x (üst lig taban oranı) x (k_eski/k_yeni)^(tipik seviye-5),
yani varsayılan seviyedeki oyuncu üst ligin tipik oyuncusuyla aynı oranda değişir. TFF ligleri ayrıca x0,7.

1 Aralık 2026 kalibrasyonu: 2026 yazında ödenen 35 bedel (aşağıdaki BEDELLER; kaynaklar commit mesajında ve PR #4'te)
-> k = 1,39 (eski 1,75); tabanlar: Premier Lig 25,3 · La Liga 18,2 · Serie A 15,3 · Bundesliga 14,8 · Ligue 1 14,7 ·
Liga Portugal 10,1. Transfermarkt değerleri kullanılmaz, sadece ödenen bedeller.

Süper Lig kulüp gücü (1 Aralık 2026): 2026-27 Süper Lig transferlerinden (Vikipedi derlemesi, çoğu kulüp açıklamalarına
dayalı) 47 bonservis; k = 1,39 sabitken log(bedel/1,15) - log(diğer) - (seviye-5)log k = log taban + γ log(limit/ortanca)
-> taban 0,91, γ 0,92 (ortanca log hata 0,57). Limitler ve üs: data/club_strength.json.

2 Aralık 2026 kalibrasyonu: bu araç yerine tools/fit.py kullanıldı (231 bedel: tools/fees.py ile Vikipedi transfer
listeleri + BEDELLER + ek çapalar). Hata = log(bedel/1,15) - log(model). Sonuçlar valuation.py başındaki notta.
"""
import glob, json, math, os, re, sys, unicodedata
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from update_squad import key  # noqa: E402

GBP = 1.16
PREMIUM = {"premier-lig": 1.5}
# (oyuncu, ödenen bedel milyon €) - 2026 yaz transfer dönemi
BEDELLER = [("Mason Greenwood", 39), ("Rafael Leão", 38), ("Aleksey Batrakov", 25), ("Leandro Trossard", 18), ("Victor Osimhen", 75),
            ("Enzo Fernández", 125 * GBP), ("Bradley Barcola", 123 * GBP), ("Morgan Rogers", 117 * GBP), ("Elliot Anderson", 116 * GBP),
            ("Sandro Tonali", 100 * GBP), ("Rodrigo Zalazar", 30), ("Issa Doumbia", 20.5), ("Jakub Kaminski", 17),
            ("Ismael Saibari", 50), ("Nathaniel Brown", 50), ("Konstantinos Karetsas", 30), ("Guéla Doué", 28), ("Moussa Diaby", 30),
            ("Gonçalo Ramos", 70), ("Diego Moreira", 50), ("Rasmus Højlund", 44), ("Kerim Alajbegovic", 32), ("Djed Spence", 30),
            ("Curtis Jones", 30), ("Mario Gila", 30), ("Yan Diomande", 125), ("Anthony Gordon", 75), ("Marc Cucurella", 57),
            ("Morten Hjulmand", 42), ("Carlos Espí", 25), ("Karim Adeyemi", 22), ("Ferran Torres", 48.5), ("Maghnes Akliouche", 50),
            ("Matthis Abline", 25), ("Mika Godts", 45)]


def slug(s):
    s = unicodedata.normalize("NFKD", s.replace("ı", "i").replace("İ", "I")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def main(path):
    vals = json.load(open(path, encoding="utf-8"))["values"]
    k_old = 1.39
    sys.path.insert(0, ROOT)
    import club_strength
    stren = {}
    for lg in ("premier-lig", "la-liga", "serie-a", "bundesliga", "ligue-1", "liga-portugal", "super-lig"):
        d = os.path.join(ROOT, "data", "clubs", lg)
        cl = [json.load(open(os.path.join(d, f), encoding="utf-8")) for f in os.listdir(d)]
        stren.update(club_strength.strengths(lg, [c for c in cl if c["players"]]))
    club_of = {}
    idx = {}
    for f in glob.glob(os.path.join(ROOT, "data", "clubs", "*", "*.json")):
        lg = f.split(os.sep)[-2]
        if lg.endswith("-2") or lg.startswith("tff") or lg in ("championship", "laliga-2", "serie-b", "ligue-2"):
            continue
        c = json.load(open(f, encoding="utf-8"))
        for p in c["players"]:
            idx.setdefault(key(p["name"]), (p["name"], lg))
            club_of.setdefault(key(p["name"]), c["slug"])
    rows = []
    for n, fee in BEDELLER:
        h = idx.get(key(n))
        s = vals.get(slug(h[0])) if h else None
        if not s:
            print("bulunamadı:", n)
            continue
        other = 1.0
        for kk, vv in s["parts"].items():
            if kk not in ("Lig tabanı", "Seviye", "Kulüp gücü"):
                other *= vv
        other *= stren.get(club_of.get(key(n)), 1.0)
        lvl = math.log(s["parts"]["Seviye"]) / math.log(k_old) + 5
        rows.append((h[1], lvl, math.log(fee / PREMIUM.get(h[1], 1.15)) - math.log(other)))
    leagues = sorted({r[0] for r in rows})
    X = [[1.0 if r[0] == l else 0.0 for l in leagues] + [r[1] - 5] for r in rows]
    Y = [r[2] for r in rows]
    m = len(X[0])
    M = [[sum(X[r][i] * X[r][j] for r in range(len(X))) for j in range(m)] + [sum(X[r][i] * Y[r] for r in range(len(X)))] for i in range(m)]
    for i in range(m):
        p = max(range(i, m), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        for r in range(m):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [a - f * b for a, b in zip(M[r], M[i])]
    sol = [M[i][m] / M[i][i] for i in range(m)]
    print(f"{len(rows)} bedel · seviye çarpanı k = {math.exp(sol[-1]):.3f}")
    for i, l in enumerate(leagues):
        print(f"  {l}: taban {math.exp(sol[i]):.2f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "values.json"))
