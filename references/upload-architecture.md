# YouTube Upload Architecture

## Token Architecture (Two Files)

The upload system uses **two separate OAuth token files** with different scopes:

| File | Path | Scopes | Purpose |
|------|------|--------|---------|
| YouTube token | `/opt/data/youtube_token.json` | `youtube.upload`, `youtube` | Upload videos, read channel info |
| Google token | `/opt/data/google_token.json` | `gmail.modify`, `spreadsheets`, `documents.readonly` | Read/write Sheet columns Q,R,S,T,U |

Both use the same OAuth client ID/secret (`135724218272-ncot7v3uqhq7bh7p12od7gbngv5769l3.apps.googleusercontent.com`).

## Sheet Row Mapping

The Google Sheet rows are **sequentially numbered by post_number**:

- post_number=1 → Sheet row 2 (row 1 is header)
- post_number=N → Sheet row N+1

This holds true for ALL 174+ entries. Verified: the upload script uses `row_idx = int(vid['num']) + 1` which is correct for this sheet.

## Token Refresh

google-auth auto-refreshes tokens on API calls. But when manually refreshing (e.g., before a cron job), use the standard pattern:

```python
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
import json

with open("/opt/data/youtube_token.json") as f:
    tok = json.load(f)
creds = Credentials.from_authorized_user_info(tok)
if creds.expired:
    creds.refresh(Request())
    tok["token"] = creds.token
    with open("/opt/data/youtube_token.json", "w") as f:
        json.dump(tok, f, indent=2)
```

## Upload Scripts

### `/opt/data/upload_daily.py` — Cron uploader

- Runs daily at 10:00 AM (cron job `siam-stories-daily-upload`)
- Selects 3-6 random pending videos (finished but no YouTube URL in column U)
- Staggered uploads: 180-360s delay between each
- Writes YouTube URL to column U of the correct row
- Capped at 6/day (~9,900 of 10,000 YouTube daily quota)
- Does NOT handle thumbnail upload (most fail without phone verification)

### `scripts/upload_youtube.py` — Single video uploader (in skill linked files)

**IMPORTANT: This script lives at `/opt/data/skills/content/siam-stories/scripts/upload_youtube.py` — NOT in the workspace scripts directory.** Agents that look for it at `/opt/data/workspace/Thai_Travel_Shorts/scripts/upload_youtube.py` will fail with "File not found". Always use the skill directory path.

- Takes CLI args: `video_path thumbnail_path title description [--privacy public] [--token-path X] [--dry-run]`
- **Argument order is positional and non-intuitive:** video, thumbnail, title, description. Double-check order before running.
- Does NOT write the YouTube URL to the Google Sheet — the orchestrator must parse `stdout` for `watch?v=XXXXX` and write the URL to column V manually.
- Includes token refresh logic
- Attempts thumbnail upload but handles 403 gracefully
- Requires `google-api-python-client` (not just `google-auth`) — install in temp venv if needed

**Library import pattern** (preferred for cron orchestrators):
```python
import sys
sys.path.insert(0, '/opt/data/skills/content/siam-stories/scripts')
from upload_youtube import upload_youtube, resolve_token_path
token_path = resolve_token_path()
video_id = upload_youtube(video_path=..., thumbnail_path=..., title=..., description=..., token_path=token_path)
```

**CLI usage pattern:**
```bash
/tmp/siam_venv/bin/python3 /opt/data/skills/content/siam-stories/scripts/upload_youtube.py \
  "/path/to/video.mp4" "/path/to/thumbnail.jpg" "Title" "Description"
```

## Quota Management

YouTube v3 API daily quota: 10,000 units
- Video insert: ~1,650 units each
- Max 6 uploads/day = 9,900 units (safe)
- Thumbnail set: ~50 units (fails if channel not phone-verified)
- Channel list (health check): ~1 unit
