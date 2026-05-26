# Bulk Image Sourcing Status ? Superseded Safety Note

The original bulk folder-name scraper is now considered a historical technique, not the default production policy. It produced high volume but allowed wrong-place and generic stock images into specific story folders.

Current rule: use `SKILL.md` Image Finder Standard first. Prefer canonical parent-folder mapping, Wikimedia/manifested sources, Thai/English exact-place checks, and quarantine of bad subjects. Never force-fill with generic attractive images.

---

# Bulk Image Sourcing — Folder-Name-as-Query Approach

## When to Use

All scenic directories in `Thai_Landmarks_Assets/{slug}/` need 8-12 images each. Many have sub-8 counts due to niche/verbose slug names (e.g., `ayutthaya_cosmopolitan_urban_scale_14th_18th`).

## Core Principle

**Use the folder name (slug) directly as the Pixabay/Wikimedia search query** with "Thailand" appended. Do NOT use the sheet's display name or the content_title separately — the raw slug, cleaned of underscores and trimmed, produces the best results for both APIs.

## Source Priority

1. **Wikimedia Commons category search** — most accurate for Thai landmarks with dedicated Wikipedia categories
2. **Wikimedia Commons full-text search** — broader but still high-quality
3. **Pixabay API** — good backup for well-known landmarks

## Technique

```python
# Convert slug to query by removing underscores
query = slug.replace('_', ' ').strip() + " Thailand"
# Remove verbose academic prefixes
name = re.sub(r'\b(ancient_town_of|and_associated|morphology|...)\b', '', name, flags=re.I)
# Trim to ~50 chars
if len(name) > 50:
    name = ' '.join(name.split()[:3])
```

## Parallel Execution

Use `ThreadPoolExecutor(max_workers=8)` for downloading. Each landmark gets processed in its own thread:
1. Skip if already has 8+ images
2. Try Wikimedia category search (most accurate)
3. Try Pixabay with same query
4. Try Wikimedia search as last resort

Output: The `bulk_images.py` script at `/opt/data/workspace/Thai_Travel_Shorts/`.

## Results (2026-05-26 run)

- 7550 total images downloaded (was 1849 before)
- 679/689 dirs with 8+ images (was 159 before)
- ~8 min runtime with 8 parallel workers

## Pitfalls

- **Pixabay slug queries**: underscore-separated slugs return 0 results. Always replace underscores with spaces.
- **Display names don't help**: The sheet's hook-driven display names (e.g., "Three Out of Every Four Large Mammals in One Place") are terrible search queries. The raw folder name with "Thailand" appended works better.
- **Obscure landmarks**: Some specific sub-locations (e.g., specific bays on islands, exact forest strata names) will never have stock photos. Accept 0 results and move on — they're too niche.
- **Rate limiting**: Both APIs have rate limits. Use 0.3-1s delay between searches and 8 max concurrent workers.
- **License manifests**: Write a manifest CSV per landmark with creator, license, source_url for each downloaded file. Mark all new files as `verified=FALSE` for manual review.