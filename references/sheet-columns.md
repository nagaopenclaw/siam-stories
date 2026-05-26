# Sheet Column Reference

## Sheet1 Tab — Current Column Map (as of May 2026)

| Col | Index | Header | Description | Populated By |
|-----|-------|--------|-------------|-------------|
| A | 0 | post_number | Sequential ID | Manual |
| B | 1 | content_title | Landmark slug | Manual |
| C | 2 | Display Name | Hook-driven video name — always derived from the first sentence of the script, NOT the plain landmark name. See `references/display-name-convention.md` | Manual — set during Step 0.2 |
| D | 3 | Category | Temple / Beach / Park... | Manual |
| E | 4 | Province / Region | Location | Manual |
| F | 5 | Image Count | Number of scenic images | Manual |
| G | 6 | Suggested Music Genre | epic / peaceful / mystery... | Manual |
| H | 7 | Video Duration (est.) | Rough estimate | Manual |
| I | 8 | Key Highlights | Comma-separated | Manual |
| J | 9 | Story / Voiceover Script | Full narration script | Manual |
| K | 10 | Status | ✅ Long Story Written / 📝 Script Needed | Manual |
| L | 11 | Notes | Free text | Manual |
| M | 12 | TTS_Script_TH | Script text used by automation (copy of English script from column J, NOT a Thai translation). Despite the "TH" label, this column feeds the TTS automation and must contain the English voiceover script. | Auto-populated from column J via batch update |
| N | 13 | Post_Status | "Processed" = HeyGen downloaded. **⚠️ CSV header is `Post_Status` (PascalCase), NOT `post_status`.** Always parse headers dynamically from CSV or use exact string `Post_Status`. | Manual |
| O | 14 | HGtaskID | HeyGen task ID | Manual |
| P | 15 | Thumbnail | Thumbnail filename | Manual |
| Q | 16 | Downloaded_Heygen | Full path to HeyGen MP4 | `populate_paths_v3.py` — matched by post_number prefix |
| R | 17 | ASS_File | Full path to ASS subtitle | `populate_paths_v3.py` — matched by `Karaoke_{num}_` prefix |
| S | 18 | Finished | Full path to final MP4 | `populate_paths_v3.py` — matched by content_title/display_name |
| T | 19 | Caption (Social Media) | Generated social copy | `gen_captions.py` — extracted from script hook |
| U | 20 | TikTok_URL | TikTok video URL | `siam_tiktok_upload.js` |
| V | 21 | YouTube_URL | `https://www.youtube.com/watch?v={id}` | `upload_daily.py` |
| W | 22 | Facebook_URL | Postiz post ID (FB:{id} @ timestamp) | `postiz_post.py` |
| X | 23 | Instagram_URL | Postiz post ID (IG:{id} @ timestamp) | `postiz_post.py` |

## Population Scripts

### `populate_paths_v3.py` — Fill Q, R, S columns

```python
# Heygen (col Q): iterate Heygen dir, match file starting with post_number + "_"
hp = ''
for f in os.listdir(HEYGEN_DIR):
    if f.endswith('.mp4') and f.startswith(num + '_'):
        hp = os.path.join(HEYGEN_DIR, f); break
col_q.append(hp)

# ASS (col R): iterate Subs dir, match file starting with "Karaoke_{num}_"
ap = ''
for f in os.listdir(SUBS_DIR):
    if f.endswith('.ass') and f.lower().startswith('karaoke_' + num + '_'):
        ap = os.path.join(SUBS_DIR, f); break
col_r.append(ap)

# Finished (col S): match by content_title / display_name to finished files
fp = ''
for f in os.listdir(FINAL_DIR):
    if not f.endswith('_final.mp4'): continue
    fn_norm = re.sub(r'[^a-z0-9]', '', f.lower()).replace('final','').replace('tts','')
    if lid_norm in fn_norm or fn_norm in lid_norm or name_norm in fn_norm or fn_norm in name_norm:
        fp = os.path.join(FINAL_DIR, f); break
col_s.append(fp)
```

**⚠️ Apostrophe normalization pitfall**: The `re.sub(r'[^a-z0-9]', ...)` used for matching also strips apostrophes from the actual filename. Since the file on disk retains apostrophes (e.g. `Dawn's`), while the matched path may not contain them, the col S path can be a non-existent path. This only affects lookup — the actual file exists with special characters intact. Always verify file existence before using col S as the canonical path.
```

### `regen_captions.py` — Fill T column

Located at `scripts/regen_captions.py`. Generates gold-standard captions:
- Hook = first sentence of script (col J), truncated to ~120 chars
- 🇹🇭 flag emoji
- 📍 location (Display Name from col C)
- Key highlights (col I), cleaned (raw data like hectare counts filtered out)
- 🎬 CTA ("Full story in the video!")
- Genre-matched hashtags + pillar tags (#Thailand #TravelThailand)

Usage: download CSV first, then `python3 regen_captions.py` to generate, `python3 regen_captions.py --push` to write to sheet.
See `references/google-sheets-access.md` for auth setup.

Note: the previous `gen_captions.py` that produced batch-format captions (no 🇹🇭, no CTA, generic hooks for ~158 posts) has been replaced by `regen_captions.py` which produces the gold-standard format.

### `upload_daily.py` — Fill U column

After successful YouTube upload, writes `https://www.youtube.com/watch?v={video_id}` to col U at `row_idx = int(post_number) + 1`.
