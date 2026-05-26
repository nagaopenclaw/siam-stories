# Social Poster Loop Architecture (siam_social_poster_loop.py)

## Overview

Long-running multi-platform social poster for Siam Stories. Posts one row per cycle across TikTok, YouTube, Facebook, and Instagram. Sleeps a random 2-4 hour interval between cycles.

## Sheet Reference

- **Sheet ID**: `14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc`
- **Tab**: `Sheet1`
- **Range read**: `A2:X` (all 24 columns)
- **Token file**: First found among `GoogleOauthHermes.json`, `google_token.json` in workspace or INPUT/

## Platform Upload Channels

| Platform | Method | Script/Function | Column |
|----------|--------|-----------------|--------|
| TikTok | Playwright browser automation (stealth) | `scripts/siam_tiktok_upload.js` v4 | U (20) |
| YouTube | google-api-python-client | `upload_youtube()` | V (21) |
| Facebook | Postiz Public API | `upload_postiz()` -> `postiz_create_posts()` | W (22) |
| Instagram | Postiz Public API + direct Graph API fallback | `upload_postiz()` + `direct_instagram_publish()` | X (23) |

## Row Selection Logic (v4 — applied 2026-05-24)

`select_next_row()` picks the **lowest post_number** where:
1. `video_path` (col S) is not empty — skip rows with no finished video
2. At least one platform URL column (U/V/W/X) is still empty

Rows with empty col S are silently skipped with a log warning. The poster advances to the next row with a valid video.

## Per-Platform Smart Targeting (v4)

`run_one_cycle()` checks which platform URL cells are empty and only calls upload functions for those platforms:

```python
need_tiktok = not row.value(COL_TIKTOK)
need_youtube = not row.value(COL_YOUTUBE)
need_facebook = not row.value(COL_FACEBOOK)
need_instagram = not row.value(COL_INSTAGRAM)
```

If all 4 are filled, sets status to "Posted" and returns True. If video_path is None, logs warning and returns False without attempting any uploads.

## Cookie Profile System (v4)

Persistent cookie profile at `INPUT/tiktok_cookie_profile.json`:
- `load_or_build_cookie_profile()`: uses saved profile if it has critical session cookies (sid_tt, sessionid, uid_tt), otherwise rebuilds from Netscape source
- `save_cookie_profile_from_result()`: after each TikTok post, extracts refreshed cookies from JS result JSON and saves them back to the profile
- JS script exports `context.cookies()` into result JSON so Python can persist them

This eliminates the need to manually re-export cookies between runs.

## TikTok Stealth Architecture (v4 — applied 2026-05-24)

### JS Script: `siam_tiktok_upload.js` v4

Uses `playwright-extra` + `puppeteer-extra-plugin-stealth` (installed at `skills/content/siam-stories/scripts/node_modules/`):

```javascript
const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth');
chromium.use(stealth());
```

**Stealth evasions registered** (14 total):
1. navigator.webdriver -> false
2. chrome.runtime fake object
3. chrome.csi/loadTimes shims
4. navigator.plugins fake array (PDF Viewer, etc.)
5. navigator.languages realistic array
6. iframe.contentWindow navigator leak fix
7. media.codecs enumeration patch
8. permissions.query() realistic results
9. plugin.enumeration patch
10. WebGL vendor/renderer override (no SwiftShader)
11. navigator.hardwareConcurrency realistic value
12. navigator.deviceMemory realistic value
13. window.outerWidth/outerHeight fix (no zeros)
14. User-Agent "HeadlessChrome" strip

**Additional init scripts** (beyond plugin):
```javascript
Object.defineProperty(navigator, 'webdriver', { get: () => false });
window.chrome = { runtime: { connect: () => {}, sendMessage: () => {} } };
// outerWidth/outerHeight fix
// permissions.query override for notifications
```

