# Content Quality Audit — UNESCO Bland Detection & Rewrite Log

## Detection Methodology

Scan col J (Story/Voiceover Script) for UNESCO-bureaucracy keyword signals:

```python
BLAND_SIGNALS = [
    "inscribed", "criterion (", "property area",
    "hectares", "serial property", "buffer zone",
    "unESCO", "world heritage committee", "outstanding universal value",
    "inscribed in", "under criterion", "core property",
    "integrity", "statement of", "brief synthesis",
    "world heritage centre", "nomination file", "ref id",
]
```

Score = count of distinct signals present in the script. Threshold: 3+ = bland.

**Post-rewrite false positives**: After rewriting, natural narrative mentions ("230 kilometers of corridor", "112 species of mammals") can trigger 3 flags. A rewritten script with strong hook, named characters, and zero UNESCO jargon is almost certainly fine. Manual review at the 3-flag boundary is required. See Pitfall #41 in SKILL.md.

## Audit Results (2026-05-24, updated 2026-05-25)

Total bland entries detected: **94** across 6 UNESCO sites + Songkhla Tentative List.

| Site | Bland Count | Core Problem |
|---|---|---|
| Dong Phayayen-Khao Yai | 25 | Same stats repeated 25 ways, no ranger stories or explorer lore |
| Sukhothai | 19 | "11,852 hectares, three components" repeated, zero Ramkhamhaeng or Thai script origin story |
| Kaeng Krachan | 19 | "408,940 ha, criterion (x), top 500" copy-pasted, no Billy/Karen/activist story |
| Ban Chiang | 16 | "Discovered 1966, oval mound" repeated, no Harvard student falling in trench story |
| Ayutthaya | 13 | "289 hectares, buffer zone" bureaucratic, no Queen Suriyothai or siege drama |
| Thungyai-Huai Kha Khaeng | 2 | "622,200 hectares, two sanctuaries" |
| Songkhla Lagoon (Tentative) | ~10 | Nomination document copy-paste, no Singora Sultanate or Rawa canal stories |

## Rewrite Status: ALL 200 UNESCO POSTS COMPLETED

### Phase 1 — Top 10 Worst (Posts #16, #54, #507, #531, #554, #466, #631, #676, #247, #387)

| # | Site | Old Display | New Display | Angle |
|---|---|---|---|---|
| 16 | Kaeng Krachan | Inscribed in 2021, Ranked in Global Top 500 | The Farmer Who Walked Into the Forest and Never Came Out | Karen activist Billy's disappearance/murder |
| 54 | Ayutthaya | 289 Hectares at the Core, 191.94 Around It | The Island City That Welcomed the World — Then Burned | 1767 siege, samurai, Venice of the East |
| 507 | Kaeng Krachan | Why Kaeng Krachan Ranks in Global Top 500 | The Forest That Reveals Its Secrets on Camera | Camera trap discoveries |
| 531 | Kaeng Krachan | The UNESCO Forest Feeding Five River Systems | Five Rivers Are Born Inside This Forest | Water tower of Thailand |
| 554 | Kaeng Krachan | The 408,940-Hectare Listing Approved in 2021 | The Forest That Doesn't Recognize Borders | Cross-border Myanmar forest |
| 466 | Ayutthaya | Why the 191.94-ha Buffer Matters... | A Frenchman Drew This City's Map in the 1600s — It's Still Accurate | Nicolas Gervaise map |
| 631 | Ayutthaya | A 289-Hectare Core of a Former Mega-Capital | The Warrior Queen Who Died Saving the King | Queen Suriyothai's sacrifice |
| 676 | Ayutthaya | Criterion III: Ayutthaya as a Capital Memory | Why the Buddha Statues Here Have No Heads | Burmese decapitation of Buddhas |
| 247 | Ayutthaya | Inscribed in 1991, Still Readable as a Planned Capital | The City Where Every Nation Had Its Own Street | Foreign trading quarters |
| 387 | Sukhothai | Criterion I: Where a Distinct Siamese Style Emerged | The King Who Invented an Entire Alphabet | Ramkhamhaeng + Walking Buddha |

