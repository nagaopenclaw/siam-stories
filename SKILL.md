---
name: siam-stories
description: "End-to-end pipeline for Thai travel short videos — script writing, asset sourcing, HeyGen TTS download, Google Sheet tracking, thumbnail generation, YouTube upload, music sourcing, and batch creation of 1000+ entries."
version: "2.17.0"
last-updated: "2026-05-26"
author: Hermes Agent
tags: [thai-travel, shorts, video-pipeline, heygen, assembly, google-sheets, tiktok, youtube, thumbnails, facebook, instagram]
related_skills:
  - travel-short-video — Gold-standard video assembly template (templates/make_video.py). ALWAYS consult this before rendering.
  - tiktok-playwright-upload — TikTok upload via Playwright (umbrella skill, governs Step 9)
  - heygen-download-ass — Download Heygen videos + generate ASS karaoke
  - youtube-short-thumbnail — Batch thumbnail generation with cover-crop
  - postiz-public-api — Facebook & Instagram posting via Postiz Public API (governs Step 11)
---

# Siam Stories — Video Assembly Pipeline

## Overview

Produces 1080×1920 portrait travel-short videos from source ingredients tracked in a Google Sheet. Each final video combines:
- Scenic images + Pixabay topic images with Ken Burns crossfade
- HeyGen AI avatar presenter (circular cropped, bottom-right)
- ASS karaoke subtitles
- Background music (genre-matched)
- HiNative/AIGC avatar voiceover

**Assembly authority**: The gold standard assembly is `templates/make_video.py` in the `travel-short-video` skill. Every final video must use that structure. See Step 6 for the full specification.

## Image Finder Standard (Locked)

This section is authoritative for scenic/topic image sourcing quality.

Primary requirements:
- Every active image in `Thai_Landmarks_Assets/{landmark_id}` must be defensibly related to that exact Thai place or to its approved canonical parent place.
- Image sourcing is fail-closed: uncertain location, uncertain license, weak metadata, or merely pretty generic stock means skip.
- Empty is better than wrong. Do not force-fill obscure folders with unrelated beaches, food, city streets, event photos, or generic Thailand filler.
- Never copy `_quarantine*` folders into production/n8n assets.
- Image sourcing must write/update manifests under `Thai_Landmarks_Assets_license_manifests/` or the equivalent production manifest folder.
- New downloads should remain auditable by source URL, page URL, author, license, verification note, and canonical mapping.

Preferred production paths:
- Local project: `E:\Obsidian_Vaults\Openclaw\Thai_Travel_Shorts\Thai_Landmarks_Assets`
- n8n Windows mount: `H:\my-n8n\Siam-Stories\Thai_Landmarks_Assets`
- n8n Docker path: `/files/.n8n/Siam-Stories/Thai_Landmarks_Assets`

Canonical story-folder mapping:
- `ayutthaya_*` -> `ayutthaya_historical_park`
- `ban_chiang_*` -> `ban_chiang_archaeological_site`
- `sukhothai_*` -> `sukhothai_historical_park`
- `kaeng_krachan_*` -> `kaeng_krachan_forest_complex`
- `dong_phayayen_*` -> `dong_phayayen_khao_yai_forest_complex`
- `ancient_town_of_si_thep*` -> `si_thep_historical_park`
- For other abstract/academic slugs, prefer a verified parent landmark folder over literal phrase search.

Source priority:
1. Locally audited canonical folder copy when the target is a story variant.
2. `landmarks_index.json` entries with source metadata.
3. Wikimedia Commons exact/canonical search with monetization-safe license metadata.
4. Pexels/Pixabay only when metadata clearly names the exact place and license allows commercial YouTube use.
5. Thai-language search terms for English name collisions or low-coverage places.

Reject these even if the location appears in a category:
- Food, restaurants, noodles, fried rice, cafes, food courts.
- Races, marathons, runners, concerts, unrelated events.
- Generic beaches/cities/temples/people where the exact place is not named.
- Cross-country conflicts such as Cambodia/Angkor, Bali/Indonesia, Laos, Vietnam, Myanmar, Malaysia, Singapore, Philippines unless the place truly requires that term.

Current safe helper:
- `refill_landmark_assets_safe.py` in the workspace root. It maps story folders to canonical places, uses Commons/license metadata, blocks common wrong subjects, writes manifests, and leaves hard cases short.

Production sync after local refill:

```powershell
robocopy E:\Obsidian_Vaults\Openclaw\Thai_Travel_Shorts\Thai_Landmarks_Assets H:\my-n8n\Siam-Stories\Thai_Landmarks_Assets *.jpg *.jpeg *.png *.webp /E /MT:16 /R:2 /W:2 /XD E:\Obsidian_Vaults\Openclaw\Thai_Travel_Shorts\Thai_Landmarks_Assets\_quarantine*
```