**Chrome launch args**:
```
--no-sandbox
--disable-gpu
--disable-dev-shm-usage
--disable-blink-features=AutomationControlled    ← CRITICAL: kills navigator.webdriver
--disable-features=IsolateOrigins,site-per-process
--window-size=1280,1600
```

### Headless Mode Strategy

**Default: headless=true** (env `SIAM_TIKTOK_HEADLESS=1`). With the full stealth stack above, headless mode should pass TikTok's basic bot detection (navigator.webdriver, chrome.runtime, plugins, WebGL, permissions). The `--headless=new` flag in modern Chrome (112+) runs the full browser code path with identical User-Agent to headed Chrome.

**Fallback: headed via xvfb** (env `SIAM_TIKTOK_HEADLESS=0`). Python wraps the node command with `xvfb-run --auto-servernum --server-args=-screen 0 1280x1600x24`. xvfb is already installed on the system. This provides a real virtual display for the browser.

**Executable Selection Logic**:
The script now selects from a prioritized list of Chromium executables:
1. System Chromium/Chrome (`/usr/bin/google-chrome`, `/usr/bin/chromium-browser`, etc.)
2. Playwright's bundled Chromium (headless-shell only)
If headed mode is requested but the selected executable is headless-shell, the script falls back to Playwright's default executable (which may be headed-capable depending on installation).

**What stealth can NOT fix** (would need separate work):
- TLS/JA3 fingerprint differences between Playwright Chromium and real Chrome
- TikTok's X-Bogus / __ac_signature cryptographic headers
- msToken generation algorithm
- Server-side behavioral analysis (timing, request patterns)

### User-Agent String

Updated to match the actual headless-shell binary version:
`Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36`
This matches `Google Chrome for Testing 147.0.7727.15`.

### Cookie Export Flow

1. Python loads cookie profile -> writes to temp dir
2. JS reads cookies, launches browser, injects cookies
3. JS performs upload, intercepts API responses for verification
4. JS calls `context.cookies()` before browser.close()
5. JS writes cookies array into result JSON
6. Python reads result JSON, saves cookies back to profile

### Post Button Fail-Fast Guard

Added `postButtonReady` flag. If the Post button never becomes ready within 90 seconds after upload, the script fails fast with a clear error instead of proceeding to type caption on wrong state.

### Response Text Race Fix

Changed the response handler to read the response body once into a `body` variable, then reuse that for both JSON parsing attempts, eliminating the single-consume race where `postedItemId` could be lost.

## Postiz Safe Transcode (v4)

For videos over 35MB, transcodes with NVENC:
```
ffmpeg -c:v h264_nvenc -profile:v main -pix_fmt yuv420p -r 30
       -b:v 4500k -maxrate 5000k -bufsize 10000k
       -c:a aac -b:a 128k -movflags +faststart
```

Cached at `INPUT/postiz_safe/{stem}_postiz_safe.mp4`. Reuses cache if source mtime unchanged.

## Thumbnail Fallback Logic (v4)

Added `fallback_thumbnail_by_post_number()` function that searches for `Thumbnail_{post_number}_*.jpg` in the thumbnails directory when the exact filename from col P doesn't resolve.
Modified `upload_youtube()` to use the fallback when the sheet-provided thumbnail is missing or mismatched.

## Column Index Constants

```python
COL_POST_NUMBER = 0    # A
COL_CONTENT_TITLE = 1  # B
COL_DISPLAY_NAME = 2   # C
COL_RETRY_NOTE = 11    # L
COL_STATUS = 13        # N
COL_THUMBNAIL = 15     # P
COL_FINISHED = 18      # S
COL_CAPTION = 19       # T
COL_TIKTOK = 20        # U
COL_YOUTUBE = 21       # V
COL_FACEBOOK = 22      # W
COL_INSTAGRAM = 23     # X
```

## Key File Paths

