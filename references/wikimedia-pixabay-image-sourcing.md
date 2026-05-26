# Wikimedia Commons → Pixabay Multi-Source Image Sourcing

## Source Priority

1. **Wikimedia Commons** (primary) — category search by slug name, then API search by landmark name + "Thailand". Most accurate for niche Thai landmarks because photos are tagged with specific monument/park/city categories (not generic stock tags). Returns 5-10 real photos of the exact place.

2. **Pixabay** (fallback) — only when Wikimedia returns <8 results. Uses the display name or an extracted readable name as query.

## Search Strategy by Source

### Wikimedia Commons

Two search strategies in order:

1. **Category search** (most accurate):
   `https://commons.wikimedia.org/w/api.php?action=query&list=categorymembers&cmtitle=Category:{slug_title}&format=json&cmlimit=10&cmtype=file`
   - Slug title = `slug.replace('_', ' ').title().replace(' ', '_')`
   - Example: `si_thep` → `Si_Thep` → matches `Category:Si_Thep`

2. **API search** (broader fallback):
   `https://commons.wikimedia.org/w/api.php?action=query&list=search&srsearch={query}+Thailand&format=json&srlimit=10&srnamespace=6`
   - Search namespace 6 = file namespace
   - File URLs: `https://commons.wikimedia.org/wiki/Special:FilePath/{filename}`

### Pixabay

`https://pixabay.com/api/?key={API_KEY}&q={query}&per_page=N&safesearch=true&image_type=photo`

- **Must use `largeImageURL`** from the API response, NOT `webformatURL` (returns 403)
- Use readable display name as query, not underscore-separated slugs (which return 0 results)

## Query Construction

```python
def extract_query(slug, display=""):
    # Check known landmark mapping first
    for key, q in LANDMARK_QUERIES.items():
        if key in slug.lower():
            return q
    # Fallback: strip hook text from display name
    if display and '—' in display:
        cleaned = display.rsplit('—', 1)[-1].strip() + " Thailand"
        if len(cleaned) > 10: return cleaned
    # Last resort: slug to readable name
    return slug.replace('_', ' ').title() + " Thailand"
```

## Known Landmark Query Map

Many slugs are verbose academic descriptions (e.g., `ayutthaya_1991_inscription_and_city_morphology`). These need manual query mapping for ~50 key Thai landmarks: Si Thep, Ayutthaya, Sukhothai, Grand Palace, Wat Arun, Wat Pho, Koh Samui, Phi Phi, Chiang Mai, etc.

## Parallel Batch Processing

```python
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(source_landmark, s): s for s in batch}
```

8 workers process ~20-30 landmarks per minute. Each worker: Wikimedia category → Wikimedia search → Pixabay. Rate limit: 1s pause between batches.

## License Manifests

Each downloaded file gets a row in `Thai_Landmarks_Assets/_license_manifests/{slug}_manifest.csv`:
`local_file,source_url,creator,license,downloaded_at,verified`

Always flag as `verified: FALSE` for manual review.
