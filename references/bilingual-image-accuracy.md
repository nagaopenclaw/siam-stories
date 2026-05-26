# Bilingual Image Accuracy Check for Thai Landmarks

## Why This Exists

Pixabay and other stock photo sources return keyword-matched images that are frequently wrong for Thai landmarks. "Pata Pinklao" returns Spanish pork-leg photos ("pata" = pork leg in Spanish). "Hat Phala" returns digital nomad shots. The fix: require BOTH a Thai OR exact English landmark name in the image metadata, not just generic tags like "Thailand", "temple", "beach".

## Bilingual Name Map

For each landmark, define a set of accepted name variants:

```python
THAI_NAMES = {
    "slug": (
        ["English Canonical Name", "English Variant 1", "English Variant 2"],
        ["ชื่อไทยทางการ", "ชื่อไทยทั่วไป"]
    ),
}
```

Example entries:
```python
"grand_palace_bangkok": (["Grand Palace","Grand Palace Bangkok"], ["พระบรมมหาราชวัง"]),
"wat_arun": (["Wat Arun","Temple of Dawn Bangkok"], ["วัดอรุณ"]),
"si_thep": (["Si Thep","Si Thep Historical Park"], ["ศรีเทพ"]),
"ananta_samakhom": (["Ananta Samakhom Throne Hall"], ["พระที่นั่งอนันตสมาคม"]),
```

## Search Strategy (Priority Order)

For each landmark, execute queries and deduplicate results by URL:

1. **Query 1**: Exact English landmark name + province → `"Wat Pho Bangkok Thailand"`
2. **Query 2**: Thai landmark name → `"วัดโพธิ์"`
3. **Query 3**: English + Thai combined → `"Wat Pho วัดโพธิ์"`
4. **Query 4**: English landmark alone → `"Wat Pho"`

Source priority: Wikimedia Commons (category and search) → Pexels → Pixabay

## Accuracy Acceptance Rules

**ACCEPT** if the image's metadata (title, tags, description, page URL, category, filename) contains:

1. At least one Thai landmark name from the `THAI_NAMES` map — **OR** —
2. At least one exact English canonical name from the `THAI_NAMES` map — **OR** —
3. If the image comes from a **Wikimedia Commons structured category** for that exact place, accept without bilingual name check

**REJECT** if the only location references in metadata are:
- "Thailand" alone
- "Bangkok" alone  
- "temple" / "wat" / "beach" / "island" / "mountain" alone
- Province name alone without landmark name
- Generic travel keywords ("travel", "tourism", "asia", "country")

**Conflict terms**: Reject if metadata contains names of other countries:
`cambodia, angkor, laos, vietnam, myanmar, malaysia, indonesia, bali, singapore, philippines`

## Implementation

The check runs on image candidates BEFORE download, using available metadata fields from each API:

```python
def check_accuracy(img_meta, slug, display):
    text = ' '.join([img_meta.get('title',''), img_meta.get('tags',''),
                     img_meta.get('filename',''), img_meta.get('page','')]).lower()
    en_names, th_names = get_bilingual_names(slug, display)
    
    for name in en_names + th_names:
        name_lower = name.lower()
        words = [w for w in name_lower.split() if len(w) > 3]
        if len(words) >= 2:
            hits = sum(1 for w in words if w in text)
            if hits >= max(1, len(words) - 1):
                return True, f"matched: {name}"
    
    # Wikimedia Commons category match
    if img_meta.get('platform') == 'wikimedia':
        return True, "wikimedia category"
    
    return False, "no landmark name match"
```

## Limitations

- Many niche landmarks (obscure islands, specific forest ecologies) have NO stock photos that match either Thai or English names — these need manual sourcing or can reuse images from the parent landmark directory
- The `THAI_NAMES` map currently covers ~50 major landmarks. For landmarks without entries, the fallback checks `slug` key words and is less strict
- Thai names MUST be URL-encoded for API calls

## Reference Files

- `source_images_v2.py` — Full bilingual image sourcing script with accuracy checks, license manifests, dedup, quality filtering
- `bulk_images.py` — Faster single-language scraper (folder names + "Thailand") for initial batch fill, less strict

## Quick Test

```python
# Correct: Wat Pho in metadata
check_accuracy({'title':'Wat Pho Reclining Buddha Bangkok','tags':'wat pho,bangkok'}, 'wat_pho', '')
# → True, "matched: Wat Pho Bangkok"

# Generic: no landmark name
check_accuracy({'title':'Beautiful Buddha Statue','tags':'buddha,thailand,temple'}, 'wat_pho', '')
# → False, "no landmark name match"

# Thai: Thai name in tags
check_accuracy({'tags':'วัดอรุณ,bangkok','title':'Wat Arun temple'}, 'wat_arun', '')
# → True, "matched: Wat Arun"
```

## 2026-05-26 Update: Canonical Parent Mapping

For verbose story/UNESCO/ecology folders, do not search the literal full slug. Map to the canonical real place first, then copy or source from that canonical folder. Examples: `ayutthaya_*` -> `ayutthaya_historical_park`, `ban_chiang_*` -> `ban_chiang_archaeological_site`, `sukhothai_*` -> `sukhothai_historical_park`, `kaeng_krachan_*` -> `kaeng_krachan_forest_complex`, `dong_phayayen_*` -> `dong_phayayen_khao_yai_forest_complex`, and `ancient_town_of_si_thep*` -> `si_thep_historical_park`.

Reject images whose primary title/description is about food, restaurants, races, marathons, concerts, or unrelated people/events even if a Commons category contains the place name.