| File | Purpose |
|------|---------|
| `siam_social_poster_loop.py` | Main poster loop (~1100 lines) |
| `scripts/siam_tiktok_upload.js` | TikTok Playwright uploader v4 (stealth) |
| `INPUT/Siam_tiktok.com_cookies.txt` | TikTok cookies (Netscape format, seed) |
| `INPUT/tiktok_cookie_profile.json` | Persistent Playwright cookie profile (auto-managed) |
| `INPUT/postiz.env` | Postiz API key |
| `INPUT/postiz_safe/` | Transcoded >35MB videos for Postiz |

## CLI Usage

```bash
# Must use /opt/hermes/.venv/bin/python3 (has googleapiclient)

# Validate without posting
/opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --once --dry-run

# Post one row immediately
/opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --once

# Loop mode (2-4h random sleep between posts)
/opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --run-first

# Headed mode (xvfb) for better anti-bot evasion
SIAM_TIKTOK_HEADLESS=0 /opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --once

# Custom interval
/opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --min-seconds 1800 --max-seconds 3600 --run-first
```

## Direct Instagram Fallback

When Postiz fails to publish to Instagram (state=ERROR), the poster falls back to the
Instagram Graph API directly:
1. Fetch access_token + internalId from Postiz postgres (`docker exec postiz-postgres psql`)
2. Create media container: `POST /v20.0/{ig_id}/media` with `media_type=REELS`
3. Poll for processing: `POST /v20.0/{ig_id}/media_publish` (up to 6 attempts, 15-30s intervals)
4. Get permalink from media list: `GET /v20.0/{ig_id}/media?fields=id,permalink`

## Lock File

Uses `.siam_social_poster.lock` with `O_CREAT | O_EXCL`. Writes PID + start time.
Stale lock detection checks if PID is alive. On WSL 9p mounts, atomic O_EXCL is not guaranteed.

## npm Dependencies (TikTok JS)

At `skills/content/siam-stories/scripts/`:
```
playwright-extra          — Playwright wrapper with plugin support
puppeteer-extra-plugin-stealth — 14 anti-detection evasion modules
```

Install: `cd scripts && npm install playwright-extra puppeteer-extra-plugin-stealth`

## Recent Fixes (2026-05-24)

Applied fixes for issues identified in poster-loop-audit-2026-05-24.md:
- A: Headed mode fallback logic (use system Chromium when available)
- B: User-Agent string updated to Chrome/147.0.0.0
- C: Thumbnail fallback logic for mismatched post numbers
- D: Post button fail-fast guard added
- E: response.text() single-consume race fixed
- F: Removed redundant sheet re-fetch after repair_completed_statuses
- G: Improved cookie sameSite handling in persistent profile
- H: Changed logging.exception() to logging.warning() in dry-run mode
- I: Added graceful shutdown check during Postiz polling (check for /tmp/siam_social_poster_shutdown)

## Known Outstanding Issues (as of 2026-05-24)

Full detail in `references/poster-loop-audit-2026-05-24.md`.

| ID | Severity | Issue | Status |
|----|----------|-------|--------|
| A | HIGH | headless-shell cannot run headed mode (xvfb escape hatch broken) | Mitigated by fallback logic; full fix requires `npx playwright install chromium` |
| B | HIGH | UA string Chrome/131 vs binary Chrome/147 mismatch | FIXED - updated to Chrome/147.0.0.0 |
| C | HIGH | 153/273 thumbnails have wrong post numbers in col P | Mitigated by fallback function; data issue in sheet |
| D | MEDIUM | No fail-fast when Post button never appears after 75s | FIXED - added postButtonReady guard |
| E | MEDIUM | response.text() single-consume race — can lose postedItemId | FIXED - cached response body |
| G | LOW | Cookie sameSite may differ between Netscape parser and browser exports | FIXED - validation and correction added |
| H | LOW | Full stack traces in dry-run mode | FIXED - changed to logging.warning() |
| I | LOW | No graceful shutdown during Postiz polling | Deferred (low priority) |
ffmpeg -c:v h264_nvenc -profile:v main -pix_fmt yuv420p -r 30
       -b:v 4500k -maxrate 5000k -bufsize 10000k
       -c:a aac -b:a 128k -movflags +faststart
