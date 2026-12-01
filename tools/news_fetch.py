"""Haber adayları: ESPN lig haber akışlarından yeni haberler ve metinleri -> tools/raw/news/candidates.json

Kullanım: python3 tools/news_fetch.py [gün=3]
Adaylar sitede yayınlanmaz. Kramponomi haberi, editörün (Claude) adaydan kendi cümleleriyle Türkçe yazdığı
data/news/<tarih>-<slug>.json dosyasıdır (bkz. README "Haberler"). Yayınlanan adayın id'si haber dosyasında
"source_id" olarak tutulur, böylece aynı haber iki kez yazılmaz.
"""
import concurrent.futures, datetime, html, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from espn_fetch import API, ESPN, ROOT, get  # noqa: E402

OUT = os.path.join(ROOT, "tools", "raw", "news", "candidates.json")
NEWS = os.path.join(ROOT, "data", "news")


def body(url):
    r = subprocess.run(["curl", "-sL", "-m", "30", "-A", "Mozilla/5.0", url], capture_output=True)
    s = r.stdout.decode("utf-8", "replace")
    ps = [html.unescape(re.sub(r"<[^>]+>", "", p)).strip() for p in re.findall(r"<p[^>]*>(.*?)</p>", s, re.S)]
    ps = [p for p in ps if 40 < len(p) < 2000 and "{" not in p and "function(" not in p]
    return "\n".join(ps)


def published_ids():
    ids = set()
    if os.path.isdir(NEWS):
        for f in os.listdir(NEWS):
            if f.endswith(".json"):
                ids.add(str(json.load(open(os.path.join(NEWS, f), encoding="utf-8")).get("source_id")))
    return ids


def main(days=3):
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    old = {c["id"]: c for c in json.load(open(OUT, encoding="utf-8"))} if os.path.exists(OUT) else {}
    done = published_ids()
    found = {}
    for league, code in ESPN.items():
        try:
            arts = get(f"{API}/{code}/news?limit=25").get("articles", [])
        except RuntimeError:
            continue
        for a in arts:
            url = a.get("links", {}).get("web", {}).get("href", "")
            pub = a.get("published", "")
            if not url or "/story/" not in url or a.get("type") not in ("Story", "HeadlineNews", None):
                continue
            try:
                if datetime.datetime.fromisoformat(pub.replace("Z", "+00:00")) < since:
                    continue
            except ValueError:
                continue
            aid = str(a["id"])
            c = found.setdefault(aid, {"id": aid, "published": pub, "headline": a.get("headline", ""),
                                       "description": a.get("description", ""), "url": url, "leagues": []})
            if league not in c["leagues"]:
                c["leagues"].append(league)
    todo = [c for c in found.values() if c["id"] not in done and not old.get(c["id"], {}).get("text")]
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        for c, t in zip(todo, ex.map(lambda c: body(c["url"]), todo)):
            c["text"] = t
    for aid, c in found.items():
        if aid in old and old[aid].get("text") and not c.get("text"):
            c["text"] = old[aid]["text"]
        c["published_here"] = aid in done
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out = sorted(found.values(), key=lambda c: c["published"], reverse=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(out)} aday ({sum(1 for c in out if not c['published_here'])} yazılmamış)")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
