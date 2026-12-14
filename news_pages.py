"""Haberler: data/news/*.json (editörün kendi cümleleriyle yazdığı Türkçe haberler) -> /haberler/, /haber/<id>/, API.
Her haberde kaynağa bağlantı ve haberde geçen oyuncuların Kramponomi değerleri ("Kramponomi notu") gösterilir."""
import datetime, json, os
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo("Europe/Istanbul")
MONTHS = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def load():
    d = os.path.join(ROOT, "data", "news")
    if not os.path.isdir(d):
        return []
    items = [json.load(open(os.path.join(d, f), encoding="utf-8")) for f in os.listdir(d) if f.endswith(".json")]
    for n in items:
        n["dt"] = datetime.datetime.fromisoformat(n["date"].replace("Z", "+00:00")).astimezone(TZ)
    return sorted(items, key=lambda n: n["date"], reverse=True)


def when(dt):
    return f"{dt.day} {MONTHS[dt.month]} {dt.year}, {dt:%H:%M}"


def render(ctx):
    """ctx: write, link, e, fmt, BASE, URL, api, leagues, club_index, player_index"""
    write, link, e, fmt, BASE = (ctx[k] for k in ("write", "link", "e", "fmt", "BASE"))
    ci, pi, lgs = ctx["club_index"], ctx["player_index"], {lg["id"]: lg for lg in ctx["leagues"]}
    news = load()
    if not news:
        return {}, False

    def card(n, big=False):
        lg = lgs.get(n.get("league"))
        tag = f"<small class='ntag'>{lg['flag']} {e(lg['short'])}</small>" if lg else ""
        return (f"<a class='ncard{' big' if big else ''}' href='{link('haber', n['id'])}'>{tag}<b>{e(n['title'])}</b>"
                f"<span>{e(n['lead'])}</span><small class='muted'>{when(n['dt'])}</small></a>")

    def share(n):
        """Paylaş: telefonda sistemin paylaşım menüsü (WhatsApp, Instagram...), yoksa WhatsApp / X / bağlantıyı kopyala."""
        import urllib.parse as up
        url = f"{ctx['URL']}/{ctx.get('L', 'tr')}/haber/{n['id']}/"
        t = up.quote(n["title"] + " " + url)
        return (f"<div class='share' data-url='{e(url)}' data-title='{e(n['title'])}'>"
                f"<button type='button' class='shbtn sh-native' hidden>Paylaş</button>"
                f"<a class='shbtn' href='https://wa.me/?text={t}' target='_blank' rel='noopener'>WhatsApp</a>"
                f"<a class='shbtn' href='https://x.com/intent/post?text={t}' target='_blank' rel='noopener'>X</a>"
                f"<button type='button' class='shbtn sh-copy'>Bağlantıyı kopyala</button></div>")

    by_club = {}
    for n in news:
        for c in n.get("clubs", []):
            by_club.setdefault(c, []).append(n)
        ps = [pi[s] for s in n.get("players", []) if s in pi]
        note = ""
        if ps:
            rows = "".join(f"<li><a href='{link('oyuncu', p['slug'])}'>{e(p['name'])}</a> <small>{e(p['club']['name'])} · {p['pos']} · {p['age']} yaş</small>"
                           f"<b>{fmt(p['value'])}</b></li>" for p in ps)
            note = f"<aside class='card nnote'><h2>Kramponomi notu</h2><p class='muted'>Haberde geçen oyuncuların piyasa değerleri</p><ul>{rows}</ul></aside>"
        clubs = " ".join(f"<a class='chiplink' href='{link('kulup', s)}'>{e(ci[s]['name'])}</a>" for s in n.get("clubs", []) if s in ci)
        src = n.get("source", {})
        body = (f"<article class='narticle'><h1>{e(n['title'])}</h1><p class='muted'>{when(n['dt'])} · Kramponomi</p>"
                f"<p class='nlead'>{e(n['lead'])}</p>" + "".join(f"<p>{e(p)}</p>" for p in n["body"]) +
                (f"<p class='muted nsrc'>Kaynak: <a href='{e(src['url'])}' rel='nofollow noopener' target='_blank'>{e(src['name'])}</a></p>" if src.get("url") else "") +
                (f"<p>{clubs}</p>" if clubs else "") + share(n) + f"</article>{note}")
        others = [x for x in news if x is not n][:4]
        if others:
            body += f"<section class='card'><h2>Diğer haberler</h2><div class='nlist'>{''.join(card(x) for x in others)}</div></section>"
        write(["haber", n["id"]], n["title"], n["lead"], body, [("Haberler", link("haberler")), (n["title"], None)])

    lead = news[0]
    write(["haberler"], "Futbol Haberleri", "Transferler, sakatlıklar ve maç sonrası gelişmeler; haberde geçen oyuncuların piyasa değerleriyle.",
          f"<h1>Haberler</h1>{card(lead, big=True)}<div class='nlist'>{''.join(card(n) for n in news[1:60])}</div>", [("Haberler", None)])
    json.dump([{"id": n["id"], "date": n["date"], "league": n.get("league"), "title": n["title"], "lead": n["lead"], "body": n["body"],
                "players": n.get("players", []), "clubs": n.get("clubs", []), "source": n.get("source")} for n in news[:200]],
              open(os.path.join(ctx["api"], "haberler.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return by_club, True