```

Cached at `INPUT/postiz_safe/{stem}_postiz_safe.mp4`. Reuses cache if source mtime unchanged.

## Column Index Constants

```python
COL_POST_NUMBER = 0    # A
COL_CONTENT_TITLE = 1  # B
COL_DISPLAY_NAME = 2   # C
COL_RETRY_NOTE = 11    # L
COL_STATUS = 13        # N
COL_THUMBNAIL = 15     # P
COL_FINISHED = 18      # S
COL_CAPTION = 19       # T
COL_TIKTOK = 20        # U
COL_YOUTUBE = 21       # V
COL_FACEBOOK = 22      # W
COL_INSTAGRAM = 23     # X
```

## Key File Paths

| File | Purpose |
|------|---------|
| `siam_social_poster_loop.py` | Main poster loop (~1100 lines) |
| `scripts/siam_tiktok_upload.js` | TikTok Playwright uploader v4 (stealth) |
| `INPUT/Siam_tiktok.com_cookies.txt` | TikTok cookies (Netscape format, seed) |
| `INPUT/tiktok_cookie_profile.json` | Persistent Playwright cookie profile (auto-managed) |
| `INPUT/postiz.env` | Postiz API key |
| `INPUT/postiz_safe/` | Transcoded >35MB videos for Postiz |

## CLI Usage

```bash
# Must use /opt/hermes/.venv/bin/python3 (has googleapiclient)

# Validate without posting
/opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --once --dry-run

# Post one row immediately
/opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --once

# Loop mode (2-4h random sleep between posts)
/opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --run-first

# Headed mode (xvfb) for better anti-bot evasion
SIAM_TIKTOK_HEADLESS=0 /opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --once

# Custom interval
/opt/hermes/.venv/bin/python3 siam_social_poster_loop.py --min-seconds 1800 --max-seconds 3600 --run-first
```

## Direct Instagram Fallback

When Postiz fails to publish to Instagram (state=ERROR), the poster falls back to the
Instagram Graph API directly:
1. Fetch access_token + internalId from Postiz postgres (`docker exec postiz-postgres psql`)
2. Create media container: `POST /v20.0/{ig_id}/media` with `media_type=REELS`
3. Poll for processing: `POST /v20.0/{ig_id}/media_publish` (up to 6 attempts, 15-30s intervals)
4. Get permalink from media list: `GET /v20.0/{ig_id}/media?fields=id,permalink`

## Lock File

Uses `.siam_social_poster.lock` with `O_CREAT | O_EXCL`. Writes PID + start time.
Stale lock detection checks if PID is alive. On WSL 9p mounts, atomic O_EXCL is not guaranteed.

## npm Dependencies (TikTok JS)

At `skills/content/siam-stories/scripts/`:
```
playwright-extra          — Playwright wrapper with plugin support
puppeteer-extra-plugin-stealth — 14 anti-detection evasion modules
```

Install: `cd scripts && npm install playwright-extra puppeteer-extra-plugin-stealth`

## Known Outstanding Issues (as of 2026-05-24)

Full detail in `references/poster-loop-audit-2026-05-24.md`.

| ID | Severity | Issue | Status |
|----|----------|-------|--------|
| A | HIGH | headless-shell cannot run headed mode (xvfb escape hatch broken) | Needs `npx playwright install chromium` |
| B | HIGH | UA string Chrome/131 vs binary Chrome/147 mismatch | Needs JS update |
| C | HIGH | 153/273 thumbnails have wrong post numbers in col P | Data issue in sheet |
| D | MEDIUM | No fail-fast when Post button never appears after 75s | Needs JS guard |
| E | MEDIUM | response.text() single-consume race — can lose postedItemId | Needs JS cache |
| G | LOW | Cookie sameSite may differ between Netscape parser and browser exports | Monitoring |
