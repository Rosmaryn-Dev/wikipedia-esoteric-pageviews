#!/usr/bin/env python3
"""Jeu v2 : consultations quotidiennes de Wikipedia, sujets esoteriques + sujets temoins, 6 langues.
Source : API Wikimedia Pageviews (agent=user) et API MediaWiki (date de creation). Stdlib seule."""
import csv, json, sys, time, datetime, urllib.request, urllib.parse, os
OUT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/_e-reputation-20261122/rosmaryn-open-data/data/wikipedia-consultations-sujets-esoteriques-2016-2026.csv")
UA = "RosmarynOpenData/2.0 (https://rosmaryn.app; contact@rosmaryn.app)"
LANGS = ["de", "en", "es", "fr", "it", "pt"]
ACCESS = ["desktop", "mobile-app", "mobile-web"]
START, END = datetime.date(2016, 1, 1), datetime.date(2026, 11, 30)
CONTROLS = ["Astronomy", "Psychology", "Meditation", "Yoga", "Mindfulness", "Philosophy", "Religion", "Mythology", "Mathematics", "Chemistry"]

def get(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception:
            time.sleep(2 * (k + 1))
    raise RuntimeError("echec " + url)

def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)

# 1. series existantes
series = {}
for row in csv.DictReader(open(SRC, encoding="utf-8-sig")):
    series[(row["wikidata"], row["langue"])] = {"wikidata": row["wikidata"], "topic": row["sujet"], "group": "esoteric", "lang": row["langue"], "article": row["article"]}
log("series existantes", len(series))
# 2. temoins via Wikidata
d = get("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({"action": "wbgetentities", "sites": "enwiki", "titles": "|".join(CONTROLS), "props": "sitelinks", "format": "json"}))
for qid, ent in d["entities"].items():
    sl = ent.get("sitelinks", {})
    topic = sl.get("enwiki", {}).get("title", qid)
    for lg in LANGS:
        t = sl.get(lg + "wiki", {}).get("title")
        if t: series[(qid, lg)] = {"wikidata": qid, "topic": topic, "group": "control", "lang": lg, "article": t}
    time.sleep(0.3)
log("series totales", len(series))

days = [(START + datetime.timedelta(n)) for n in range((END - START).days + 1)]
meta_rows, n = [], 0
with open(os.path.join(OUT, "daily.csv"), "w", newline="", encoding="utf-8") as fo:
    w = csv.writer(fo)
    w.writerow(["date", "wikidata", "topic", "group", "lang", "article", "desktop", "mobile_app", "mobile_web", "total"])
    for key in sorted(series):
        s = series[key]; n += 1
        L = s["lang"]
        art = urllib.parse.quote(s["article"].replace(" ", "_"), safe="")
        views = {a: {} for a in ACCESS}
        for a in ACCESS:
            j = get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{L}.wikipedia/{a}/user/{art}/daily/{START:%Y%m%d}/{END:%Y%m%d}")
            for it in (j or {}).get("items", []):
                views[a][it["timestamp"][:8]] = it["views"]
            time.sleep(0.25)
        q = get(f"https://{L}.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "prop": "revisions", "titles": s["article"], "rvlimit": 1, "rvdir": "newer", "rvprop": "timestamp", "format": "json", "redirects": 1}))
        created = None
        for p in (q or {}).get("query", {}).get("pages", {}).values():
            if p.get("revisions"): created = p["revisions"][0]["timestamp"][:10]
        time.sleep(0.25)
        first = max(START, datetime.datetime.strptime(created, "%Y-%m-%d").date()) if created else START
        nd = 0
        for dday in days:
            if dday < first: continue
            k = dday.strftime("%Y%m%d")
            v = [views[a].get(k, 0) for a in ACCESS]
            w.writerow([dday.isoformat(), s["wikidata"], s["topic"], s["group"], s["lang"], s["article"], *v, sum(v)]); nd += 1
        tot = sum(sum(x.values()) for x in views.values())
        meta_rows.append([s["wikidata"], s["topic"], s["group"], s["lang"], s["article"], created or "", first.isoformat(), nd, tot])
        log(f"{n}/{len(series)}", s["lang"], s["article"], "cree", created, "jours", nd, "vues", tot)
with open(os.path.join(OUT, "series.csv"), "w", newline="", encoding="utf-8") as fo:
    w = csv.writer(fo); w.writerow(["wikidata", "topic", "group", "lang", "article", "article_created", "first_date", "n_days", "total_views"]); w.writerows(meta_rows)
log("FIN", n, "series")
