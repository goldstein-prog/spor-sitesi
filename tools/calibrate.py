"""Lig tabanı kalibrasyonu: gerçek bonservis bedellerine göre ülke katsayılarıyla lig tabanlarını ve dondurulmuş
değerleri ölçekler. Oyuncuların birbirine göre sırası değişmez; değer geçmişine gerekçesiyle yeni nokta eklenir.

Kullanım: python3 tools/calibrate.py            (FACTORS'u uygular; aynı gün iki kez çalıştırılmamalı)

Yöntem (1 Aralık 2026): 2026 yazında fiilen ödenmiş bonservis bedelleri (her üst ligde 4-7 transfer) ile bizdeki
değerin oranının ortancası alındı; hedef: değer = bedel / 1,15 (bonservis genelde piyasa değerinin biraz üstündedir).
Ölçeklenen değer €120 mn'yi aşarsa aşan kısmın %40'ı yansıtılır (yıldızlar gerçek dışı büyümesin).
Ülkenin alt ligleri de aynı katsayıyı alır. Transfermarkt değerleri kullanılmaz, sadece ödenen bedeller.
"""
import datetime, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from valuation import round_value  # noqa: E402

FACTORS = {"Türkiye": 1.35, "İngiltere": 2.68, "İspanya": 1.82, "İtalya": 1.97, "Almanya": 1.58, "Fransa": 2.17, "Portekiz": 2.28}
REASON = "Kalibrasyon: lig tabanı gerçek bonservis bedellerine göre güncellendi"
# Yumuşak tavan: ölçekleme en üstteki yıldızları gerçek dışı şişirmesin (€120 mn üstünün %40'ı yansır)
KNEE, SLOPE = 120.0, 0.4


def soft(x):
    return x if x <= KNEE else KNEE + (x - KNEE) * SLOPE


def main():
    today = datetime.date.today().isoformat()
    lp = os.path.join(ROOT, "data", "leagues.json")
    leagues = json.load(open(lp, encoding="utf-8"))
    factor, base_new = {}, {}
    for lg in leagues:
        f = FACTORS.get(lg["country"])
        if not f:
            continue
        factor[lg["id"]] = f
        lg["base"] = round(lg["base"] * f, 2)
        base_new[lg["id"]] = lg["base"]
    club_league = {}
    for lid in factor:
        d = os.path.join(ROOT, "data", "clubs", lid)
        for fn in os.listdir(d) if os.path.isdir(d) else []:
            club_league[fn[:-5]] = lid
    vp, hp = os.path.join(ROOT, "data", "values.json"), os.path.join(ROOT, "data", "value_history.json")
    snap, hist = json.load(open(vp, encoding="utf-8")), json.load(open(hp, encoding="utf-8"))
    done = skipped = 0
    for slug, s in snap["values"].items():
        h = hist.get(slug) or []
        lid = club_league.get(h[-1]["club"]) if h else None
        if not lid:
            skipped += 1
            continue
        f = factor[lid]
        s["v"] = round_value(soft(s["v"] * f))
        if "Lig tabanı" in s.get("parts", {}):
            s["parts"]["Lig tabanı"] = base_new[lid]
        s["d"], s["r"] = today, REASON
        pt = {"d": today, "v": s["v"], "club": h[-1]["club"], "r": REASON}
        if h[-1]["d"] == today:
            h[-1] = pt
        else:
            h.append(pt)
        done += 1
    snap["date"] = today
    json.dump(snap, open(vp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(hist, open(hp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(leagues, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{done} oyuncu ölçeklendi, {skipped} atlandı (geçmişi/ligi bulunamadı)")
    print({k: v for k, v in base_new.items()})


if __name__ == "__main__":
    main()
