"""Lig değiştiren oyuncunun değeri (30 Ara 2026, kullanıcı kararı).

Seviye kendi liginin ortalamasına göre verildiği için transferde değer yalnızca yeni ligin formülüyle hesaplanırsa
çöker ya da şişer (Richarlison Tottenham'dan Trabzonspor'a: €21 mn -> €2,1 mn). Bunun yerine:
- Çapa: transferden önceki değer.
- Karışım: transferden sonraki ilk değerlemede değer = %70 çapa + %30 yeni ligdeki formül değeri; sonraki her
  değerlemede yeni formülün payı 20 puan artar (%30, %50, %70, %90, %100).
- Sınır: bir değerlemede değer bir öncekine göre en fazla %25 değişir.
Formülün payı %100'e çıkıp sınır da devreye girmeyince oyuncu normal formüle döner (kayıt "bitti").
Kayıtlar data/transfer_carry.json'da: {"oyuncu@yeni-kulüp": {"capa", "from", "d", "n", "son", "son_d", "onceki"}}.
build.py "Transfer..." nedenli değerleme talebinde kaydı kendisi açar; elle yazılmaz.
"""
import json, os
from valuation import round_value

W0, STEP, CAP = .30, .20, .25
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "transfer_carry.json")
_raw = json.load(open(PATH, encoding="utf-8")) if os.path.exists(PATH) else {}
ENTRIES = {k: v for k, v in _raw.items() if not k.startswith("_")}


def save():
    out = {k: v for k, v in _raw.items() if k.startswith("_")}
    out.update(ENTRIES)
    json.dump(out, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def key(p):
    return f"{p['_key']}@{p['club']['slug']}"


def open_entry(p, anchor, old_club, today):
    """Lig değiştiren transfer: transferden önceki değer çapa olur (bir kez)."""
    k = key(p)
    if k not in ENTRIES:
        ENTRIES[k] = {"capa": anchor, "from": old_club, "d": today, "n": 0, "son": anchor}


def blend(p, today):
    """Formülün verdiği p["value"]'yu karışım ve sınırla düzeltir; değerleme günü başına bir adım sayılır."""
    e = ENTRIES.get(key(p))
    if not e or e.get("bitti"):
        return False
    if e.get("son_d") == today:  # aynı gün ikinci derleme: aynı adımı yeniden hesapla
        n, prev = e["n"], e["onceki"]
    else:
        n, prev = e["n"] + 1, e["son"]
    w = min(1.0, W0 + STEP * (n - 1))
    f = p["value"]
    target = (1 - w) * e["capa"] + w * f
    capped = min(max(target, prev * (1 - CAP)), prev * (1 + CAP))
    v = round_value(capped)
    e.update(n=n, onceki=prev, son=v, son_d=today, pay=round(w, 2))
    if w >= 1 and capped == target:
        e["bitti"] = True
    p["parts"] = dict(p["parts"])
    p["parts"]["Geldiği lig"] = round(v / f, 3) if f else 1.0
    p["value"] = v
    return True
