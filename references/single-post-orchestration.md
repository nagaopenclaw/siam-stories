# Single Post Orchestration — 4-Platform Posting Pattern

## Overview

When posting a single video to all 4 platforms (TikTok, YouTube, Facebook, Instagram), the correct sequence is:

1. **Select** the next eligible row (ascending post_number, has video, not all 4 URLs filled)
2. **TikTok** — Run Playwright upload (`siam_tiktok_upload.js`), wait for result, update col U
3. **YouTube** — Run `upload_youtube.py`, parse video ID from stdout, update col V
4. **Facebook + Instagram** — Run `postiz_post.py <number>`, which auto-updates cols W + X
5. **Finalize** — Verify all 4 URL cols are filled, set col N = "Posted"

### Known Partial-Post Scenario: YouTube Quota
YouTube's daily API quota can be exhausted mid-run (HTTP 429). When this happens:
- TikTok, FB, and IG may already be posted successfully
- Write the TikTok URL to col U (from step 2 result)
- Leave col V (YouTube) empty
- Write a retry note in col L and leave N unchanged
- On the next cron cycle, the row is still eligible (not all 4 URLs filled) and YouTube will be retried

## Key Pitfalls

### TikTok
- Cookie conversion from Netscape to CDP JSON is REQUIRED before running the JS uploader
- The JS reads from `/tmp/siam_first_post.json` — must be rewritten for each post
- **Exact field names the JS expects:**
  ```json
  {
    "video_path": "<path to video>",
    "display_name": "<Display Name from col C>",
    "caption": "<short caption for TikTok, Display Name only>",
    "location_keyword": "<landmark + province, e.g. 'Wat Arun Bangkok'>"
  }
  ```
  Note: `caption` and `location_keyword` are different fields — `caption` is the short text typed into TikTok's caption box, NOT the full col T social caption.
- The JS produces progress output on **stdout** (not stderr). Redirect stdout to a log file to monitor progress. The result JSON is written to `/tmp/siam_post_result.json` on completion — that is the authoritative source for videoUrl/itemId/status/visibility.
- TikTok cookie profile at `INPUT/tiktok_cookie_profile.json` is a **flat list** (not a dict). To update after a successful post, overwrite the entire file with the `cookies` array from `/tmp/siam_post_result.json`.
- **Result JSON is authoritative**: The `videoUrl` and `itemId` in `/tmp/siam_post_result.json` are the final verified values. The stdout log may show intermediate/ different URLs from earlier upload phases — always use the result JSON values for sheet updates.

### YouTube
- `upload_youtube.py` positional args: `video_path thumbnail_path title description [options]`
- **Does NOT write to sheet** — orchestrator must parse stdout and write col V
- Requires `google-api-python-client` in the Python env
- No thumbnail = pass empty string `''` for thumbnail_path
- **Quota exhaustion (HTTP 429):** YouTube API daily quota is ~6 video uploads/day. If you get `ResumableUploadError: 429 Quota exceeded`, do NOT write anything to col V. Write a note to col L: `"YouTube: quota exceeded (429 daily limit) - retry needed"`. The row stays eligible for retry on the next cron cycle. Do NOT set N=Posted.

### Postiz (FB + IG)
- `postiz_post.py <post_number>` reads the live sheet to find the row
- **Auto-writes cols W and X on success** — the orchestrator does NOT need to write these separately
- Auto-picks best video: Finished (col S) > HeyGen (col Q)
- Uses the caption from col T, falls back to Display Name (col C)
- Videos >35MB are auto-transcoded with NVENC (cached at `INPUT/postiz_safe/`)

### Sheet Writes
- `execute_code` CANNOT use gspread (not installed in sandbox, main venv not writable)
- Write scripts to `/tmp/*.py` and run via `terminal` with temp venv Python
- Temp venv pattern: `uv venv /tmp/siam_venv --python 3.13 && uv pip install --python /tmp/siam_venv/bin/python3 gspread google-auth google-auth-oauthlib google-api-python-client`
- Reuse the same venv across all sheet operations in one session

## Selection Logic

```
eligible = rows where:
  - col S (Finished) OR col Q (Downloaded_Heygen) is non-empty
  - NOT all of col U, V, W, X are filled
  - col N != "Posted"
Sort by ascending post_number, pick first
```

### Pitfall: Finished Column Path (col S) May Not Match Actual File on Disk

`populate_paths_v3.py` normalizes filenames by stripping non-alphanumeric characters for matching logic, which means the path stored in col S may have **apostrophes and other special characters removed** (e.g. `Dawn's` → `Dawns`). The actual file on disk retains the apostrophe.

**Always verify the file exists** before passing it to upload scripts. If `os.path.exists(sheet_path)` returns False, try these fallbacks in order:

1. **Glob for any file starting with the post number prefix**: `glob.glob(f'{FINAL_DIR}/{post_num}_*_final.mp4')` — post numbers are unique, so the prefix match is reliable.
2. **Use col Q (HeyGen) path instead** — HeyGen paths in col Q are populated by post_number prefix match (`f.startswith(num + '_')`) and are typically correct because that matching logic doesn't normalize characters.
3. **Symlink trick**: If you need the exact path from col S, create a symlink from the existing file to the col S path so future lookups work.

## Error Handling

- If any platform fails: keep successful URLs in the sheet, leave N as-is
- Write a brief retry note in col L (Notes)
- Do NOT set N=Posted until all 4 platform cells have values
