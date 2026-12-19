"""Pull every Michigan book-related Google listing from DataForSEO.

Auth comes from the environment's network secret for api.dataforseo.com
(the proxy adds the Authorization header), so no credentials live here.
Writes data/raw/dataforseo_mi.json.
"""
import json, os, sys, urllib.request

URL = "https://api.dataforseo.com/v3/business_data/business_listings/search/live"
CATEGORIES = ["book_store", "used_book_store", "childrens_book_store", "rare_book_store", "comic_book_store"]
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "dataforseo_mi.json")

def page(offset, claimed):
    body = [{
        "categories": CATEGORIES,
        "location_coordinate": "44.6,-86.0,450",
        "filters": [["address_info.region", "in", ["MI", "Michigan"]]],
        "is_claimed": claimed,
        "order_by": ["rating.votes_count,desc"],
        "limit": 1000, "offset": offset,
    }]
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=120))
    t = d["tasks"][0]
    if t["status_code"] != 20000:
        sys.exit(f"API error: {t['status_code']} {t['status_message']}")
    r = (t.get("result") or [{}])[0]
    return r.get("total_count", 0), r.get("items") or [], t.get("cost", 0)

found, cost = {}, 0
for claimed in (True, False):
    offset = 0
    while True:
        total, items, c = page(offset, claimed)
        cost += c
        for i in items:
            found[i["cid"]] = i
        print(f"claimed={claimed} offset={offset} got={len(items)} total={total}")
        offset += len(items)
        if not items or offset >= total:
            break
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(list(found.values()), open(OUT, "w"))
print(f"{len(found)} unique listings, cost ${cost:.4f}")
