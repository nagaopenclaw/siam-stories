# Wikimedia Commons Sourcing for Thai Landmarks

## Why Wikimedia Commons Over Pixabay

Pixabay returns generic stock photos that frequently match wrong countries (Angkor Wat for Thai temples, Balinese beaches for Thai islands). Wikimedia Commons images are community-categorized with specific monument/park/city categories, making place accuracy far higher.

Proven result: 15/17 early slugs sourced 12 images each from Wikimedia alone. Only 2 failed (long compound slugs).

## API Pattern

### 1. Text Search
```
GET https://commons.wikimedia.org/w/api.php
  action=query
  list=search
  srsearch={landmark name} {province} Thailand
  srnamespace=6  (File: namespace only)
  srlimit=30-40
  format=json
```

### 2. Category Search (higher accuracy)
```
GET https://commons.wikimedia.org/w/api.php
  action=query
  list=categorymembers
  cmtitle=Category:{Landmark_Name}
  cmtype=file
  cmlimit=30
  format=json
```

Category search returns the most accurate results because images are explicitly categorized under the landmark.

### 3. Image Info + License Check
```
GET https://commons.wikimedia.org/w/api.php
  action=query
  titles=File:Example.jpg|File:Other.jpg
  prop=imageinfo
  iiprop=url|extmetadata|size|mime
  iiurlwidth=1920  (request 1920px thumbnail)
  format=json
```

Returns `thumburl` (download URL), license info, creator, description.

### License Filtering
- **Accept**: CC-BY, CC-BY-SA, CC0, Public Domain, Pixabay License
- **Block**: All rights reserved, Unknown, non-free, Fair use, ND (no-derivatives), NC (non-commercial)

### Place Verification
Extract `ImageDescription` from `extmetadata` + file title. Run must_terms/conflict_terms check on combined text.

## Batch Sourcing Flow

1. For each slug → derive readable name from slug (replace `_` with space, title case)
2. Query Wikimedia: text search + category search
3. Deduplicate by URL
4. Place-check each candidate against must_terms
5. Download accepted candidates (skip if <5KB)
6. If count < 8: Pixabay fallback with same place checks
7. Write manifest CSV + manual review queue

## Pitfalls

- **Long compound slugs** like `kaeng_krachan_2021_inscription_irreplaceable_top500` return 0 Wikimedia results. Use the readable name (`Kaeng Krachan`) instead.
- **Rate limiting**: Add 0.2-0.3s delay between API calls. Wikimedia API is rate-limited.
- **NC/ND licenses**: Wikimedia has many NC and ND licensed images. Filter these out — they cannot be used in monetized YouTube videos.
- **SVG maps/diagrams**: Filter `image/svg+xml` mime type — these are maps, not photos.
- **User-Agent required**: Wikimedia API requires a meaningful User-Agent header or returns 403.
- **Pixabay slug format**: Pixabay search queries MUST use spaces not underscores. `slug.replace('_', ' ')` before querying.

## Rate Estimate

~1 minute per landmark with Wikimedia + Pixabay. 521 landmarks ≈ 8-9 hours.

## File References

Working batch sourcing script: `/tmp/source_all_scenic.py` (generated per-session from sheet data + this technique)
Skill's `scripts/source_scenic.py`: Pixabay-only strict sourcing (user-maintained)
