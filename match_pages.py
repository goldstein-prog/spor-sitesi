"""Maç sayfaları: fikstür listesi, maç önizlemesi (muhtemel 11, kadro dışı, form, kazanma ihtimali, kadro değeri
karşılaştırması) ve uygulama API'si. Veri: data/matches/<lig>.json (tools/matches.py). build.py çağırır."""
import datetime, json, os, sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from update_squad import key, same  # noqa: E402
from match_model import probs, rating  # noqa: E402

TZ = ZoneInfo("Europe/Istanbul")
DAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
MONTHS = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
POS_TR = {"KL": "Kaleci", "DF": "Defans", "OS": "Orta saha", "FV": "Forvet"}


def local(iso):
    return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(TZ)


# Oynanmayan maçlar: ESPN durum adı -> sitede görünen yazı (assets/search.js içindeki OFF ile aynı olmalı)
OFF_TR = {"STATUS_POSTPONED": "Ertelendi", "STATUS_CANCELED": "İptal edildi", "STATUS_ABANDONED": "Yarıda kaldı", "STATUS_SUSPENDED": "Durduruldu"}


def off_label(m):
    """Ertelenen, iptal edilen ya da yarıda kalan maçın yazısı; normal maçta None."""
    if m["completed"]:
        return None
    return OFF_TR.get(m.get("status")) or ("Sonuç bekleniyor" if m.get("state") == "post" else None)


