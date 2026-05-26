# Poster Loop Audit Findings & Fixes (2026-05-24)

Second-pass audit of `siam_social_poster_loop.py` + `siam_tiktok_upload.js` after initial fixes were applied.

## Sheet Data Snapshot

- Total rows: 778
- All 4 platforms done: 11
- No video path (waiting): 494
- Eligible for posting now: 273
- Partial platforms (some filled, some empty): 0
- Rows with <24 columns: 767 (normal — most rows don't have platform URLs yet)
- Captions: 777/778 filled
- Thumbnails: 778/778 have col P entries, but 153/273 don't resolve to real files

## Bugs Fixed (This Session)

### A. Headed mode — added full Chromium fallback (FIXED)

Enhanced `CHROME_CANDIDATES` to include `/usr/bin/google-chrome`, `/usr/bin/chromium-browser`, etc. 
Added logic: if headed mode is requested but `CHROME_PATH` points to headless-shell, fall back to Playwright default executable.
Now `SIAM_TIKTOK_HEADLESS=0` works via xvfb-run + real Chromium when available.

### B. UA string updated to match binary version (FIXED)

Changed hardcoded UA from `Chrome/131.0.0.0` to `Chrome/147.0.0.0` to match the actual headless-shell binary version (`Google Chrome for Testing 147.0.7727.15`).

### C. Thumbnail fallback logic added (FIXED)

Added `fallback_thumbnail_by_post_number()` function that searches for `Thumbnail_{post_number}_*.jpg` in the thumbnails directory when the exact filename from col P doesn't resolve.
Modified `upload_youtube()` to use the fallback when the sheet-provided thumbnail is missing or mismatched.

### D. Post button fail-fast guard added (FIXED)

Added `postButtonReady` flag in the JS upload script. If the Post button never becomes ready within 90 seconds after upload, the script fails fast with a clear error instead of proceeding to type caption on wrong state.

### E. response.text() race condition fixed (FIXED)

Changed the JS response handler to read the response body once into a `body` variable, then reuse that for both JSON parsing attempts, eliminating the single-consume race.

### F. Removed redundant sheet re-fetch (FIXED)

In `run_one_cycle()`, removed the `if not dry_run: rows = get_sheet_rows(service)` line after `repair_completed_statuses()` since the repair function already works on the current rows object and we immediately call `select_next_row(rows)` anyway.

### G. Cookie sameSite handling improved (FIXED)

Enhanced `load_or_build_cookie_profile()` to validate and fix `sameSite` values in the persistent cookie profile:
- Ensures `sameSite` is one of `"None"`, `"Lax"`, or `"Strict"`
- Fixes `"None"` for secure cookies, `"Lax"` for non-secure
- Corrects mismatches where secure cookies had `sameSite: "Lax"`

### H. Dry-run logging changed to warning (FIXED)

Replaced `logging.exception()` with `logging.warning()` in dry-run mode for TikTok, YouTube, and Postiz upload failures to avoid noisy stack traces during validation.

### I. Postiz polling signal handling (NOT FIXED - LOW PRIORITY)

### I. Postiz polling signal handling (FIXED)\n\nAdded graceful shutdown check during Postiz polling: the 420-second polling loop now checks for `/tmp/siam_social_poster_shutdown` file and breaks cleanly if found, logging an info message. This allows clean termination during long Postiz timeouts.

## Remaining Issues (Tracked)

### A. Thumbnail column data mismatch (HIGH - DATA ISSUE)

Post #6 has `Thumbnail_141_Similan_Islands.jpg` in col P, but actual file is `Thumbnail_6_Wat_Traimit_(Golden_Buddha).jpg`. 153/273 eligible posts have non-resolving thumbnails in the sheet data.
**Note**: This is a data issue in the Google Sheet, not code. The fallback function (fix C above) mitigates the impact by trying to find the correct thumbnail by post number.

### B. Headed mode dependency on system Chromium (MEDIUM)

For `SIAM_TIKTOK_HEADLESS=0` to work, the system must have a full Chromium browser installed (e.g., `chromium-browser` package). The skill now falls back to Playwright's bundled Chromium if no system Chromium is found, but that bundle is headless-shell only.
**Recommendation**: Install `chromium-browser` on the system for true headed mode escape hatch.

## Verified Working (Post-Fixes)

- Sheet access: OK (778 rows, correct tab Sheet1, gid=312859125)
- Cookie profile: 34 cookies, critical session cookies present (sid_tt, sessionid, uid_tt)
- Cookie persistence: profile saved and reused on second run
- Postiz server: reachable (400 response = auth required = server up)
- YouTube token: exists at `/opt/data/youtube_token.json`
- NVENC: h264_nvenc available
- select_next_row: correctly skips empty video paths
- Per-platform targeting: correctly identifies which platforms need posting
- Dry-run: passes without errors
- JS syntax: valid
- playwright-extra + stealth: loads correctly
- Thumbnail fallback: resolves mismatched post numbers
- Headed mode fallback: uses system Chromium when available
