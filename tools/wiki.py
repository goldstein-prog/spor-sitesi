"""Vikipedi yardımcıları (forma renkleri, kadro mevkileri). Yavaş ve tekrar denemeli istek atar."""
import json, re, subprocess, time, urllib.parse

UA = "KramponomiBot/1.0 (futbol verisi)"


def wikitext(title, lang="tr", tries=6):
    url = (f"https://{lang}.wikipedia.org/w/api.php?action=parse&prop=wikitext&format=json&redirects=1&page="
           + urllib.parse.quote(title))
    for i in range(tries):
        r = subprocess.run(["curl", "-sL", "-m", "30", "-A", UA, "-w", "\n%{http_code}", url], capture_output=True, text=True)
        body, _, code = r.stdout.rpartition("\n")
        if code == "200":
            j = json.loads(body)
            if "parse" in j:
                return j["parse"]["title"], j["parse"]["wikitext"]["*"]
            return None, ""
        time.sleep(5 * (i + 1))
    return None, ""


def colors(text):
    """Bilgi kutusundaki 'renkler' alanından ilk iki renk (#hex)."""
    m = re.search(r"\|\s*renkler\s*=(.*)", text)
    if not m:
        return []
    return ["#" + h.lower() for h in re.findall(r"#([0-9A-Fa-f]{6})", m.group(1))][:2]


def api(params, lang="tr", tries=6):
    url = f"https://{lang}.wikipedia.org/w/api.php?format=json&" + urllib.parse.urlencode(params)
    for i in range(tries):
        r = subprocess.run(["curl", "-sL", "-m", "30", "-A", UA, "-w", "\n%{http_code}", url], capture_output=True, text=True)
        body, _, code = r.stdout.rpartition("\n")
        if code == "200":
            return json.loads(body)
        time.sleep(5 * (i + 1))
    return {}


def find_club(name, city):
    """Türkçe Vikipedi'de kulüp sayfası: arama sonucu futbol kulübü bilgi kutusu içermeli ve şehri anmalı."""
    for q in (f"{name} futbol kulübü", f"{name} {city}"):
        res = api({"action": "query", "list": "search", "srsearch": q, "srlimit": 5}).get("query", {}).get("search", [])
        for r in res:
            title, text = wikitext(r["title"])
            if title and re.search(r"(?i)futbol kulübü bilgi kutusu", text) and city.split()[0].lower() in text.lower():
                return title, text
            time.sleep(1)
    return None, ""


def en_title(tr_title):
    j = api({"action": "query", "prop": "langlinks", "titles": tr_title, "lllang": "en"})
    for p in j.get("query", {}).get("pages", {}).values():
        for l in p.get("langlinks", []):
            return l["*"]
    return None


POS = {"GK": "G", "DF": "D", "MF": "M", "FW": "F"}


def squad(text):
    """İngilizce Vikipedi {{Fs player}} satırları -> [(no, mevki, ad)]"""
    out = []
    for body in re.findall(r"\{\{\s*[Ff]s player\s*\|([^{}]*(?:\{\{[^{}]*\}\}[^{}]*)*)\}\}", text):
        f = dict(re.findall(r"(\w+)\s*=\s*([^|]*)", body))
        name = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", f.get("name", "")).strip()
        if f.get("pos", "").strip() in POS and name:
            out.append((f.get("no", "").strip(), POS[f["pos"].strip()], name))
    return out
