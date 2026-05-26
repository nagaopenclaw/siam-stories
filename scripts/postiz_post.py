#!/usr/bin/env python3
"""
Post Siam Stories videos to Facebook & Instagram via Postiz Public API.

Uses the exact n8n workflow pattern:
  1. POST /api/public/v1/upload  → upload MP4 to Postiz (multipart/form-data)
  2. POST /api/public/v1/posts   → schedule post to FB + IG in one call

Usage:
  python3 postiz_post.py --next       # Post next unposted video
  python3 postiz_post.py <number>     # Post specific video
  python3 postiz_post.py --all        # Post ALL remaining Processed videos
"""

import json, os, sys, time, re
from datetime import datetime, timezone, timedelta

# ── Config ──────────────────────────────────────────────────────────
POSTIZ_URL = "https://postiz.netaff1212.uk"
API_KEY = "895ee3b9a32b3e7d90c560c6790aee2cd86007184968bb67a1fbd68f69a23890"

FB_INTEGRATION_ID = "cmpf3mss9000ps2ad4b6f5gn2"   # Siam Stories Facebook
IG_INTEGRATION_ID = "cmpf45k6e000rs2adok8h62y2"   # Siam Stories Instagram

SHEET_ID = "14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc"

# Sheet columns (0-indexed)
COL_POST_NUM   = 0
COL_NAME       = 2
COL_STATUS     = 13
COL_HEYGEN     = 16
COL_FINAL      = 18
COL_CAPTION    = 19
COL_FACEBOOK   = 22   # W
COL_INSTAGRAM  = 23   # X
# ── End Config ──────────────────────────────────────────────────────


# ── Helpers ─────────────────────────────────────────────────────────

def get_sheets_service():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    with open("/opt/data/google_token.json") as f:
        tok = json.load(f)
    creds = Credentials.from_authorized_user_info(tok)
    if creds.expired:
        creds.refresh(Request())
        tok["token"] = creds.token
        with open("/opt/data/google_token.json", "w") as f:
            json.dump(tok, f, indent=2)
    return build("sheets", "v4", credentials=creds)


def ensure_columns(service):
    """Add W (Facebook_URL) and X (Instagram_URL) if missing."""
    spreadsheet = service.spreadsheets().get(spreadsheetId=SHEET_ID).execute()
    sheet_id = None
    for sheet in spreadsheet["sheets"]:
        if sheet["properties"]["title"] == "Sheet1":
            sheet_id = sheet["properties"]["sheetId"]
            break
    if not sheet_id:
        return
    result = service.spreadsheets().values().get(
        spreadsheetId=SHEET_ID, range="Sheet1!A1:Z1"
    ).execute()
    headers = result.get("values", [[]])[0]
    n = len(headers)
    if n > 23:
        return  # Already have W and X
    service.spreadsheets().batchUpdate(
        spreadsheetId=SHEET_ID,
        body={"requests": [{
            "appendDimension": {"sheetId": sheet_id, "dimension": "COLUMNS", "length": 2}
        }]}
    ).execute()
    service.spreadsheets().values().update(
        spreadsheetId=SHEET_ID, range="Sheet1!W1:X1",
        valueInputOption="RAW",
        body={"values": [["Facebook_URL", "Instagram_URL"]]}
    ).execute()
    print("  [sheet] Added columns W (Facebook_URL) and X (Instagram_URL)")


def get_rows(service):
    result = service.spreadsheets().values().get(
        spreadsheetId=SHEET_ID, range="Sheet1!A2:X600"
    ).execute()
    return result.get("values", [])


def sheet_write(service, row, col, value):
    service.spreadsheets().values().update(
        spreadsheetId=SHEET_ID,
        range=f"Sheet1!{col}{row}",
        valueInputOption="RAW",
        body={"values": [[value]]}
    ).execute()


def postiz_upload(video_path):
    """Upload video to Postiz server. Returns {id, path}."""
    import requests
    fname = os.path.basename(video_path)
    size_mb = os.path.getsize(video_path) // 1024 // 1024
    print(f"  [upload] {fname} ({size_mb} MB)...")
    with open(video_path, "rb") as f:
        resp = requests.post(
            f"{POSTIZ_URL}/api/public/v1/upload",
            headers={"Authorization": API_KEY},
            files={"file": (fname, f)},
            timeout=180
        )
    if resp.status_code != 201 and resp.status_code != 200:
        raise Exception(f"Upload failed ({resp.status_code}): {resp.text[:200]}")
    data = resp.json()
    print(f"  [upload] OK → id={data['id']}")
    return data  # {id, name, path, ...}


