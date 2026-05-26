# Batch Scenic Image Sourcing — Parallel Technique

## Performance

Sequential (1 worker): ~1.5 min/landmark → estimated 8-9 hours for 521 slugs.
Parallel (20 workers, ThreadPoolExecutor): 21 minutes for 367 slugs → **~25x faster**.

Results: 5,528 images across 526 folders. 87% pass rate (457/526 slugs with >=8 images).

## Architecture

```python
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

print_lock = threading.Lock()
manifest_lock = threading.Lock()  # CSV writes are NOT thread-safe

WORKERS = 20

with ThreadPoolExecutor(max_workers=WORKERS) as pool:
    futures = {pool.submit(source_one, cfg): cfg for cfg in todo}
    for fut in as_completed(futures):
        slug, count, passed = fut.result()
        # ... log progress
```

## Key Threading Rules

1. **Lock manifest writes** — CSV append is not atomic. Use `manifest_lock` for all `append_manifest()` and `add_review()` calls.
2. **Lock stdout** — interleaved print output is unreadable. Use `print_lock`.
3. **Each worker is independent** — no shared mutable state except counters (use atomic ops or lock).
4. **Rate limit per-worker** — each worker does `time.sleep(0.2)` between API calls, so 20 workers = ~100 req/s sustained. Wikimedia API handles this fine.

## Wikimedia Commons vs Pixabay

Wikimedia Commons is the PRIMARY source for scenic images because:
- Community-tagged with specific categories (e.g., `Category:Wat_Arun`)
- Place-verified metadata in title + description
- High-resolution originals (query with `iiurlwidth=1920`)
- Free licenses (CC-BY, CC-BY-SA, Public Domain) — YouTube-monetizable

Pixabay is FALLBACK because:
- Generic results often mismatch the actual Thai landmark
- Tags are user-generated and unreliable for place verification
- Requires strict `must_terms` + `conflict_terms` filtering (see `scripts/source_scenic.py`)

## Failure Patterns (64/367 failed)

Common reasons for <8 images:
1. **Very long UNESCO slugs** — e.g., `thungyai_regional_wildlife_representation_profile` — Wikimedia has no matching category
2. **Generic city names** — `roi_et_city`, `chachoengsao_city` — too broad, Pixabay returns random cities
3. **Obscure locations** — `pha_mu_waterfall`, `hat_kung_wiman` — no coverage on either platform
4. **Festival/event names** — `loy_krathong_yi_peng` — no static scenic images

For these, manual sourcing or alternate query terms are needed.
