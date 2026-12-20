"""Süper Lig maç hakemleri (TFF) -> data/matches/hakemler.json

Kaynak tff.org:
- fikstür: Default.aspx?pageID=198 (her maçın TFF maç kimliği ve ev/deplasman kulüp kimliği)
- maç raporu: Default.aspx?pageID=29&macId=<id> (hakem, yardımcılar, dördüncü hakem, VAR, AVAR)

ESPN maçıyla eşleştirme: aynı sezonda ev sahibi + deplasman çifti tektir.
Sadece data/matches/super-lig.json'daki (son ve sıradaki günler) maçlara bakılır.
Oynanmış maçın hakemleri bir kez alınır ve değişmez; oynanmamışlarınki her çalıştırmada yenilenir
(TFF atamayı maçtan birkaç gün önce açıklar).

Kullanım: python3 tools/tff_hakem.py
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(__file__))
from tff_fetch import TFF, get  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "data", "matches", "hakemler.json")
# TFF kulüp kimliği -> sitedeki kulüp
KULUP = {"132": "kocaelispor", "3199": "corum-fk", "3590": "besiktas", "3592": "fenerbahce", "3596": "trabzonspor",
         "3597": "samsunspor", "3600": "konyaspor", "3604": "galatasaray", "3606": "genclerbirligi", "3610": "eyupspor",
         "3631": "caykur-rizespor", "3665": "basaksehir", "3672": "gaziantep-fk", "3678": "amed-sportif-faaliyetler",
         "3688": "goztepe", "39": "kasimpasa", "4123": "erzurumspor-fk", "51": "alanyaspor"}
ROLES = {"Hakem": "hakem", "1. Yardımcı Hakem": "y1", "2. Yardımcı Hakem": "y2", "Dördüncü Hakem": "dorduncu",
         "VAR": "var", "AVAR": "avar"}


def tr_title(s):
    # TFF Türkçe büyük harf kullanır (İ = i, I = ı). Türkçe harf hiç geçmeyen yabancı isimlerde (CORREIA) I = i.
    foreign = not re.search("[İÇĞÖŞÜ]", s)
    low = s.replace("I", "i" if foreign else "ı").replace("İ", "i").lower()
    return " ".join(w[:1].replace("i", "İ").replace("ı", "I").upper() + w[1:] for w in low.split())


def fixture():
    s = get(f"{TFF}?pageID=198")
    rows = re.findall(r'kulupId=(\d+)">[^<]*</a></td>\s*<td[^>]*><a href="/Default.aspx\?pageID=29&macId=(\d+)">[^<]*</a></td>'
                      r'\s*<td[^>]*><a href="/Default.aspx\?pageID=28&kulupId=(\d+)">', s)
    out = {}
    for h, mid, a in rows:
        if h in KULUP and a in KULUP:
            out[(KULUP[h], KULUP[a])] = mid
    return out


def referees(mid):
    s = get(f"{TFF}?pageID=29&macId={mid}")
    out = {}
    for name, role in re.findall(r'id="[^"]*Hakem[^"]*"[^>]*>([^<(]+)\(([^)]+)\)', s):
        k = ROLES.get(role.strip())
        if k and name.strip():
            out[k] = tr_title(name.strip())
    return out


def main():
    data = json.load(open(os.path.join(ROOT, "data", "matches", "super-lig.json"), encoding="utf-8"))
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    fx = fixture()
    if len(fx) < 100:
        sys.exit(f"TFF fikstürü okunamadı ({len(fx)} maç); hakem verisi değiştirilmedi.")
    new = {k: v for k, v in old.items() if not k.startswith("_")}
    n = 0
    for m in data["matches"]:
        prev = new.get(m["id"])
        if prev and prev.get("final") and "--yeniden" not in sys.argv:
            continue
        mid = fx.get((m["home"], m["away"]))
        if not mid:
            continue
        try:
            r = referees(mid)
        except RuntimeError:
            continue
        if r.get("hakem"):
            r["tff"] = mid
            if m.get("completed"):
                r["final"] = True
            new[m["id"]] = r
            n += 1
    new["_not"] = "ESPN maç kimliği -> TFF maç raporundaki hakemler (tools/tff_hakem.py)"
    json.dump(dict(sorted(new.items())), open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{n} maçın hakemi güncellendi, toplam {len(new) - 1}")


if __name__ == "__main__":
    main()