def postiz_create_post(upload_data, caption_fb, caption_ig):
    """Create a post to Facebook + Instagram in one API call (n8n pattern).

    Posts are scheduled 2 minutes in the future so Postiz processes them.
    """
    import requests
    schedule_time = (datetime.now(timezone.utc) + timedelta(minutes=2))\
        .strftime("%Y-%m-%dT%H:%M:%S.000Z")

    body = {
        "type": "schedule",
        "date": schedule_time,
        "shortLink": False,
        "tags": [],
        "posts": [
            {
                "integration": {"id": FB_INTEGRATION_ID},
                "value": [{
                    "content": caption_fb,
                    "image": [{"id": upload_data["id"], "path": upload_data["path"]}]
                }],
                "settings": {"__type": "facebook"}
            },
            {
                "integration": {"id": IG_INTEGRATION_ID},
                "value": [{
                    "content": caption_ig,
                    "image": [{"id": upload_data["id"], "path": upload_data["path"]}]
                }],
                "settings": {"__type": "instagram", "post_type": "post"}
            }
        ]
    }

    resp = requests.post(
        f"{POSTIZ_URL}/api/public/v1/posts",
        headers={
            "Authorization": API_KEY,
            "Content-Type": "application/json"
        },
        json=body,
        timeout=30
    )

    if resp.status_code not in (200, 201):
        raise Exception(f"Post failed ({resp.status_code}): {resp.text[:500]}")

    result = resp.json()
    fb_id = next(
        (p["postId"] for p in result if p["integration"] == FB_INTEGRATION_ID),
        "?"
    )
    ig_id = next(
        (p["postId"] for p in result if p["integration"] == IG_INTEGRATION_ID),
        "?"
    )
    print(f"  [post] FB={fb_id}  IG={ig_id}")
    return fb_id, ig_id


def process_one(service, row_idx, row):
    """Upload + Post for a single row. Returns True on success."""
    num     = row[COL_POST_NUM] if len(row) > COL_POST_NUM else ""
    name    = row[COL_NAME]     if len(row) > COL_NAME     else ""
    caption = row[COL_CAPTION]  if len(row) > COL_CAPTION  else ""
    hg_path = row[COL_HEYGEN]   if len(row) > COL_HEYGEN   else ""
    fn_path = row[COL_FINAL]    if len(row) > COL_FINAL    else ""

    # Pick the best video file
    video = fn_path if fn_path and os.path.exists(fn_path) else \
            hg_path if hg_path and os.path.exists(hg_path) else None
    if not video:
        print(f"  SKIP #{num}: no video file")
        return False

    cap = caption if caption else name
    print(f"\n{'='*60}")
    print(f"#{num}: {name}")
    print(f"  Video: {video}")
    print(f"  Caption: {cap[:80]}")

    try:
        # 1. Upload to Postiz
        upl = postiz_upload(video)

        # 2. Create post (FB + IG in one call)
        fb_id, ig_id = postiz_create_post(upl, cap, cap)

        # 3. Update sheet
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        sheet_write(service, row_idx, "W", f"FB:{fb_id} @ {ts}")
        sheet_write(service, row_idx, "X", f"IG:{ig_id} @ {ts}")

        print(f"  ✓ #{num} → FB + IG posted")
        return True

    except Exception as e:
        print(f"  ✗ #{num} failed: {e}")
        return False


def main():
    service = get_sheets_service()
    ensure_columns(service)
    rows = get_rows(service)

    # ── Parse mode ──
    mode = "next"
    specific = None
    if len(sys.argv) > 1:
        a = sys.argv[1]
        if a == "--next":   mode = "next"
        elif a == "--all":  mode = "all"
        else:
            try:
                specific = int(a); mode = "specific"
            except ValueError:
                print("Usage: postiz_post.py [post_number|--next|--all]"); return

    # ── Find candidates ──
    candidates = []
    for i, row in enumerate(rows):
        r = i + 2  # sheet row (header=1)
        num = row[COL_POST_NUM] if len(row) > COL_POST_NUM else ""
        st  = row[COL_STATUS]   if len(row) > COL_STATUS   else ""
        hfb = len(row) > COL_FACEBOOK  and bool(row[COL_FACEBOOK])
        hig = len(row) > COL_INSTAGRAM and bool(row[COL_INSTAGRAM])

        if not num:
            continue

        if mode == "specific":
            if str(num) == str(specific):
                candidates.append((r, row)); break
        elif mode == "next":
            if st == "Processed" and not (hfb and hig):
                candidates.append((r, row)); break
        elif mode == "all":
            if st == "Processed" and not (hfb and hig):
                candidates.append((r, row))

    if not candidates:
        print("No videos to post."); return

    ok = 0
    for r, row in candidates:
        if process_one(service, r, row):
            ok += 1
        time.sleep(2)

    print(f"\n{'='*60}\nDone. {ok}/{len(candidates)} posted.")


if __name__ == "__main__":
    main()
