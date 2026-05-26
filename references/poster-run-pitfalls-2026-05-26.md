# Poster Run Pitfalls — 2026-05-26

Learned from the first manual cron-driven 4-platform post (post #6).

## 1. Column Name Mismatch: `Post_Status` vs `post_status`

The Google Sheet CSV export header is `Post_Status` (PascalCase), **not** `post_status` (snake_case).
The `sheet-columns.md` table historically used `post_status`. Always parse CSV headers dynamically:

```python
col_map = {name.strip(): i for i, name in enumerate(header)}
n_idx = col_map['Post_Status']  # NOT col_map['post_status']
```

## 2. Google Client Secret Key Name

`google_client_secret.json` → `installed['client_secret']` — the key is `client_secret`, **not** `secret`.
Using `installed['secret']` raises `KeyError`.

## 3. Postiz Auto-Writes Cols W+X — Do NOT Duplicate

`postiz_post.py <number>` automatically writes cols W (Facebook_URL) and X (Instagram_URL) on success.
When building the **post-run sheet update script**, only write:
- Col U (TikTok_URL) — from `/tmp/siam_post_result.json`
- Col L (Notes) — YouTube retry note if needed
- Col V (YouTube_URL) — only if YouTube upload succeeded

**Do NOT write cols W or X** — postiz already did, and overwriting may corrupt the values.

## 4. Cookie Profile Update After TikTok

After a successful TikTok upload, update the persistent cookie profile:

```python
import json
result = json.load(open('/tmp/siam_post_result.json'))
cookies = result.get('cookies', [])
json.dump(cookies, open('INPUT/tiktok_cookie_profile.json', 'w'), indent=2)
```

The result JSON contains fresh `sid_tt`, `sessionid`, `ttwid` etc. that keep the session alive.

## 5. YouTube Quota 429 — Expected, Not Fatal

YouTube API daily quota (~6 uploads/day) can be exhausted. When HTTP 429 occurs:
- Leave col V empty
- Write retry note to col L: `"YouTube: quota exceeded (429 daily limit) - retry on next cron cycle"`
- Do NOT set col N = "Posted"
- The row stays eligible; next cron cycle retries YouTube only

## 6. TikTok Cookie Conversion Required Every Run

Netscape cookies at `INPUT/Siam_tiktok.com_cookies.txt` must be converted to CDP JSON at `/tmp/tiktok_cookies_cdp.json`:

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

The CDP profile at `INPUT/tiktok_cookie_profile.json` is a separate file that persists across runs — the JS reads from `/tmp/tiktok_cookies_cdp.json` which must be regenerated each session.
