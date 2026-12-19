"""Second pass: shops with a bookish name filed under other Google categories
(cafes, coffee shops, gift shops...). Merges into data/raw/dataforseo_mi.json."""
import json, os, urllib.request
URL = "https://api.dataforseo.com/v3/business_data/business_listings/search/live"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "dataforseo_mi.json")
CATS = ["cafe", "coffee_shop", "gift_shop", "tea_house", "bakery", "wine_bar", "antique_store", "general_store", "variety_store", "toy_store", "art_gallery", "restaurant", "bar", "record_store", "thrift_store", "store"]
WORDS = ["%book%", "%Book%", "%BOOK%", "%read%", "%Read%", "%page%", "%Page%", "%novel%", "%Novel%", "%librar%", "%Librar%"]
found, cost = {}, 0
existing = {i["cid"]: i for i in json.load(open(OUT))}
for claimed in (True, False):
    for w in WORDS:
        offset = 0
        while True:
            body = [{"categories": CATS[:10], "location_coordinate": "44.6,-86.0,450",
                     "filters": [["address_info.region", "in", ["MI", "Michigan"]], "and", ["title", "like", w]],
                     "is_claimed": claimed, "limit": 1000, "offset": offset}]
            for extra in (False, True):
                if extra: body[0]["categories"] = CATS[10:]
                req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
                t = json.load(urllib.request.urlopen(req, timeout=120))["tasks"][0]
                cost += t.get("cost", 0)
                r = (t.get("result") or [{}])[0]
                for i in r.get("items") or []:
                    found[i["cid"]] = i
            break
new = {k: v for k, v in found.items() if k not in existing}
existing.update(found)
json.dump(list(existing.values()), open(OUT, "w"))
print(f"{len(found)} bookish non-bookstore listings, {len(new)} new, cost ${cost:.4f}")
for i in new.values(): print(" ", i["title"], "|", (i.get("address_info") or {}).get("city"), "|", i.get("category"), "|", (i.get("rating") or {}).get("votes_count"))
