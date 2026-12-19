"""Turn the raw DataForSEO pull into site data plus a review sheet.

Buckets:
  include  -> src/data/stores.json (shown on the site, marked unverified)
  review   -> judgment calls (comics, religious, cafes/gift shops that sell books)
  exclude  -> chains, campus stores, thrift, libraries, permanently closed
Also cross-checks the ABA member list and reports members we have no listing for.
"""
import csv, json, os, re, sys
from difflib import SequenceMatcher

ROOT = os.path.join(os.path.dirname(__file__), "..")
RAW = os.path.join(ROOT, "data/raw/dataforseo_mi.json")
ABA = sys.argv[1] if len(sys.argv) > 1 else None
OUTDIR = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "data")

CHAIN = re.compile(r"barnes ?& ?noble|half price books|2nd & charles|books-a-million|\bfye\b|ollie'?s|goodwill|salvation army|value world|savers|meijer|walmart|target|dollar|family christian|lifeway|hobby lobby|five below|gamestop|disc replay|kroger|walgreens|cvs|staples|costco|sam'?s club|bookoff|book off|scholastic|usborne|kazoo books warehouse", re.I)
CAMPUS = re.compile(r"universit|college|campus|\bschool\b|academy|seminary|\bmsu\b|\bgvsu\b|\bcmu\b|\bwmu\b|\bemu\b|\bkvcc\b|\bwcccd\b|spartan bookstore|laker store|wolverine", re.I)
CAMPUS_DOMAINS = re.compile(r"bkstr\.com|bncollege|follett|ecampus|\.edu", re.I)
NONSTORE_CATS = {"Public library", "Church", "Book publisher", "Publisher", "Artist", "Auction house", "Adult entertainment store", "Thrift store", "Discount store", "Consignment shop", "Second hand store"}
BOOK_CATS = {"Book store", "Used book store", "Children's book store", "Rare book store", "Second-hand Book Shop"}
RELIGIOUS = re.compile(r"bible|christian|church|catholic|religious|baraga|gospel|islamic|jewish|judaica", re.I)
BOOKY = re.compile(r"book|read|page|novel|libr|story|word|chapter|shelf|literat|lit\b", re.I)

def region(lat, lng):
    if lat > 45.8: return "upper-peninsula"
    if lat >= 43.9: return "northern-michigan"
    if lng < -85.3: return "west-michigan" if lat >= 42.55 else "southwest-michigan"
    if lng < -83.9 or (lat >= 42.55 and lng < -83.4): return "mid-michigan" if lat >= 42.55 else "southwest-michigan"
    return "southeast-michigan"

def slug(s): return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower().replace("&", "and").replace("'", "").replace("’", ""))).strip("-")
def norm(s): return re.sub(r"\(mi\)|\b(the|llc|inc|bookstore|bookshop|books|book|shop|store|and|co)\b|[^a-z0-9 ]", " ", s.lower().replace("&", "and")).split()

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
def fmt(h):
    hr, m = h["hour"], h.get("minute", 0)
    return f"{hr % 12 or 12}{':%02d' % m if m else ''}{'am' if hr < 12 else 'pm'}"
def hours(i):
    tt = (((i.get("work_time") or {}).get("work_hours")) or {}).get("timetable") or {}
    if not tt: return None
    return [{"day": d.title()[:3], "hours": ", ".join((f"{fmt(s['open'])} to {fmt(s['close'])}" if "close" in s else "Open 24 hours") for s in tt[d]) if tt.get(d) else "Closed"} for d in DAYS]

def classify(i):
    t, cat = i["title"], i.get("category") or ""
    status = (((i.get("work_time") or {}).get("work_hours")) or {}).get("current_status")
    dom = i.get("domain") or ""
    if status == "closed_forever": return "exclude", "permanently closed"
    if CHAIN.search(t): return "exclude", "chain"
    if re.search(r"chapbook cafe|butterfly house", t, re.I): return "exclude", "cafe or gift shop inside another listing"
    if CAMPUS.search(t) or CAMPUS_DOMAINS.search(dom): return "exclude", "campus/school store"
    if cat in NONSTORE_CATS: return "exclude", f"not a bookstore ({cat})"
    if RELIGIOUS.search(t) or cat in ("Christian book store", "Religious book store"): return "review", "religious bookstore"
    if cat == "Comic book store": return "include", "comic shop"
    if re.search(r"librar|publish|\bauthor\b|audio ?books|cash for books|we buy books|book club|series\b", t, re.I): return "review", "may not be a storefront"
    if cat in BOOK_CATS: return "include", ""
    if cat in ("Cafe", "Coffee shop", "Tea house") and re.search(r"book|novel|librar|chapter", t, re.I): return "include", "book cafe"
    if BOOKY.search(t): return "review", f"sells books, listed as {cat}"
    return "exclude", f"not mainly books ({cat})"

