"""Kramponomi oyuncu değer formülü — v1 parçaları. 2 Aralık 2026'dan beri site valuation_v2.py'yi kullanır;
buradaki yaş, mevki, süre, yuvarlama ve biçim fonksiyonları v2 tarafından da kullanılır.

Değer (milyon €) = LİG_TABANI x yaş x mevki x süre x performans x seviye

- yaş: zirve 24-28; gençlerde gelişim primi, 29 sonrası düşüş
- mevki: forvet > orta saha > defans > kaleci
- süre: kulübündeki en çok oynayan oyuncuya göre oynama payı
- performans: maç başı gol katkısının mevkinin beklentisine oranı (veri yoksa nötr)
- kulüp gücü: kulübün resmî ekonomik büyüklüğü (Süper Lig: TFF harcama limiti) / lig ortancası, üssü 0,92; veri yoksa 1
- milli oyuncu: bu sezon A milli takımda oynadıysa x1,11 (kaynak ESPN; TFF alt liglerinde veri yok)
- seviye (class, 1-10): oyuncunun kalitesi, geçmişi, milli takım ve itibar.
  Editör (Claude) tarafından belirlenir ve haberlerle güncellenir. 5 = ortalama Süper Lig oyuncusu. Her +1 seviye x1,39.

Kalibrasyon (1 Aralık 2026): seviye çarpanı (1,39) ve üst lig tabanları, 2026 yazında fiilen ödenmiş 35 bonservis
bedeline en küçük kareler yöntemiyle uydurulmuştur (hedef: değer = bedel / 1,15). Ayrıntı: tools/calibrate.py.
Kalibrasyon (2 Aralık 2026): 231 ödenmiş bedel (data/fees_2026.json + çapalar; tools/fit.py). Lig içi eğim ~1,0 (sıralama
doğru); düzeltmeler: lig tabanları (büzülmeli), milli oyuncu x1,11, yaş ve mevki. Birini dışarıda bırakmalı doğrulamada
RMS 0,629 -> 0,566. Kulüp gücü üssü 0..1,1 arası denendi; en iyisi 0,92 (değişmedi).
"""


_AGE0 = {16: .55, 17: .65, 18: .75, 19: .9, 20: 1.0, 21: 1.08, 22: 1.12, 23: 1.12, 24: 1.1, 25: 1.08, 26: 1.05,
         27: 1.0, 28: .94, 29: .85, 30: .74, 31: .62, 32: .5, 33: .4, 34: .32, 35: .25, 36: .2}
# 2 Ara 2026 kalibrasyonu (231 ödenmiş bedel, sırt regresyonu, dışarıda bırakmalı doğrulama): 20 yaş ve altı x1,14,
# 21-29 x0,97, 33+ x1,07; mevki: orta saha yukarı, defans aşağı. Ayrıntı: tools/fit.py, tools/calibrate.py.
AGE = {a: round(v * (1.14 if a <= 20 else .97 if a <= 29 else 1.0 if a <= 32 else 1.07), 3) for a, v in _AGE0.items()}
POS = {"FV": 1.27, "OS": 1.25, "DF": .88, "KL": .76}
INTL = 1.11  # bu sezon A milli takımda oynamış oyuncu (ESPN; data/intl.json): aynı lig içinde bedeller ~%11 yüksek
EXPECTED_GA = {"FV": .55, "OS": .3, "DF": .08, "KL": 0}
POS_NAME = {"KL": "Kaleci", "DF": "Defans", "OS": "Orta saha", "FV": "Forvet"}


def age_f(age):
    return AGE.get(max(16, min(36, age)), .2)


def time_f(p, club):
    pl = club["players"]
    if p.get("minutes") is not None:
        mx = max((x.get("minutes") or 0) for x in pl) or 1
        share = p["minutes"] / mx
    elif p.get("apps") is None:
        share = .35  # maç sayısı doğrulanamadı: temkinli varsayım
    else:
        mx = max(x["apps"] or 0 for x in pl) or 1
        sub = p.get("sub") or 0
        share = ((p["apps"] or 0) - .5 * sub) / mx
    share = max(0, min(1, share))
    return .6 + .6 * share, share


def perf_f(p, club=None):
    if club and club.get("apps_scope") == "all":
        return 1.0  # maç sayısı tüm turnuvalar, gol sadece lig: karşılaştırma adil olmaz
    exp = EXPECTED_GA[p["pos"]]
    if club and club.get("no_assists"):
        exp *= .7  # kaynak asist kaydetmiyor (TFF): beklenti sadece gole göre
    if not exp or p.get("goals") is None or not p["apps"]:
        return 1.0
    ga = (p["goals"] or 0) + .7 * (p.get("assists") or 0)
    if p["apps"] < 3:
        return 1.0
    ratio = (ga / p["apps"]) / exp
    if p["pos"] == "DF":  # defansta gol az: 1-2 gol oranı çok oynatır; etkisi yarıya, üst sınır x1,3 (1 Ara 2026)
        return max(.9, min(1.3, 1 + .225 * (ratio - 1)))
    return max(.8, min(1.6, 1 + .45 * (ratio - 1)))


def class_f(c):
    return 1.39 ** (c - 5)


def value(p, club, base):
    t, share = time_f(p, club)
    parts = {
        "Lig tabanı": base,
        "Yaş": age_f(p["age"]),
        "Mevki": POS[p["pos"]],
        "Oynama süresi": t,
        "Performans": perf_f(p, club),
        "Seviye": class_f(p["class"]),
    }
    if p.get("intl"):
        parts["Milli oyuncu"] = INTL
    if club.get("strength") and club["strength"] != 1.0:
        parts["Kulüp gücü"] = club["strength"]
    v = 1.0
    for x in parts.values():
        v *= x
    if v > SOFT_KNEE:
        v = SOFT_KNEE + (v - SOFT_KNEE) * SOFT_SLOPE
    return round_value(v), parts, share


SOFT_KNEE, SOFT_SLOPE = 150.0, 0.5  # €150 mn üstünün yarısı yansır (en üst yıldızlar gerçek dışı büyümesin)


def round_value(v):
    if v >= 20: step = 1.0
    elif v >= 5: step = .5
    elif v >= 1: step = .1
    elif v >= .1: step = .05
    else: step = .025  # alt ligler
    return max(.025, round(round(v / step) * step, 3))


def fmt(v):
    if v >= 1000:
        return f"€{v/1000:.2f} mlr".replace(".", ",")
    if v >= 1:
        s = f"{v:.1f}".replace(".", ",").replace(",0", "")
        return f"€{s} mn"
    return f"€{int(round(v * 1000))} bin"
