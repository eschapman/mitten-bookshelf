# Mitten Bookshelf

A directory of every independent bookstore in Michigan. Tier 1: static Astro site on Netlify.

## Run it

```
npm install
npm run dev     # http://localhost:4321
npm run build   # outputs dist/
```

## Data

- `src/data/stores.json`: one record per store (fields follow the Store model in the website plan).
- `src/data/regions.json`: the six regions and their intro copy.
- `scripts/build_seed.py`: turns a DataForSEO business-listings export into `stores.json`.

Every seeded store starts as `status: "unverified"` with `last_verified_at: null`. Store pages say so until someone checks the listing.

## URLs

`/region/` → `/region/city/` → `/region/city/store/`, plus `/regions/`, `/about/`, `/submit/`.

## Forms

"Report a change", "Claim waitlist" and "Add a store" use Netlify Forms. Submissions show up in the Netlify dashboard under Forms.
