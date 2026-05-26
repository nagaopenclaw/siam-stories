# TikTok Upload — Troubleshooting & Debug Notes

## Known Issues & Fixes

### Environment Issues (WSL/Cron)

**Symptom:** The Node.js script fails with "Error: keyboard.type: Target page, context or browser has been closed" when run in a cron job without a proper display.

**Fix:** Use xvfb-run to provide a virtual display. Ensure the xauth command is available (if not, install it or run the script in an environment that has it).
Alternatively, use the simpler upload_tiktok.js script which may be more resilient in headless environments.

**Note:** The upload_tiktok.js script requires the cookie file to be in CDP JSON format (same as siam_tiktok_upload.js) and expects the following environment variables:
  VIDEO, CAPTION, COOKIES

### YouTube Upload Success (2026-05-24)

**Symptom:** YouTube upload for post_number=1 (Grand Palace) succeeded.

**Fix:** Used the upload_youtube.py script with the video path and thumbnail.

**Result:** Video uploaded successfully with ID: 5vJzt10V5LA (URL: https://www.youtube.com/watch?v=5vJzt10V5LA). Thumbnail also set.

**Note:** This confirms that the YouTube upload pipeline is working for this entry.
**Pending:** The YouTube URL needs to be written to the Google Sheet at column V (YouTube_URL) for row 2 (post_number=1). This can be done using the upload_daily.py script or by manually updating the sheet using the Google Sheets API pattern from references/google-sheets-access.md.

### Google Sheets Update Pattern

To update the YouTube_URL column (column V, index 21) for a given post_number:
1. Find the row where column A (post_number) matches the target post_number
2. Update column V (index 21) with the YouTube URL
3. Use the batch update pattern from references/google-sheets-access.md for efficiency

Example Python snippet:
```python
import gspread
from google.oauth2.credentials import Credentials

# Load credentials (pattern from references/google-sheets-access.md)
with open('/opt/data/google_token.json') as f:
    token_data = json.load(f)
with open('/opt/data/google_client_secret.json') as f:
    client_secret = json.load(f)
installed = client_secret['installed']

creds = Credentials(
    token=token_data['token'],
    refresh_token=token_data['refresh_token'],
    token_uri=token_data['token_uri'],
    client_id=installed['client_id'],
    client_secret=installed['client_secret'],
    scopes=token_data.get('scopes', ['https://www.googleapis.com/auth/spreadsheets']),
)
gc = gspread.authorize(creds)
sh = gc.open_by_key('14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc')
ws = sh.get_worksheet_by_id(312859125)  # Sheet1

# Find row for post_number=1 (row numbers are 1-indexed, header=row 1)
cell = ws.find('1')  # Find cell containing "1" in column A
if cell:
    row_num = cell.row
    youtube_url = "https://www.youtube.com/watch?v=5vJzt10V5LA"
    ws.update_cell(row_num, 22, youtube_url)  # Column V = index 21 (0-indexed) = 22 (1-indexed)
    print(f"Updated YouTube_URL for post_number=1 at row {row_num}")


### Zero Views Despite "Successful" Post

**Symptom:** Automation reports success, but new TikTok posts stay at 0 views while manual posts get normal distribution.

**Root cause:** Redirect to `/content` only confirms post creation. Some automated posts are created in non-public state and do not distribute.

**Fix (mandatory):**
1. Force visibility to **Everyone/Public** before clicking Post.
2. Capture `item_id` from `/tiktok/web/project/post/v1/`.
3. Read `/tiktok/creator/manage/item_list/v1/` after publish and verify the same `item_id`.
4. Fail upload if state is not public-distribution (`status=102`, `visibility=1`).

**Auto-repair path (implemented):**
- If post is created as `status=141` + `visibility=2`, the uploader attempts to reopen that post in content manager, switch privacy to Everyone, save, and then re-check state.
- The upload is only marked success if re-verification reaches `status=102` and `visibility=1`.

**Operational rule:** Never mark TikTok upload as success on redirect alone.

### Subprocess Hang (Python Wrapper)

**Symptom:** `siam_social_poster_loop.py --once` hangs after TikTok upload. The Node.js script writes `siam_post_result.json` with `"success": true` but Python never exits.

**Root cause:** The Python wrapper used `subprocess.run()` without a timeout. If Node.js stdout/stderr pipes fill up (~64KB buffer), the child blocks forever even after completing its work — the process handle never returns.

**Fix:** Use `subprocess.Popen()` + `communicate(timeout=...)`:

```python
proc = subprocess.Popen(
    [upload_script], env=env, cwd=script_dir,
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
)
try:
    stdout, stderr = proc.communicate(timeout=180)
except subprocess.TimeoutExpired:
    proc.kill()
    stdout, stderr = proc.communicate()
```

**Verified working call (2026-05-23):**
```python
proc = subprocess.Popen(
    ["node", upload_script], env=env, cwd=script_dir,
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
)
stdout, stderr = proc.communicate(timeout=180)
result = json.loads(stdout)  # {success, videoUrl}
```

### Cookie Format (Netscape → CDP JSON)

The Node.js Playwright script expects **CDP JSON cookies**, NOT Netscape format. The Python wrapper
must convert before passing as `TIKTOK_COOKIES_PATH`:

```python
cookies = []
for raw_line in Path(source).read_text().splitlines():
    line = raw_line.strip()
    if not line or line.startswith("#"): continue
    parts = line.split("\t")
    if len(parts) < 7: continue
    domain, _, path_part, secure, expires, name, value = parts[:7]
    if not value: continue
    cookies.append({
        "name": name, "value": value, "domain": domain,
        "path": path_part, "secure": secure.lower() == "true",
        "httpOnly": False,
        "expires": int(expires) if expires and expires != "0" else -1,
        "sameSite": "None" if secure.lower() == "true" else "Lax"
    })
Path(cookie_path).write_text(json.dumps(cookies))
```

Raw Netscape file causes `SyntaxError: Unexpected token '#'` in Node.js on the comment lines.

### Cookie Profile Format

`INPUT/tiktok_cookie_profile.json` is a **flat JSON array** (list of cookie objects), NOT a dict/object.
To update after a successful post, overwrite the entire file:

```python
import json
result = json.load(open('/tmp/siam_post_result.json'))
with open('INPUT/tiktok_cookie_profile.json', 'w') as f:
    json.dump(result['cookies'], f, indent=2)
```

Do NOT try to access it as `profile['cookies']` — it's a list, not a dict.

When cookies expire (login redirect detected):
1. User opens browser → logs into tiktok.com
2. Exports cookies as Netscape format (using EditThisCookie or similar)
3. Places file in `INPUT/Siam_tiktok.com_cookies.txt`
4. Script picks up the new cookies automatically — converts to CDP JSON at runtime

### Lock File Stale PID

**Symptom:** `WARNING Removing stale worker lock for pid 49727`

The lock file stores the Python process PID. If the process is killed, the lock file isn't cleaned up.
The script detects this via `os.kill(pid, 0)` and continues with a warning.

**Manual fix if script refuses to start:**
```bash
rm -f /opt/data/workspace/Thai_Travel_Shorts/.siam_social_poster.lock
```

### Dry-Run Validation

Before any real upload:
```bash
python3 siam_social_poster_loop.py --run-first --dry-run
```

Confirms: entry selection, video path exists, caption, location keyword, planned sheet updates.

### Verified Timings (2026-05-23)

Entry #8 (*77 Percent of Large Mammals in One Reserve*):
- Launch browser: 3s
- Navigate to upload: 3s
- Upload video + process: 16s (total 25s until post button ready)
- Set caption (Display Name only): ~3s
- Add location (`thungyai_regional_wildlife_representation_profile`): ~3s
- Click Post → redirect to `/tiktokstudio/content`: ~2s
- **Total: ~57s end-to-end**

### Next Unposted Detection Script

```python
# Find first Processed entry with blank TikTok_URL
for row in data:
    pn = row[0].strip()
    st = row[13].strip()   # post_status
    tiktok = row[20].strip()  # TikTok_URL (col U, 0-indexed)
    if st == "Processed" and not tiktok.startswith("http"):
        print(f"Next: #{pn} → {row[2][:60]}")
        break
```

### HERMES_ROOT Path Fix (WSL)

**Symptom:** Script crashes referencing Windows path `H:\\OPENCLAW\\naka-phayakon-squad\\hermes-data`

**Fix in script:**
```python
HERMES_ROOT = Path("/opt/data/skills")  # WSL path, NOT Windows
```

### Lock File Race Condition

If two processes start simultaneously, both see no lock file and both start. Using `os.O_CREAT | os.O_EXCL` in the lock acquisition prevents this — the second process gets `FileExistsError` and exits.
