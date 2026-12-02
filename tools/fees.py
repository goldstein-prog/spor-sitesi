"""Ödenmiş bonservis bedelleri veri seti (kalibrasyon için): Vikipedi "List of <ülke> football transfers summer 2026" sayfaları.
Sadece bedeli rakamla yazılmış transferler alınır (kiralık, bedelsiz, "undisclosed" atlanır). Transfermarkt kullanılmaz.
Kullanım: python3 tools/fees.py fetch   (ham sayfalar tools/raw/fees/, önbellekli)
          python3 tools/fees.py parse   -> data/fees_2026.json  [{player, from, to, fee_eur_m, page}]"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import wiki  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(ROOT, "tools", "raw", "fees")
PAGES = {
    "tr": "List of Turkish football transfers summer 2026", "en": "List of English football transfers summer 2026",
    "es": "List of Spanish football transfers summer 2026", "it": "List of Italian football transfers summer 2026",
    "de": "List of German football transfers summer 2026", "fr": "List of French football transfers summer 2026",
    "pt": "List of Portuguese football transfers summer 2026", "nl": "List of Dutch football transfers summer 2026",
    "be": "List of Belgian football transfers summer 2026", "sco": "List of Scottish football transfers summer 2026",
    "gr": "List of Greek football transfers summer 2026", "at": "List of Austrian football transfers summer 2026",
    "dk": "List of Danish football transfers summer 2026", "ru": "List of Russian football transfers summer 2026",
    "sa": "List of Saudi Arabian football transfers summer 2026", "se": "List of Swedish football transfers 2026",
    "no": "List of Norwegian football transfers 2026", "us": "List of Major League Soccer transfers 2026",
    "br": "List of Brazilian football transfers 2026", "mx": "List of Mexican football transfers summer 2026",
    "ar": "List of Argentine football transfers 2026", "jp": "List of Japanese football transfers 2026",
}
# kur (yaklaşık, 2026 yazı): bedel sterlin/dolar yazılmışsa
RATE = {"€": 1.0, "£": 1.16, "$": 0.86}


def fetch():
    os.makedirs(RAW, exist_ok=True)
    for k, t in PAGES.items():
        p = os.path.join(RAW, f"{k}.wikitext")
        if os.path.exists(p):
            continue
        title, txt = wiki.wikitext(t, "en")
        print(k, title, len(txt), flush=True)
        if txt:
            open(p, "w", encoding="utf-8").write(txt)
        time.sleep(3)


def clean(c):
    c = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", c, flags=re.S)
    m = re.search(r"\{\{sortname\|([^|}]+)\|([^|}]+)", c, re.I)
    if m:
        return f"{m.group(1).strip()} {m.group(2).strip()}"
    c = re.sub(r"\{\{sort\|[^|]*\|(.*)\}\}", r"\1", c, flags=re.I)
    c = re.sub(r"\{\{(?:ntsh|sort|nts)\|[^}]*\}\}", "", c)
    m = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", c)
    return (m.group(2) or m.group(1)).strip() if m else re.sub(r"\{\{[^}]*\}\}|'''?", "", c).strip()


def fee(c):
    c = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", c, flags=re.S)
    c = re.sub(r"\{\{(?:ntsh|sort|nts)\|[^}]*\}\}", "", c).replace("&nbsp;", " ")
    if re.search(r"(?i)loan|free|undisclosed|swap|exchange|released|end of contract|nominal|kiral|bedelsiz|serbest|geri d|takas|açıklanmadı|opsiyon", c):
        return None
    c = re.sub(r"([€£$])\s?(\d{1,3}(?:\.\d{3})+)(?![\d,])", lambda m: m.group(1) + m.group(2).replace(".", ""), c)
    m = re.search(r"([€£$])\s*([\d.,]+)\s*(m|million|k|thousand|bn)?", c, re.I)
    if not m:
        return None
    v = float(m.group(2).replace(",", "")) if m.group(2).count(",") and not m.group(3) else float(m.group(2).replace(",", "."))
    u = (m.group(3) or "").lower()
    v = v / 1e6 if not u and v > 1000 else v / 1000 if u in ("k", "thousand") else v * 1000 if u == "bn" else v
    return round(v * RATE[m.group(1)], 3) if v > 0 else None


def parse_tr_sl(path=None):
    """tr.wikipedia '2026-27 Süper Lig transferleri': kulüp bölümleri, Gelenler/Gidenler tabloları. Kaynağı yalnız
    Transfermarkt olan satırlar alınmaz (kural: Transfermarkt referans alınmaz)."""
    p = path or os.path.join(RAW, "tr-sl.wikitext")
    if not path and not os.path.exists(p):
        title, txt = wiki.wikitext("2026-27 Süper Lig transferleri", "tr")
        open(p, "w", encoding="utf-8").write(txt)
    t = open(p, encoding="utf-8").read()
    refurl = {}
    for m in re.finditer(r'<ref name="?([^">/]+)"?\s*>(.*?)</ref>', t, re.S):
        u = re.search(r"url\s*=\s*(\S+)", m.group(2))
        refurl[m.group(1).strip()] = u.group(1) if u else ""
    rows = []
    for sec in re.split(r"\n== ", t)[1:]:
        club = clean(sec.split("==")[0])
        for tb in re.findall(r"\{\|.*?\n\|\}", sec, re.S):
            inc = "Gelenler" in tb
            for row in tb.split("\n|-")[1:]:
                cells = [x.strip() for x in re.split(r"\n\|", "\n" + row.strip("\n")) if x.strip()]
                cells = [x for x in cells if not x.startswith("!") and not x.startswith("}")]
                if len(cells) < 3:
                    continue
                f = fee(cells[1])
                if f is None:
                    continue
                names = re.findall(r'<ref name="?([^">/]+)"?\s*/?>', cells[1])
                urls = [u for u in re.findall(r"url\s*=\s*(\S+)", cells[1]) + [refurl.get(n.strip(), "") for n in names] if u]
                if urls and all("transfermarkt" in u for u in urls):
                    continue
                pl = clean(cells[0]).split("(")[0].strip()
                other = clean(cells[2])
                rows.append({"player": pl, "from": other if inc else club, "to": club if inc else other, "fee_eur_m": f, "page": "tr-sl"})
    return rows


def parse():
    out = parse_tr_sl()
    for k in PAGES:
        p = os.path.join(RAW, f"{k}.wikitext")
        if not os.path.exists(p):
            continue
        txt = open(p, encoding="utf-8").read()
        for tb in re.findall(r"\{\|.*?\n\|\}", txt, re.S):
            head = re.search(r"\n!(.*)", tb)
            for row in tb.split("\n|-")[1:]:
                row = row.strip("\n")
                cells = [x.strip() for x in re.split(r"\n\||\|\|", "\n" + row) if x.strip() != ""] if row else []
                cells = [x for x in cells if not x.startswith("}")]
                if len(cells) < 4:
                    continue
                # son hücre bedel; önceki üçü oyuncu, nereden, nereye (tarih hücresi varsa başta)
                f = fee(cells[-1])
                if f is None:
                    continue
                pl, fr, to = clean(cells[-4]), clean(cells[-3]), clean(cells[-2])
                pl = re.split(r"\||\}\}", pl)[0].strip()
                if not pl or pl.lower() in ("free agent",):
                    continue
                out.append({"player": pl, "from": fr, "to": to, "fee_eur_m": f, "page": k})
    seen, uniq = set(), []
    for r in out:
        kk = (r["player"], r["to"])
        if kk not in seen:
            seen.add(kk); uniq.append(r)
    json.dump(uniq, open(os.path.join(ROOT, "data", "fees_2026.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(uniq), "bedel")


def generic(path):
    out = []
    txt = open(path, encoding="utf-8").read()
    for tb in re.findall(r"\{\|.*?\n\|\}", txt, re.S):
        for row in tb.split("\n|-")[1:]:
            cells = [x.strip() for x in re.split(r"\n\||\|\|", "\n" + row.strip("\n")) if x.strip() != ""]
            cells = [x for x in cells if not x.startswith("}")]
            if len(cells) < 4:
                continue
            f = fee(cells[-1])
            if f is None:
                continue
            pl = re.split(r"\||\}\}", clean(cells[-4]))[0].strip()
            if pl:
                out.append({"player": pl, "from": clean(cells[-3]), "to": clean(cells[-2]), "fee_eur_m": f})
    return out


def history():
    """Geçmiş dönemler (2024 yaz - 2025/26): oyuncunun son ödenen bedeli -> data/fees_history.json"""
    SEASON = {"s24": 2024.6, "w25": 2025.1, "s25": 2025.6, "trsl-24": 2024.6, "trsl-25": 2025.6}
    rows = []
    for f in sorted(os.listdir(RAW)):
        k = f.replace(".wikitext", "")
        tag = next((t for t in SEASON if k.endswith(t) or k == t), None)
        if not tag:
            continue
        rs = parse_tr_sl(os.path.join(RAW, f)) if k.startswith("trsl") else generic(os.path.join(RAW, f))
        for r in rs:
            r["season"] = SEASON[tag]; r["page"] = k
        rows += rs
    json.dump(rows, open(os.path.join(ROOT, "data", "fees_history.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(rows), "geçmiş bedel")


if __name__ == "__main__":
    {"fetch": fetch, "parse": parse, "history": history}[sys.argv[1]]()