Execution/reference files:
- `scripts/source_scenic.py` ? strict scenic image sourcing (Wikimedia Commons primary, Pixabay fallback with place checks)
- `scripts/source_images_v2.py` ? bilingual image sourcer with Thai+English accuracy checks
- `scripts/source_topic.py` ? strict topic image sourcing
- `references/image-licensing-youtube.md` ? license and monetization policy
- `references/wikimedia-commons-sourcing.md` ? Wikimedia Commons primary sourcing technique
- `references/bilingual-image-accuracy.md` ? Thai/English accuracy checks and collision handling
- `references/bulk-image-sourcing.md` ? historical note only; do not use its old unverified bulk-fill policy without the safe canonical/audit rules above

## Avatar Gold Standard (Locked)

This section is authoritative for circular avatar crop and placement. It supersedes older trial docs.

Reference: `references/avatar-gold-standard-2026-05-24.md`

Required ffmpeg chain (in order):
- `scale=421:749`
- `crop=324:324:49:163`
- `scale=277:277`
- circular alpha mask with radius `138` (or `pip_size//2` when parameterized)

Required placement on 1080x1920 canvas:
- right margin: `108` px (10% of width)
- bottom margin: `222` px (raised by 10% of full height from prior baseline)
- overlay expression: `overlay=1080-pip_size-108:1920-pip_size-222`

## ASS Subtitle Gold Standard (Locked)

This section is authoritative for final burned subtitles in Siam Stories renders.

Required ASS rewrite before ffmpeg render:
- Force `Style: Default` font size to `36`.
- Force every `Dialogue:` line to `MarginL=60`, `MarginR=60`, `MarginV=512`.
- Preserve karaoke timing tags such as `{\kf...}` exactly.
- Normalize English karaoke text so visible words have spaces between them. HeyGen ASS often emits `{\\kf12}Before{\\kf10}Bangkok`; render code must rewrite this as `{\\kf12}Before {\\kf10}Bangkok ` or equivalent without changing the `{\kf...}` timings.
- Ensure script info has `PlayResX: 720`, `PlayResY: 1280`, and `ScaledBorderAndShadow: yes` when normalizing older HeyGen ASS files.

Required render order:
- Build scenic background.
- Overlay circular avatar PIP.
- Burn ASS subtitles after avatar overlay: `[v_pip]ass=...[v_out]`.

n8n/Linux path note:
- Prefer a temporary ASS file under `/files/.n8n/Siam-Stories/_tmp_render/`.
- Escape ffmpeg ASS paths with forward slashes, escaped colons, and escaped single quotes.

Do not use the raw HeyGen ASS at final render time unless it has already been rewritten to this spec.

## Video Rendering — ASS Subtitle Matching (Critical)

### The Problem

ASS subtitle files and HeyGen videos may have different naming conventions:
- HeyGen: `1_Grand Palace  Wat Phra Kaew_TTS.mp4` (uses "nice" display names)
- Old ASS: `Karaoke_100_Wat Chiang Man_...ass` (uses different post numbers)
- Scenic: `grand_palace_bangkok` (uses slug format)

### The Solution

1. **Match by exact post number prefix**: `f.startswith(f"{post_num}_")` — this prevents `10_` from matching `100_` or `11_`
2. **When multiple HeyGen files share a post number**, pick the one with best landmark name overlap with the ASS filename
3. **Find scenic directory from HeyGen filename** by word overlap (≥2 shared words), not by lid parameter
4. **Back up old ASS files** before regenerating: `cp Subs/*.ass Subs_OLD/`

### ASS Regeneration (When V1 API Unavailable)

When HeyGen V1 API cookies expire, regenerate ASS from the sheet's `TTS_Script_TH` column:
- Split script into sentences, group into ~5 segments
- Distribute timing proportionally by character count
- Use `PlayResX: 1080, PlayResY: 1920, FontSize: 54`
- Name files as `Karaoke_{HeyGen_filename}.ass`

See `travel-short-video/references/ass-regeneration-from-script.md` for full details.

### Batch Render Command

```bash
cd /opt/data/workspace/Thai_Travel_Shorts
# v4: Uses sheet content_title (col B) for scenic dir, display_name (col C) for HeyGen/ASS naming
python3 batch_rerender_v4.py 2>&1
```

Each video takes ~1-3 minutes with NVENC. Track progress: `ls Thai_Travel_Videos_Final/*.mp4 | wc -l`

