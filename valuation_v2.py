"""Kramponomi değer formülü v2 (2 Aralık 2026'dan beri sitede kullanılan formül; build.py bunu kullanır).

Değer = Lig tabanı x Oyuncu kalitesi x Rol x Piyasa
- Oyuncu kalitesi = seviye x yaş x mevki x performans x milli oyuncu
- Rol = oynama süresi (kulübündeki en çok oynayana göre pay)
- Piyasa = kulüp gücü ^ (0,6 + 0,4 x süre payı): kulüp primi düzenli oynayana tam, yedeğe/gence kısmen uygulanır
  (v1'de kulüp gücü kadronun herkesine tam uygulanıyordu; hiç oynamayan genç bir Galatasaray oyuncusu da x8 alıyordu).
Her parametre tools/fit.py ile ödenmiş bedellere karşı test edilir (2 Aralık 2026: 231 bedel).
"""
import json, os
import valuation as v1

# Bedel kanıtı (tools/level_check.py): oyuncu bedelini ödeyen kulüpteyse, bedelin ima ettiği seviye.
# Orta kural (2 Ara 2026, kullanıcı onayı): 25 yaş ve üstü %50, daha genç %25 ağırlıkla editör seviyesiyle harmanlanır.
_EP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "level_evidence.json")
EVID = json.load(open(_EP, encoding="utf-8")) if os.path.exists(_EP) else {}


def level(p, club):
    e = EVID.get(f"{p.get('_key', '')}@{club.get('slug', '')}")
    if not e:
        return p["class"]
    wgt = .5 if p["age"] >= 25 else .25
    return round((p["class"] * (1 - wgt) + e["kanit"] * wgt) * 2) / 2

# Geldiği lig (25 Ara 2026): seviye kendi liginin ortalamasına göredir (5 = ligin ortalama oyuncusu), bu yüzden lig değiştiren
# oyuncunun eski seviyesi yeni ligin tabanıyla çarpılınca değer çöker ya da şişer (Richarlison €21 mn -> €2,1 mn).
# Ödenen bedellerde fiyat lig değişiminde birden kopmuyor: 20 ardışık ligler arası bedel + Richarlison'un bedeli,
# yeni fiyat = eski fiyat x (yeni lig/kulüp çarpanı / eski)^0,40 ile en iyi açıklanıyor (tools/transfer_carry.py).
# data/transfer_carry.json: {"oyuncu@yeni-kulüp": {"oran": eski çarpan / yeni çarpan, "from": eski kulüp, "d": tarih}}
_CP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "transfer_carry.json")
CARRY = {k: x for k, x in (json.load(open(_CP, encoding="utf-8")) if os.path.exists(_CP) else {}).items() if not k.startswith("_")}


def market_factor(parts):
    """Lig tabanı x kulüp gücü (rol ağırlıklı) x varsa önceki geçişin çarpanı: değerin lige ve kulübe bağlı kısmı."""
    return parts["Lig tabanı"] * parts.get("Kulüp gücü", 1.0) * parts.get("Geldiği lig", 1.0)


P = {
    "perf_slope": .30, "perf_lo": .80, "perf_hi": 1.30,   # v1: .45, .80, 1.60 (yıldızlarda aşırı katlanma)
    "role_a": .60, "role_b": .40,                         # kulüp gücü üssü ağırlığı = a + b x süre payı
    "class_k": 1.43, "intl": 1.11,
    "time_lo": .60, "time_span": .60,                     # süre çarpanı = lo + span x pay (v1: .60 + .60)
    "carry_gamma": .40,                                   # lig değişiminde fiyatın yeni lig çarpanına uyum payı (1 = eski kural)
}


def perf_f(p, club=None):
    if club and club.get("apps_scope") == "all":
        return 1.0
    exp = v1.EXPECTED_GA[p["pos"]]
    if club and club.get("no_assists"):
        exp *= .7
    if not exp or p.get("goals") is None or not p["apps"] or p["apps"] < 3:
        return 1.0
    ratio = (((p["goals"] or 0) + .7 * (p.get("assists") or 0)) / p["apps"]) / exp
    s, lo, hi = P["perf_slope"], P["perf_lo"], P["perf_hi"]
    if p["pos"] == "DF":  # defansta gol az: etki yarıya
        s, lo, hi = s / 2, (1 + lo) / 2, (1 + hi) / 2
    return max(lo, min(hi, 1 + s * (ratio - 1)))


def value(p, club, base):
    _, share = v1.time_f(p, club)
    t = P["time_lo"] + P["time_span"] * share
    parts = {
        "Lig tabanı": base,
        "Yaş": v1.age_f(p["age"]),
        "Mevki": v1.POS[p["pos"]],
        "Oynama süresi": t,
        "Performans": perf_f(p, club),
        "Seviye": P["class_k"] ** (level(p, club) - 5),
    }
    if p.get("intl"):
        parts["Milli oyuncu"] = P["intl"]
    st = club.get("strength") or 1.0
    if st != 1.0:
        parts["Kulüp gücü"] = round(st ** (P["role_a"] + P["role_b"] * share), 3)
    cr = CARRY.get(f"{p.get('_key', '')}@{club.get('slug', '')}")
    if cr and cr.get("oran"):
        parts["Geldiği lig"] = round(cr["oran"] ** (1 - P["carry_gamma"]), 3)
    v = 1.0
    for x in parts.values():
        v *= x
    if v > v1.SOFT_KNEE:
        v = v1.SOFT_KNEE + (v - v1.SOFT_KNEE) * v1.SOFT_SLOPE
    return v1.round_value(v), parts, share