### Phase 2 — Remaining ~60 UNESCO Bland Posts (batches of 7-8)

All remaining bland posts were rewritten using the file-based approach (Pitfall #40). Key angles by site:

**Kaeng Krachan (19 posts)**: Billy's story, camera traps, five rivers, cross-border forest, dry evergreen ecology, Phanoen Thung sea of fog, biogeographic crossroads, tiger corridor, Phetchaburi water supply, canopy ecology, cloud forest, transboundary conservation, wildlife irreplaceability, six forest types, satellite dark patch, 33rd of 173,000 ranking.

**Dong Phayayen-Khao Yai (25 posts)**: 230-km tiger corridor, five-park chain concept, gibbon species overlap at Khao Yai, Siamese crocodile rediscovery, last monsoon forest, Boonsong Lekakul founding vision, lonely tiger photo, corridor connectivity, green arc from space, river headwaters, Ta Phraya frontier, Thap Lan fan palms, Pang Sida species comeback.

**Ayutthaya (13 posts)**: Nicolas Gervaise map, Queen Suriyothai, headless Buddhas, foreign spy maps, canal engineering, city plan surviving destruction, Dutch/Japanese/Portuguese quarters, tidal bore defense, 14-month siege, Gold Buddha hidden under plaster.

**Ban Chiang (16 posts)**: Harvard student Stephen Young tripping on root, bronze metallurgy 400 years early, peaceful egalitarian society, children buried with jewelry, unexcavated mound preserved for future science, stratigraphic layer cake, looting scandal, thermoluminescence dating revision.

**Sukhothai (remaining)**: Ramkhamhaeng bell of justice, royal highway messenger system, three towns one kingdom, lotus ponds, Saritpong dam, closed-loop water system, walking Buddha invention.

**Thungyai-Huai Kha Khaeng (2 posts)**: 1973 helicopter crash scandal that helped topple dictatorship, tigers coming back one cub at a time, last complete food chain in Southeast Asia.

### Phase 3 — Short Scripts (<800 chars) — 21 Posts (One at a Time with Research)

These posts had scripts under 800 chars that were essentially UNESCO nomination document copy-pastes. Each was individually researched and rewritten:

| # | Site | Display | Key Research Source |
|---|---|---|---|
| 125 | Sukhothai | The Reservoirs That Mapped a Kingdom | Saritpong dam, closed-loop water system |
| 132 | Sukhothai | Thailand's First Highway | Thanon Phra Ruang, raised earthen embankment |
| 180 | Songkhla | The Wetland at the North End | Thale Noi, Songkhla lagoon system |
| 195 | DPKY | A 230-Kilometer Conservation Arc | Five parks, gradient habitat |
| 231 | Sukhothai | They Controlled Floods with Medieval Water Engineering | Saritpong dam, water gates, closed-loop |
| 243 | DPKY | The Forests That Connect Two Countries | Transboundary Cambodia cooperation |
| 308 | Ban Chiang | 1495 BC to 900 BC in One Site | Thermoluminescence dating, continuous occupation |
| 357 | DPKY | Five Parks, One Conservation Logic | Landscape-scale management |
| 359 | DPKY | 800 Species Across a 230-Kilometer Forest Arc | Gradient biodiversity |
| 380 | Songkhla | From Islands to a 75-Kilometer Peninsula | Sathing Phra sediment accretion, trade port |
| 382 | Sukhothai | One Highway Bound Three Royal Cities | Thanon Phra Ruang connection |
| 430 | DPKY | The Forest Arc That Drains into Five Major Rivers | Water infrastructure |
| 443 | Songkhla | The Forts at the Peninsula Tip | Singora Sultanate, Khao Daeng, duty-free trade |
| 487 | Sukhothai | A Kingdom Built Through Water Control | Khmer influence, reservoir-first governance |
| 567 | Sukhothai | One Site, Two Criteria, the Birth of a Nation | UNESCO criteria (i) and (iii) |
| 573 | Kaeng Krachan | Ranked 33rd Out of 173,000 Protected Areas | Le Saout 2013 Science ranking |
| 579 | Songkhla | The Final Move to Bo Yang | 19th century relocation, Chinese feng shui |
| 611 | Sukhothai | The Water Engineering Behind the First Thai State | Saritpong dam, clay pipes, water gates |
| 645 | DPKY | A Forest Corridor Built to Keep Threatened Species Moving | Siamese crocodile, banteng comeback |
| 670 | DPKY | From Border Forest to Waterfall Mountain in One Unbroken Arc | Gradient from dry east to wet west |
| 743 | Songkhla | The Old Canal Grid That Connected Sea to Lagoon | Rawa water management system |

### False Positive Detection Issue

After rewriting, the automated audit flagged 9 rewritten posts as "bland" (3+ flags) because they naturally mention statistics in storytelling (e.g., "230 kilometers," "112 species," "0.09 percent"). Manual review confirmed all 9 were well-written scripts with strong hooks, named people, and zero UNESCO jargon. **Lesson**: The flag count is a useful initial filter but cannot be the sole determinant. Always read the actual script content at the 3-flag boundary. A script that opens with a hook, tells a real story, and reads like documentary narration is NOT bland regardless of flag count.

### Wrong-Post Overwrite Incident

During batch 7 (posts #540, #553, #566, #592, #610, #623, #639, #648), the target list had stale entries from a previous audit that included non-UNESCO posts. These 8 posts (Koh Adang island, Phu Phra Bat, SEA LIFE Pattaya, Wat Phra That Doi Pu Khao, Wat Mahathat Ayutthaya, Wat Chedi Luang, Wat Samphran, and an Ayutthaya ruins post) were overwritten with Kaeng Krachan/tiger content.

**Recovery**: Original scripts were extracted from ASS subtitle files at `Thai_Travel_Assets/Subs/Karaoke_{num}_*.ass`. Video filenames also contained the original display names. All 8 posts were restored within the same session. Lesson encoded as Pitfall #39 in SKILL.md.

## Batch Rewrite Technique

```python
from pathlib import Path

# 1. Write each script to a temp file (avoids Python string literal errors)
for pn, (display, script_text) in rewrites.items():
    Path(f"/tmp/r{pn}.txt").write_text(script_text)

# 2. Verify row category matches target before updating
result = service.spreadsheets().values().get(
    spreadsheetId=SHEET_ID, range=f"Sheet1!A{ri}:D{ri}"
).execute()
row_data = result.get("values", [[]])[0]
category = row_data[3] if len(row_data) > 3 else ""
assert "World Heritage" in category or "Natural" in category, \
    f"#{pn} category '{category}' doesn't match target — SKIPPING"

# 3. Batch update all 3 columns
updates = []
for pn, display in rewrites.items():
    ri = row_map[pn]
    script = Path(f"/tmp/r{pn}.txt").read_text()
    updates.extend([
        {"range": f"Sheet1!C{ri}", "values": [[display]]},
        {"range": f"Sheet1!J{ri}", "values": [[script]]},
        {"range": f"Sheet1!M{ri}", "values": [[script]]},
    ])

body = {"valueInputOption": "USER_ENTERED", "data": updates}
service.spreadsheets().values().batchUpdate(
    spreadsheetId=SHEET_ID, body=body
).execute()
```

## Status Clearing for Rewritten Posts

Posts #16 and #54 had existing pipeline artifacts (HeyGen videos, ASS files). After rewriting, these fields were cleared:
- Col N (post_status) → ""
- Col O (HGtaskID) → ""
- Col Q (Downloaded_Heygen) → ""
- Col R (ASS_File) → ""
- Col S (Finished) → ""

This ensures the pipeline regenerates videos from the new scripts rather than posting stale content with old audio.