**Sheet column requirements for batch render:**
- `content_title` (col B): scenic directory slug (e.g., `grand_palace_bangkok`) — finds images
- `Display Name` (col C): human-readable name — matches HeyGen/ASS filenames
- Post number (col A): sequential number — matches file prefixes

The renderer reads the sheet directly via Google Sheets API, builds a mapping of post_number → content_title, then for each HeyGen file finds the matching scenic directory and ASS file.

## Change Control (Mandatory)

Do not change avatar crop/scale/position constants without explicit user confirmation in the active session.

Before any change to avatar spec, ask this exact question and wait for a direct yes/no:
- `Do you want to change the Siam Stories avatar GOLD STANDARD spec (scale=421:749, crop=324:324:49:163, pip_size=277, right_margin=108, bottom_margin=222)?`

If user does not explicitly approve:
- keep the current gold standard unchanged
- proceed with render/re-render using locked values above

If user approves:
- record the new values in:
  - `travel-short-video/templates/make_video.py`
  - `siam-stories/references/avatar-gold-standard-2026-05-24.md`
  - this `SKILL.md` section

See `references/sheet-columns.md`, `references/caption-patterns.md`, `references/google-sheets-access.md` (OAuth credentials, gspread connection pattern, batch update pattern for col T), `references/poster-run-pitfalls-2026-05-26.md` (cron poster run pitfalls: column name mismatch, client secret key, postiz W+X auto-write, cookie update, YouTube quota), `references/daily-upload-cron.md`, `references/upload-architecture.md`, `references/single-post-orchestration.md` (4-platform posting sequence, selection logic, error handling), `references/social-poster-loop-architecture.md` (v4: per-platform targeting, col S skip, NVENC transcode, persistent cookie profile, playwright-extra stealth with 14 evasions, xvfb fallback, headless-first strategy), `references/poster-loop-audit-2026-05-24.md` (second-pass audit: UA mismatch bug, thumbnail col mismatch, response.text() race, headless-shell headed-mode limitation, post button guard), `references/tiktok-upload-flow.md`, `references/tiktok-upload-troubleshooting.md`, `references/tiktok-har-performance-analysis.md`, `references/thai-tts-writing.md`, `references/sheet-audit.md`, `references/content-quality-audit.md`, `references/image-licensing-youtube.md` (includes batch rewrite technique, wrong-post recovery, status clearing workflow, and image licensing + YouTube monetization rules), `references/heygen-download-api.md` + `references/heygen-v1-word-timing.md` (HeyGen download + ASS word timing + script-text fallback), `references/unesco-site-research.md` (historical facts, key figures, and site details for all UNESCO sites covered in the sheet), `references/ffmpeg-filter-complex-pitfall.md` (CRITICAL: ffmpeg 7.1.4 filter_complex_script bug, working batch assembly pattern, image count limits)

## Sheet Structure (Sheet1 tab)

**Poster loop sheet**: `14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc` (used by `siam_social_poster_loop.py`).

See `references/batch-sourcing-technique.md` for parallel sourcing architecture (20-worker ThreadPoolExecutor, 21 min for 521 slugs).\nSee `references/wikimedia-pixabay-image-sourcing.md` for the multi-source image scraper (8-worker parallel, Wikimedia Commons → Pixabay fallback, license manifests, place-term verification).\nSee `references/bilingual-image-accuracy.md` for the Thai/English bilingual accuracy check methodology with rejection rules for generic-only metadata.\nSee `references/bulk-image-sourcing.md` for the folder-name-as-query approach (7550 images across 689 dirs, Wikimedia Commons → Pixabay priority).
See `references/yt-audio-library-scraper.md` for downloading music tracks by genre from YouTube Audio Library via yt-dlp (765 tracks across 8 genres, 287 curated).
See `references/sheet-columns.md` for the full column map.

### Col S (Finished) — Populated by Separate Automation

Col S (finished video path) is filled by a separate automation. The poster loop (`siam_social_poster_loop.py`) v4 automatically skips rows where col S is empty — no manual intervention needed. When the path-filler adds paths, the poster picks them up on the next cycle.

Quick reference:
| Col | Header | Description |
|-----|--------|-------------|
| Q | Downloaded_Heygen | Full path to HeyGen MP4 — matched by post_number prefix |
| R | ASS_File | Full path to ASS — matched by `Karaoke_{num}_` prefix |
| S | Finished | Full path to final MP4 |
| T | Caption (Social Media) | Generated social copy |
| U | TikTok_URL | TikTok video URL (populated after successful post) |
| V | YouTube_URL | `https://www.youtube.com/watch?v={id}` |
| W | Facebook_URL | Postiz post ID (FB:{id} @ timestamp) |
| X | Instagram_URL | Postiz post ID (IG:{id} @ timestamp) |
