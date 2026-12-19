"""Live Google Maps sweep across Michigan to catch shops missing from the
DataForSEO business-listings database (e.g. book cafes filed as "Cafe").
Writes data/raw/maps_sweep.json."""
import json, os, urllib.request, itertools
from concurrent.futures import ThreadPoolExecutor
URL = "https://api.dataforseo.com/v3/serp/google/maps/live/advanced"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "maps_sweep.json")
KEYWORDS = ["bookstore", "used bookstore", "book cafe"]
# Rough land boxes for the Lower Peninsula and the U.P.
pts = [(round(la, 2), round(lo, 2)) for la in [41.8 + 0.4 * i for i in range(12)] for lo in [-86.6 + 0.5 * j for j in range(10)]
       if (la < 45.9 and -86.6 <= lo <= -82.4 and not (la > 44.0 and lo > -83.2) and not (la > 43.9 and lo < -86.4))]
pts += [(la, lo) for la in (45.9, 46.4, 46.9, 47.3) for lo in (-90.0, -89.3, -88.6, -87.9, -87.2, -86.5, -85.8, -85.1, -84.4)
        if not (la >= 46.9 and lo > -87.8) and not (la >= 47.3 and lo > -88.7)]
def run(args):
    (la, lo), kw = args
    body = [{"keyword": kw, "location_coordinate": f"{la},{lo},11z", "language_code": "en", "depth": 100}]
    try:
        t = json.load(urllib.request.urlopen(urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=180))["tasks"][0]
        return t.get("cost", 0), (t.get("result") or [{}])[0].get("items") or []
    except Exception as e:
        print("fail", la, lo, kw, e); return 0, []
found, cost = {}, 0
with ThreadPoolExecutor(8) as ex:
    for c, items in ex.map(run, itertools.product(pts, KEYWORDS)):
        cost += c
        for i in items:
            if i.get("cid") and ", MI " in (i.get("address") or ""):
                found[i["cid"]] = i
json.dump(list(found.values()), open(OUT, "w"))
print(f"{len(pts)} points x {len(KEYWORDS)} keywords, {len(found)} MI places, cost ${cost:.3f}")