def typ(i):
    cats = [c.lower() for c in [i.get("category") or ""] + (i.get("additional_categories") or [])]
    used = "used book store" in cats or "second-hand book shop" in cats or "sells_goods_used" in json.dumps(i.get("attributes", {})) or "used" in i["title"].lower()
    new = "book store" in cats and "used" not in i["title"].lower()
    return "both" if used and new else ("used" if used else "new")

raw = json.load(open(RAW))
SWEEP = os.path.join(ROOT, "data/raw/maps_sweep.json")
if os.path.exists(SWEEP):
    have = {i["cid"] for i in raw}
    for m in json.load(open(SWEEP)):
        if m["cid"] in have: continue
        m = dict(m)
        m["work_time"] = {"work_hours": m.pop("work_hours", None) or {}}
        m["additional_categories"] = m.get("additional_categories") or []
        m["check_url"] = f"https://www.google.com/maps?cid={m['cid']}"
        raw.append(m)
rows = []
for i in raw:
    a = i.get("address_info") or {}
    if not i.get("latitude"): continue
    bucket, why = classify(i)
    status = (((i.get("work_time") or {}).get("work_hours")) or {}).get("current_status")
    url = re.sub(r"\?.*$", "", i["url"]) if i.get("url") else None
    rec = dict(id=i["cid"], slug=slug(i["title"]), name=i["title"], address=a.get("address"), city=a.get("city"), zip=a.get("zip"),
               region=region(i["latitude"], i["longitude"]), lat=i["latitude"], lng=i["longitude"], phone=i.get("phone"), website=url,
               type=typ(i), kind="comics" if (i.get("category") == "Comic book store") else "books", hours=hours(i), description=None,
               status="temporarily_closed" if status == "temporarily_closed" else "unverified",
               source="dataforseo", last_verified_at=None, claimed=False)
    rows.append(dict(bucket=bucket, reason=why, name=rec["name"], city=rec["city"], region=rec["region"], google_category=i.get("category"),
                     type=rec["type"], status=status or "", reviews=(i.get("rating") or {}).get("votes_count") or 0,
                     address=rec["address"], phone=rec["phone"] or "", website=rec["website"] or "", maps=i.get("check_url") or "", cid=i["cid"], _rec=rec))

# ABA cross-check
missing = []
if ABA:
    for line in open(ABA):
        if line.startswith("#") or "|" not in line: continue
        name, city = [x.strip() for x in line.split("|")]
        nm = set(norm(name)) - {"s"}
        cands = [r for r in rows if r["city"] and r["city"].lower().replace("saint", "st.")[:5] == city.lower().replace("saint", "st.")[:5]]
        def sc(r):
            rn = set(norm(r["name"])) - {"s"}
            overlap = len(nm & rn) / max(1, min(len(nm), len(rn)))
            return max(overlap, SequenceMatcher(None, " ".join(sorted(nm)), " ".join(sorted(rn))).ratio())
        best = max(cands, key=sc, default=None)
        if best and sc(best) >= 0.6:
            if best["bucket"] != "include" and not CAMPUS.search(name):
                best["reason"] += " | ABA member"
            best["aba"] = True
        else:
            missing.append((name, city))

# Few-review "Book store" listings are often authors or home businesses: hold for review unless ABA lists them.
for r in rows:
    if r["bucket"] == "include" and r["reviews"] < 5 and not r.get("aba"):
        r["bucket"], r["reason"] = "review", "under 5 Google reviews, may be an author or home business"
stores = [r["_rec"] for r in rows if r["bucket"] == "include"]
# Unique slugs per city
seen = {}
for s in stores:
    k = (s["region"], slug(s["city"]), s["slug"])
    if k in seen:
        seen[k] += 1; s["slug"] = f"{s['slug']}-{seen[k]}"
    else: seen[k] = 1
stores.sort(key=lambda s: (s["city"], s["name"]))
json.dump(stores, open(os.path.join(ROOT, "src/data/stores.json"), "w"), indent=2, ensure_ascii=False)

for r in rows:
    r.pop("_rec", None); r.pop("aba", None)
os.makedirs(OUTDIR, exist_ok=True)
order = {"include": 0, "review": 1, "exclude": 2}
rows = [r for r in rows if not (r["bucket"] == "exclude" and r["reason"].startswith(("not mainly books", "not a bookstore")) and not BOOKY.search(r["name"]))]
rows.sort(key=lambda r: (order[r["bucket"]], r["region"], r["city"] or "", r["name"]))
with open(os.path.join(OUTDIR, "michigan-bookstores-master.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(os.path.join(OUTDIR, "aba-members-not-in-google-pull.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["name", "city"]); w.writerows(missing)

from collections import Counter
print("buckets", Counter(r["bucket"] for r in rows))
print("site regions", Counter(s["region"] for s in stores))
print("review reasons", Counter(r["reason"].split(" |")[0].split(",")[0] for r in rows if r["bucket"] == "review"))
print("exclude reasons", Counter(r["reason"].split(" (")[0] for r in rows if r["bucket"] == "exclude"))
print("ABA missing", len(missing), missing)
