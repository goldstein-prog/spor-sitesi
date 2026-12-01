"""Kulüp stat kapasiteleri (Vikipedi bilgi kutusu) -> data/club_capacity.json  {slug: kapasite}
Kulüp gücü çarpanı için, resmî bütçe verisi olmayan liglerde ekonomik büyüklük göstergesi olarak kullanılır.
Kullanım: python3 tools/club_capacity.py [lig ...]   (önbellekli: bulunanlar tekrar sorulmaz)"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import wiki  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "data", "club_capacity.json")


def num(s):
    s = re.sub(r"<ref.*?(</ref>|/>)", "", s or "")
    s = re.sub(r"\{\{[^{}]*\|([\d.,\s]+)\}\}", r"\1", s)
    m = re.search(r"(\d{1,3}(?:[.,\s]\d{3})+|\d{3,6})", s)
    return int(re.sub(r"[.,\s]", "", m.group(1))) if m else None


def from_text(text):
    m = re.search(r"\|\s*(?:capacity|kapasite)\s*=\s*([^\n]*)", text, re.I)
    v = num(m.group(1)) if m else None
    return v if v and 500 <= v <= 120000 else None


def capacity(name, city, tr_title=None):
    titles = []
    if tr_title:
        titles.append((tr_title, "tr"))
    for lang, q in (("en", f"{name} football club"), ("tr", f"{name} futbol kulübü")):
        res = wiki.api({"action": "query", "list": "search", "srsearch": q, "srlimit": 3}, lang).get("query", {}).get("search", [])
        titles += [(r["title"], lang) for r in res]
    for t, lang in titles:
        title, text = wiki.wikitext(t, lang)
        if not title or not re.search(r"(?i)(infobox football club|futbol kulübü bilgi kutusu)", text):
            continue
        c = from_text(text)
        if c:
            return c, f"{lang}:{title}"
        g = re.search(r"\|\s*(?:ground|stadium|stadyum|stat)\s*=\s*\[\[([^\]|]+)", text, re.I)
        if g:
            _, st = wiki.wikitext(g.group(1), lang)
            c = from_text(st)
            if c:
                return c, f"{lang}:{g.group(1)}"
        time.sleep(0.5)
    return None, None


def batch_texts(titles, lang):
    """Birden çok sayfanın wikitext'i tek istekte (en fazla 20 başlık)."""
    out = {}
    for i in range(0, len(titles), 20):
        j = wiki.api({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "redirects": 1,
                      "titles": "|".join(titles[i:i + 20])}, lang)
        q = j.get("query", {})
        alias = {r["from"]: r["to"] for r in q.get("redirects", []) + q.get("normalized", [])}
        for pg in q.get("pages", {}).values():
            revs = pg.get("revisions") or []
            if revs:
                out[pg["title"]] = revs[0].get("slots", {}).get("main", {}).get("*", "")
        for a, b in alias.items():
            if b in out:
                out[a] = out[b]
        time.sleep(1)
    return out


def main_fast(leagues):
    data = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    todo = []
    for lg in leagues:
        d = os.path.join(ROOT, "data", "clubs", lg)
        for f in sorted(os.listdir(d)):
            if f[:-5] not in data:
                c = json.load(open(os.path.join(d, f), encoding="utf-8"))
                lang = "tr" if lg.startswith("tff") or lg == "super-lig" else "en"
                todo.append((f[:-5], c["name"], lang))
    cand = {}
    for slug, name, lang in todo:
        q = f"{name} futbol kulübü" if lang == "tr" else f"{name} football club"
        res = wiki.api({"action": "query", "list": "search", "srsearch": q, "srlimit": 2}, lang).get("query", {}).get("search", [])
        cand[slug] = (lang, [r["title"] for r in res])
        time.sleep(0.3)
    for lang in ("en", "tr"):
        titles = sorted({t for s, (l, ts) in cand.items() if l == lang for t in ts})
        texts = batch_texts(titles, lang)
        grounds = {}
        for slug, (l, ts) in cand.items():
            if l != lang:
                continue
            for t in ts:
                tx = texts.get(t, "")
                if not re.search(r"(?i)(infobox football club|futbol kulübü bilgi kutusu)", tx):
                    continue
                c = from_text(tx)
                if c:
                    data[slug] = {"capacity": c, "source": f"{lang}:{t}"}
                    break
                g = re.search(r"\|\s*(?:ground|stadium|stadyum|stat)\s*=\s*\[\[([^\]|]+)", tx, re.I)
                if g:
                    grounds[slug] = g.group(1)
                    break
        gt = batch_texts(sorted(set(grounds.values())), lang)
        for slug, g in grounds.items():
            c = from_text(gt.get(g, ""))
            if c and slug not in data:
                data[slug] = {"capacity": c, "source": f"{lang}:{g}"}
    for slug, name, lang in todo:
        data.setdefault(slug, {"capacity": None, "source": None})
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(todo)} kulüp sorgulandı, kapasite bulunan: {sum(1 for s, _, _ in todo if data[s]['capacity'])}")


def main(leagues):
    data = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for lg in leagues:
        d = os.path.join(ROOT, "data", "clubs", lg)
        for f in sorted(os.listdir(d)):
            slug = f[:-5]
            if slug in data:
                continue
            c = json.load(open(os.path.join(d, f), encoding="utf-8"))
            wp = os.path.join(ROOT, "tools", "raw", "wiki", f"{slug}.json")
            trt = json.load(open(wp, encoding="utf-8")).get("tr") if os.path.exists(wp) else None
            cap, src = capacity(c["name"], c.get("city", ""), trt)
            data[slug] = {"capacity": cap, "source": src}
            print(f"{lg}/{slug}: {cap} ({src})", flush=True)
            json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main_fast(sys.argv[1:] or [l["id"] for l in json.load(open(os.path.join(ROOT, "data", "leagues.json"), encoding="utf-8"))])
