"""Vikipedi'den kulüp renkleri ve kadro mevkileri -> tools/raw/wiki/<slug>.json (önbellek).
Kullanım: python3 tools/wiki_enrich.py <lig> [<lig> ...]   (TFF ligleri: kulüp listesi tools/tff_*.py içinden)"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import wiki  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "tools", "raw", "wiki")


def clubs(league):
    import tff_1_lig, tff_2_lig, tff_3_lig
    meta = tff_1_lig.META if league == "tff-1-lig" else {**tff_2_lig.GROUPS, **tff_3_lig.GROUPS}[league]
    return [(slug, name, city) for slug, name, city in meta.values()]


def enrich(slug, name, city):
    path = os.path.join(OUT, f"{slug}.json")
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    tr, text = wiki.find_club(name, city)
    rec = {"tr": tr, "colors": wiki.colors(text) if tr else [], "en": None, "squad": []}
    if tr:
        en = wiki.en_title(tr)
        if en:
            t, etext = wiki.wikitext(en, "en")
            rec["en"], rec["squad"] = t, wiki.squad(etext)
    json.dump(rec, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    time.sleep(1)
    return rec


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for lg in sys.argv[1:]:
        for slug, name, city in clubs(lg):
            r = enrich(slug, name, city)
            print(f"{lg}/{slug}: tr={r['tr']} renk={r['colors']} en={r['en']} kadro={len(r['squad'])}", flush=True)
