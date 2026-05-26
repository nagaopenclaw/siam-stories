# TikTok Upload Flow for Siam Stories

## Overview

Posts HeyGen TTS videos to the Siam Stories TikTok channel using Playwright Direct (Hermes-native, no Python deps). Adapted from the Naka Phayakon project's `tiktok_upload_playwright.js`.

## Prerequisites

- Hermes container with Playwright at `/opt/hermes/node_modules/`
- chrome-headless-shell at `/opt/hermes/.playwright/chromium_headless_shell-1217/chrome-headless-shell-linux64/chrome-headless-shell`
- Cookie file in Netscape format at `INPUT/Siam_tiktok.com_cookies.txt`
- Video file (MP4, 9:16, 1080×1920)

## Complete Upload Sequence

### 1. Convert cookies (Python) — CRITICAL

```python
import json
cookies = []
for line in open("INPUT/Siam_tiktok.com_cookies.txt").read().strip().split('\n'):
    line = line.strip()
    if not line or line.startswith('#'): continue
    parts = line.split('\t')
    if len(parts) < 7: continue
    domain, flag, path, secure, expires, name, value = parts[:7]
    if not value: continue
    cookies.append({"name": name, "value": value, "domain": domain, "path": path,
        "secure": secure.lower() == "true", "httpOnly": False,
        "expires": int(expires) if expires and expires != "0" else -1,
        "sameSite": "None" if secure.lower() == "true" else "Lax"})
json.dump(cookies, open("/tmp/tiktok_cookies_cdp.json", "w"))
```

**Without this conversion, Node.js Playwright gets `SyntaxError: Unexpected token '#'`** because it sees Netscape comment lines as malformed JSON.

### 2. Run upload (Node.js Playwright)

```bash
cd /opt/hermes/node_modules/playwright && \
  NODE_PATH=/opt/hermes/node_modules \
  node /opt/data/skills/content/siam-stories/scripts/siam_tiktok_upload.js
```

Default launch mode is headless. For headed debugging/trust testing, set:

```bash
SIAM_TIKTOK_HEADLESS=0
```

Verification timing controls (for TikTok review delay):

```bash
SIAM_TIKTOK_VERIFY_TIMEOUT_MS=480000
SIAM_TIKTOK_VERIFY_REFRESH_INTERVAL_MS=45000
```

The uploader now waits longer and refreshes less frequently while TikTok is still reviewing visibility state.

Key steps inside the JS:
- `chromium.launch({ executablePath: CHROME_PATH })`
- `context.addCookies(cookies)` — injects sessionid via CDP
- Navigate to `tiktokstudio/upload`
- Check URL for login redirect — if found, abort with "cookies expired"
- `input[type="file"].setInputFiles(videoPath)` — triggers upload
- Wait 15s, dismiss popups (click "Got it", "Cancel", press Escape)
- **Clear caption field** (remove auto-inserted filename)
- **Set caption = Display Name only** (no story text, no hashtags)
- **Add location tag**: click `button[aria-haspopup="dialog"][role="combobox"]` → type location keyword → click first POI result
- **Force visibility = Everyone/Public before posting**
- Click Post: `evaluate()` to find button text "Post" and y > 1400. Retry 3x.
- Wait for TikTok processing and redirect to `/content`
- Capture `item_id` from `/tiktok/web/project/post/v1/`
- Capture created item from `/tiktok/creator/manage/item_list/v1/`
- Treat as success only when created item is in public-distribution state: `status=102`, `visibility=1`
- If created item returns `status=141` and `visibility=2`, run post-repair loop:
  - open the post privacy controls in content manager
  - switch to Everyone/Public
  - save changes
  - re-verify `status=102`, `visibility=1`

### 3. Update sheet (Python)

Column N → "Posted", Column U → TikTok URL (if available)

## Cookie Refresh Protocol

When cookies expire, the upload script detects the `/login` redirect and exits. To refresh:

1. Open Chrome/Firefox on Windows
2. Go to `https://www.tiktok.com` — ensure logged into Siam Stories account
3. Export cookies in Netscape format
4. Save to `INPUT/Siam_tiktok.com_cookies.txt` (overwrite)
5. Re-run

## Verified Timings (2026-05-23)

Entry #8 (*77 Percent of Large Mammals in One Reserve*):
- Launch browser: 3s
- Navigate to upload: 3s
- Upload video + processing wait: 22s (post button ready at 25s)
- Set caption (Display Name only): ~3s
- Add location (`thungyai_regional_wildlife_representation_profile` → POI selected): ~5s
- Click Post → redirect to `/tiktokstudio/content`: ~2s
- Write `si/siam_post_result.json`: ~1s
- **Total: ~57s end-to-end**

## Success Indicators

- URL changes to `/tiktokstudio/content`
- `siam_post_result.json` written with `"success": true`, `"videoUrl"`, `"itemId"`, `"status": 102`, `"visibility": 1`
- The Node.js child process exits (check with `proc.communicate(timeout=180)`)
- **CRITICAL:** Subprocess MUST use `Popen` + `communicate(timeout=180)` — `subprocess.run()` with no
  timeout will hang forever if Node's stdout pipe fills (~64KB buffer)

## Distribution Guardrail

TikTok can return a created post that is still non-public and gets zero distribution. Redirect alone is insufficient.

Fail the run if either condition is true:
- `status != 102`
- `visibility != 1`

## Error Recovery

| Error | Cause | Fix |
|-------|-------|-----|
| "Redirected to login" | Cookies expired | Re-export cookies from browser |
| "No file input found" | Page didn't load | Check TikTok Studio accessibility |
| "Post button not found" | UI changed | Take screenshot at `/tmp/tiktok_post_error.png` |
| `SyntaxError: Unexpected token '#'` | Netscape cookies passed raw to Node | Convert to CDP JSON first (see step 1) |
| `subprocess.TimeoutExpired` after 180s | Node.js hung with full stdout pipe | Increase timeout to 300s or add `flush()` in Node script |

## URL Pattern Note

The video URL in `si/siam_post_result.json` may be malformed:
```
https://www.tiktok.com/@siamstories/video//@siam_storiesen/video/7642409238987427080
```
(note double `//@` before the handle). This appears to be a TikTok Studio redirect artifact.
The `normalize_tiktok_url()` function in `siam_social_poster_loop.py` should clean the URL
before saving to the sheet. If not, the sheet will contain a broken URL — verify manually before
trusting the auto-populated value.