def is_upcoming(m, now=None):
    """Oynanacak ya da oynanmakta olan maç. Ertelenen/yarıda kalan maç ESPN'de "post" durumunda ama completed=False
    kalır; bunlar ve başlama saatinin üstünden 4 saat geçmiş maçlar yaklaşan sayılmaz."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return not m["completed"] and not off_label(m) and local(m["date"]) > now - datetime.timedelta(hours=4)


def day_label(d):
    return f"{d.day} {MONTHS[d.month]} {DAYS[d.weekday()]}"


def line_of(pos):
    p = (pos or "").upper()
    if p.startswith("G"):
        return 0
    if "CD" in p or p in ("D", "LB", "RB", "CB", "SW", "LWB", "RWB") or p.endswith("B"):
        return 1
    if p.startswith("F") or p in ("ST", "S", "LW", "RW", "CF") or p.startswith("CF"):
        return 3
    return 2


def find_player(club, name, jersey):
    k = key(name)
    ps = club["players"]
    hit = [p for p in ps if key(p["name"]) == k]
    if not hit:
        no = int(jersey) if str(jersey or "").isdigit() else None
        hit = [p for p in ps if same(k, key(p["name"]), None, None, no, p.get("num"))]
    return hit[0] if len(hit) == 1 else None


def slug_of(m):
    return f"{m['home']}-{m['away']}-{m['id']}"


# Stil burada (style.css değişirse tüm sayfalar yeniden yazılır, bkz. build.py PAGER_CSS)
PRN_CSS = ("<style>.mrow .prn{grid-column:1/-1;display:flex;justify-content:space-between;font-size:11.5px;color:var(--muted);margin-top:-6px}"
           ".mrow .prn b{font-weight:600}.mrow .prn .d{font-weight:400}</style>")
LEGEND = PRN_CSS + "<p class='plegend' title='Kazanma ihtimali, kendi modelimiz'><i></i>Ev sahibi <i class='d'></i>Beraberlik <i class='a'></i>Deplasman</p>"


def _espn_codes():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from espn_fetch import ESPN
    return ESPN



# tools/matches.py STATS ile aynı sıra
STATS = [("possessionPct", "Topla oynama (%)"), ("totalShots", "Şut"), ("shotsOnTarget", "İsabetli şut"),
         ("wonCorners", "Korner"), ("foulsCommitted", "Faul"), ("offsides", "Ofsayt"), ("saves", "Kurtarış"),
         ("yellowCards", "Sarı kart"), ("redCards", "Kırmızı kart")]
EV_TR = {"g": ("⚽", ""), "pg": ("⚽", "penaltı"), "og": ("⚽", "kendi kalesine"), "pm": ("❌", "kaçan penaltı"),
         "y": ("🟨", ""), "yr": ("🟨🟥", "ikinci sarı"), "r": ("🟥", ""), "s": ("🔁", "")}


def detail_html(d, e):
    """Biten maç: dakika dakika olaylar ve istatistikler (sunucuda hazırlanır, telefonda ek istek gerekmez)."""
    if not d:
        return ""
    rows, half = "", 1
    for x in d["events"]:
        if x["half"] > half and half == 1:
            rows += "<li class='ht'><b>İY</b><span>İlk yarı bitti</span></li>"
        half = max(half, x["half"])
        icon, note = EV_TR.get(x["k"], ("", ""))
        if x["k"] == "s":
            txt = f"{icon} {e(x['who'])}" + (f" <small>(çıkan: {e(x['out'])})</small>" if x.get("out") else "")
        else:
            txt = f"{icon} {e(x['who'])}" + (f" <small>({note})</small>" if note else "")
        item = f"<span class='ev ev-{x['k']}'>{txt}</span>"
        rows += f"<li class='{x['s']}'><b>{e(x['min'])}</b>" + (item + "<span></span>" if x["s"] == "home" else "<span></span>" + item) + "</li>"
    att = f"{d['attendance']:,}".replace(",", ".") + " seyirci · " if d.get("attendance") else ""
    out = (f"<section class='card mev' data-baked='1'><h2>Maç olayları</h2>"
           + (f"<ul class='evl'>{rows}<li class='ht'><b>MS</b><span>Maç bitti</span></li></ul>" if rows else "<p class='muted'>Gol ya da kart yok.</p>")
           + f"<p class='muted'>{att}Kaynak: ESPN</p></section>")
    st = d.get("stats") or {}
    if st.get("home") and st.get("away"):
        bars = ""
        for k, lab in STATS:
            try:
                a, b = float(st["home"].get(k) or 0), float(st["away"].get(k) or 0)
            except ValueError:
                continue
            if not a and not b and k in ("redCards", "offsides", "saves"):
                continue
            t = (a + b) or 1
            fa, fb = (f"{v:g}" for v in (a, b))
            bars += (f"<div class='cmp'><span class='v'>{fa}</span><span class='bar'><i style='width:{a/t*100:.0f}%'></i><i class='a' style='width:{b/t*100:.0f}%'></i></span>"
                     f"<span class='v r'>{fb}</span><small>{lab}</small></div>")
        if bars:
            out += f"<section class='card'><h2>Maç istatistikleri</h2>{bars}</section>"
    return out

def render(ctx):
    """ctx: leagues, club_index, write, link, e, fmt, BASE, URL, out"""
    leagues, ci, write, link, e, fmt, BASE = (ctx[k] for k in ("leagues", "club_index", "write", "link", "e", "fmt", "BASE"))
    all_matches, by_league = [], {}
    for lg in leagues:
        p = os.path.join(ROOT, "data", "matches", f"{lg['id']}.json")
        if not os.path.exists(p):
            continue
        data = json.load(open(p, encoding="utf-8"))
        ms = [m for m in data["matches"] if m["home"] in ci and m["away"] in ci]
        if not ms:
            continue
        st = {r["team"]: r for r in (lg.get("standings") or {}).get("rows", [])}
        mean = sum(c["total"] for c in lg["clubs"]) / len(lg["clubs"])
        pos = {r["team"]: i + 1 for i, r in enumerate((lg.get("standings") or {}).get("rows", []))}

        def r_of(c):
            s = st.get(c["name"])
            gd = (s["av"] / s["o"]) if s and s.get("o") and "av" in s else 0.0
            return rating(c["total"], mean, gd)
        for m in ms:
            m["lg"] = lg
            m["hc"], m["ac"] = ci[m["home"]], ci[m["away"]]
            m["prob"] = probs(r_of(m["hc"]), r_of(m["ac"]))
            m["hpos"], m["apos"] = pos.get(m["hc"]["name"]), pos.get(m["ac"]["name"])
            m["dt"] = local(m["date"])
        by_league[lg["id"]] = ms
        all_matches += ms

    def kit(slug, gk=False, size=20):
        return f'<img class="kit" src="{BASE}/assets/kits/{"kaleci" if gk else slug}.svg" alt="" width="{size}" height="{size}" loading="lazy">'

    LC = _espn_codes()
    _hp = os.path.join(ROOT, "data", "matches", "hakemler.json")
    REFS = json.load(open(_hp, encoding="utf-8")) if os.path.exists(_hp) else {}
    ROLE_TR = [("hakem", "Hakem"), ("y1", "1. yardımcı"), ("y2", "2. yardımcı"), ("dorduncu", "Dördüncü hakem"), ("var", "VAR"), ("avar", "AVAR")]

    def live_attr(m):
        lc = LC.get(m["lg"]["id"])
        return f" data-ev='{m['id']}' data-lc='{lc}' data-ko='{m['date']}'" if lc and not m["completed"] and not off_label(m) else ""

    def mlink(m):
        return link("mac", slug_of(m))

    def row(m):
        if m["completed"]:
            mid = f"<b class='sc'>{m['hs']} - {m['as']}</b>"
        elif off_label(m):
            mid = f"<b class='off'>{off_label(m)}</b>"
        else:
            mid = f"<time class='tm lt' datetime='{m['date']}'>{m['dt']:%H:%M}</time>"
        pr = "" if m["completed"] or off_label(m) else (f"<span class='pr' title='{e(m['hc']['name'])} %{m['prob']['home']*100:.0f} · Beraberlik %{m['prob']['draw']*100:.0f} · {e(m['ac']['name'])} %{m['prob']['away']*100:.0f}'><i style='width:{m['prob']['home']*100:.0f}%'></i><i class='d' style='width:{m['prob']['draw']*100:.0f}%'></i>"
                                        f"<i class='a' style='width:{m['prob']['away']*100:.0f}%'></i></span>"
                                        f"<span class='prn'><b>%{m['prob']['home']*100:.0f}</b><b class='d'>Beraberlik %{m['prob']['draw']*100:.0f}</b><b class='a'>%{m['prob']['away']*100:.0f}</b></span>")
        return (f"<a class='mrow' href='{mlink(m)}'{live_attr(m)}><span class='t h'>{e(m['hc']['name'])}</span>{mid}"
                f"<span class='t'>{e(m['ac']['name'])}</span>{pr}</a>")

    def fixture_list(ms, upcoming=True):
        ms = [m for m in ms if (is_upcoming(m) if upcoming else m["completed"])]
        ms.sort(key=lambda m: m["date"], reverse=not upcoming)
        out, cur = "", None
        for m in ms:
            d = m["dt"].date()
            if d != cur:
                out += f"<div class='mday'>{day_label(m['dt'])}</div>"
                cur = d
            out += row(m)
        return (PRN_CSS + out) if out else "<p class='muted'>Maç yok.</p>"

    # ---- maç sayfaları ----
    api_list = []
    for m in all_matches:
        hc, ac, lg, pr, off = m["hc"], m["ac"], m["lg"], m["prob"], off_label(m)
        head_mid = (f"<div class='msc'>{m['hs']} - {m['as']}</div><div class='muted'>Maç sonucu</div>" if m["completed"] else
                    f"<div class='msc off'>{off}</div><div class='muted'>{day_label(m['dt'])}</div>" if off else
                    f"<div class='msc'><time class='lt' datetime='{m['date']}'>{m['dt']:%H:%M}</time></div><div class='muted'>{day_label(m['dt'])}</div>")
        def side(c, p):
            return (f"<a class='mteam' href='{link('kulup', c['slug'])}'>{kit(c['slug'], size=56)}<b>{e(c['name'])}</b>"
                    f"<small>{str(p) + '. sırada · ' if p else ''}{fmt(c['total'])}</small></a>")
        lc_ = LC.get(m["lg"]["id"])
        rf = REFS.get(m["id"]) or {}
        ref_line = f"<div class='muted'>Hakem: {e(rf['hakem'])}</div>" if rf.get("hakem") else ""
        ref_card = ("<section class='card'><h2>Hakemler</h2><table class='reft'>"
                    + "".join(f"<tr><td class='l muted'>{lab}</td><td class='l'><b>{e(rf[k])}</b></td></tr>" for k, lab in ROLE_TR if rf.get(k))
                    + "</table><p class='muted'>Kaynak: TFF maç sayfası (atama maçtan birkaç gün önce açıklanır).</p></section>") if rf.get("hakem") else ""
        head_attr = (f" data-ev='{m['id']}' data-lc='{lc_}' data-ko='{m['date']}'" + (" data-done='1'" if m["completed"] else "")) if lc_ and not off else ""
        body = (f"<section class='mhead'{head_attr}>{side(hc, m['hpos'])}<div class='mmid'>{head_mid}<div class='muted'>{e(m['venue'])}</div>{ref_line}</div>"
                f"{side(ac, m['apos'])}</section>{detail_html(m.get('detail'), e) if m['completed'] else ''}{ref_card}")
        apiv = {"id": m["id"], "league": lg["id"], "date": m["date"], "completed": m["completed"], "home": hc["slug"], "away": ac["slug"],
                "score": [m["hs"], m["as"]] if m["completed"] else None, "venue": m["venue"], "referee": (REFS.get(m["id"]) or {}).get("hakem"),
                "prob": {k: round(pr[k], 3) for k in ("home", "draw", "away")}, "xg": [round(pr["xg_home"], 2), round(pr["xg_away"], 2)]}
        if not m["completed"] and not off:
            body += (f"<section class='card'><h2>Kazanma ihtimali</h2><div class='pbar'><i style='width:{pr['home']*100:.1f}%'><b>%{pr['home']*100:.0f}</b></i>"
                     f"<i class='d' style='width:{pr['draw']*100:.1f}%'><b>%{pr['draw']*100:.0f}</b></i><i class='a' style='width:{pr['away']*100:.1f}%'><b>%{pr['away']*100:.0f}</b></i></div>"
                     f"<div class='plab'><span>{e(hc['name'])}</span><span>Beraberlik</span><span>{e(ac['name'])}</span></div>"
                     f"<p class='muted'>Beklenen gol {pr['xg_home']:.1f} - {pr['xg_away']:.1f} · en olası skor {pr['score'][0]}-{pr['score'][1]}. "
                     f"Kendi modelimiz: kadro değeri, sezon averajı ve iç saha avantajı. <a href='{link('nasil-hesapliyoruz')}#mac'>Nasıl hesaplıyoruz?</a></p></section>")
        # kadro değeri karşılaştırması
        def by_pos(c):
            d = {k: 0.0 for k in POS_TR}
            for p in c["players"]:
                d[p["pos"]] += p["value"]
            return d
        hp, ap = by_pos(hc), by_pos(ac)
        cmp_rows = ""
        for k, lab in [("toplam", "Toplam kadro")] + list(POS_TR.items()):
            a, b = (hc["total"], ac["total"]) if k == "toplam" else (hp[k], ap[k])
            s = (a + b) or 1
            cmp_rows += (f"<div class='cmp'><span class='v'>{fmt(a)}</span><span class='bar'><i style='width:{a/s*100:.0f}%'></i><i class='a' style='width:{b/s*100:.0f}%'></i></span>"
                         f"<span class='v r'>{fmt(b)}</span><small>{lab}</small></div>")
        body += f"<section class='card'><h2>Kadro değeri karşılaştırması</h2>{cmp_rows}</section>"
        # muhtemel 11 (hafif moddaki liglerde kadro verisi çekilmez)
        if not m["completed"] and not off and not m.get("light"):
            cols, api_teams = "", {}
            for c, tv in ((hc, m.get("home_team")), (ac, m.get("away_team"))):
                if not tv or not tv.get("xi"):
                    cols += f"<div class='xi'><h3>{e(c['name'])}</h3><p class='muted'>Kadro bilgisi yok.</p></div>"
                    continue
                lines = [[], [], [], []]
                xi_val, api_xi = 0.0, []
                for p in tv["xi"]:
                    our = find_player(c, p["name"], p["jersey"])
                    xi_val += our["value"] if our else 0
                    lines[line_of(p["pos"])].append((p, our))
                    api_xi.append({"name": our["name"] if our else p["name"], "slug": our["slug"] if our else None,
                                   "jersey": p["jersey"], "line": line_of(p["pos"]), "value": our["value"] if our else None})
                pitch = ""
                for ln in reversed(lines):
                    if not ln:
                        continue
                    chips = "".join(
                        f"<span class='chip'>{kit(c['slug'], gk=line_of(p['pos']) == 0, size=26)}"
                        f"<a href='{link('oyuncu', our['slug'])}'>{e(our['name'])}</a><small>{fmt(our['value'])}</small></span>" if our else
                        f"<span class='chip'>{kit(c['slug'], gk=line_of(p['pos']) == 0, size=26)}<b>{e(p['name'])}</b></span>"
                        for p, our in ln)
                    pitch += f"<div class='pline'>{chips}</div>"
                src = "Resmî ilk 11" if tv["source"] == "resmî" else "Muhtemel 11 (son maçtaki ilk 11)"
                warn = ""
                if tv.get("banned"):
                    warn += "<p class='warn'><b>Cezalı:</b> " + ", ".join(e(x) for x in tv["banned"]) + " (son maçta kırmızı kart)</p>"
                if tv.get("out"):
                    warn += "<p class='warn'><b>Son maçın kadrosunda yoktu:</b> " + ", ".join(e(x) for x in tv["out"]) + " (sakatlık, ceza veya rotasyon olabilir)</p>"
                fm = "".join(f"<i class='f{x}'>{x}</i>" for x in tv.get("form", []))
                cols += (f"<div class='xi'><h3>{kit(c['slug'])} {e(c['name'])} <small>{e(tv.get('formation') or '')}</small></h3>"
                         f"<p class='muted'>{src} · ilk 11 değeri {fmt(xi_val)}</p><div class='pitch'>{pitch}</div>{warn}"
                         f"<p class='form'>Son 5 maç: {fm or '-'}</p></div>")
                api_teams[c["slug"]] = {"source": tv["source"], "formation": tv.get("formation"), "xi": api_xi, "out": tv.get("out", []),
                                        "banned": tv.get("banned", []), "form": tv.get("form", [])}
            body += f"<section class='card'><h2>İlk 11'ler</h2><div class='xis'>{cols}</div></section>"
            apiv["teams"] = api_teams
        title = f"{hc['name']} - {ac['name']}"
        when = f"{m['dt']:%d.%m.%Y %H:%M}"
        desc = (f"{title} maç sonucu ({m['hs']}-{m['as']}), kadro değerleri." if m["completed"] else
                f"{title} ({when}) maçı: {off.lower()}. Kadro değeri karşılaştırması." if off else
                f"{title} ({when}) maç önizlemesi: muhtemel 11'ler, kazanma ihtimali (%{pr['home']*100:.0f} / %{pr['draw']*100:.0f} / %{pr['away']*100:.0f}) ve kadro değeri karşılaştırması.")
        write(["mac", slug_of(m)], f"{title} {'Maç Sonucu' if m['completed'] else off or 'Maç Önizlemesi'} ({lg['short']})", desc, body,
              [(lg["short"], link("lig", lg["id"])), ("Maçlar", link("maclar")), (title, None)])
        json.dump(apiv, open(os.path.join(ctx["api"], "mac", f"{m['id']}.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        api_list.append({k: apiv[k] for k in ("id", "league", "date", "completed", "home", "away", "score", "prob")})

    # ---- fikstür sayfası: gün gün, her günde lig lig; sağ üstte tarih gezintisi ----
    days = {}
    for m in all_matches:
        days.setdefault(m["dt"].date(), []).append(m)
    order = {lg["id"]: i for i, lg in enumerate(leagues)}
    secs = ""
    for d in sorted(days):
        inner = ""
        for lid in sorted({m["lg"]["id"] for m in days[d]}, key=lambda x: order[x]):
            ms = sorted([m for m in days[d] if m["lg"]["id"] == lid], key=lambda m: m["date"])
            lg = ms[0]["lg"]
            inner += (f"<div class='mlg'><a href='{link('lig', lg['id'])}'>{lg['flag']} {e(lg['name'])}</a></div>"
                      + "".join(row(m) for m in ms))
        secs += f"<section class='card mdsec' data-d='{d.isoformat()}' data-l='{e(day_label(days[d][0]['dt']))}'>{inner}</section>"
    # haftanın maçı: oynanacak maçlar içinde toplam kadro değeri en yüksek olan
    up = [m for m in all_matches if is_upcoming(m)]
    star = ""
    if up:
        m = max(up, key=lambda m: m["hc"]["total"] + m["ac"]["total"])
        pr = m["prob"]
        star = (f"<a class='star' href='{mlink(m)}'><small>{m['lg']['flag']} Haftanın maçı · {e(m['lg']['short'])}</small>"
                f"<div class='sr'><span>{kit(m['home'], size=40)}<b>{e(m['hc']['name'])}</b></span>"
                f"<span class='mid'><time class='lt' datetime='{m['date']}'>{m['dt']:%H:%M}</time><small>{day_label(m['dt'])}</small></span>"
                f"<span>{kit(m['away'], size=40)}<b>{e(m['ac']['name'])}</b></span></div>"
                f"<div class='pbar'><i style='width:{pr['home']*100:.1f}%'><b>%{pr['home']*100:.0f}</b></i><i class='d' style='width:{pr['draw']*100:.1f}%'><b>%{pr['draw']*100:.0f}</b></i>"
                f"<i class='a' style='width:{pr['away']*100:.1f}%'><b>%{pr['away']*100:.0f}</b></i></div>"
                f"<small>Sahaya çıkacak toplam kadro değeri {fmt(m['hc']['total'] + m['ac']['total'])}</small></a>")
    if secs:
        write(["maclar"], "Maçlar: Fikstür, Sonuçlar ve Maç Önizlemeleri",
              "Yaklaşan maçlar, son sonuçlar, muhtemel 11'ler ve kazanma ihtimalleri.",
              f"<div class='mtop'><h1>Maçlar</h1><div id='dnav' hidden><button type='button' data-s='-1' aria-label='Önceki gün'>‹</button>"
              f"<b></b><button type='button' data-s='1' aria-label='Sonraki gün'>›</button></div></div><a class='takiplink' href='{link('bildirimler')}' hidden>🔔 Maç hatırlatmaları</a>{ctx['bildirim']}{star}" + LEGEND + secs, [("Maçlar", None)])
    json.dump(api_list, open(os.path.join(ctx["api"], "maclar.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    # ana sayfa için: haftanın maçı ve sıradaki maçlar (ilk iki maç günü, üst ligler önce, en fazla 8)
    ctx["home_star"] = star
    nxt = sorted(up, key=lambda m: m["date"])
    first_days = sorted({m["dt"].date() for m in nxt})[:2]
    nxt = [m for m in nxt if m["dt"].date() in first_days]
    nxt.sort(key=lambda m: (m["dt"].date(), order[m["lg"]["id"]], m["date"]))
    out, cur = "", None
    for m in nxt[:8]:
        d = m["dt"].date()
        if d != cur:
            out += f"<div class='mday'>{day_label(m['dt'])}</div>"
            cur = d
        out += row(m)
    ctx["home_next"] = (LEGEND + out) if out else ""
    return {lid: (lambda ms=ms: fixture_list(ms)) for lid, ms in by_league.items()}, bool(secs)
