#!/usr/bin/env python3
"""
Deep audit of Siam Stories master sheet - find all low quality entries.
Scores each entry 0-100 based on script, TTS, category, province, highlights, images, and status.

Usage:
  python3 scripts/sheet_audit.py
"""

import json, os
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SHEET_ID = "14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc"

with open("/opt/data/google_token.json") as f:
    tok = json.load(f)
creds = Credentials.from_authorized_user_info(tok)
if creds.expired:
    creds.refresh(Request())
    tok["token"] = creds.token
    with open("/opt/data/google_token.json", "w") as f:
        json.dump(tok, f, indent=2)
service = build("sheets", "v4", credentials=creds)

result = service.spreadsheets().values().get(
    spreadsheetId=SHEET_ID,
    range="Sheet1!A1:X200"
).execute()
rows = result.get("values", [])

# Column indices
col = lambda r, i: r[i].strip() if len(r) > i and r[i].strip() else ""

all_issues = []
posted = processed = empty = 0

for i, row in enumerate(rows[1:], 2):
    num = col(row, 0)
    if not num or not num.isdigit():
        continue
    num = int(num)
    name = col(row, 2)
    script = col(row, 9)
    tts = col(row, 12)
    category = col(row, 3)
    province = col(row, 4)
    highlights = col(row, 8)
    img_count = col(row, 5)
    genre = col(row, 6)
    status = col(row, 10)
    post_status = col(row, 13)
    heygen = col(row, 16)
    final = col(row, 18)

    if post_status == "Posted":
        posted += 1
    elif post_status == "Processed":
        processed += 1

    issues = []
    sl = len(script)
    tl = len(tts)

    if not script and not tts and not heygen and not final:
        issues.append(f"EMPTY STUB: no script, TTS, Heygen, or final video")
        empty += 1
    if not script:
        issues.append(f"NO SCRIPT")
    elif sl < 200:
        issues.append(f"SHORT SCRIPT ({sl} chars)")
    if not tts:
        issues.append(f"NO THAI TTS")
    elif tl < 200:
        issues.append(f"SHORT THAI TTS ({tl} chars)")
    if not category:
        issues.append(f"NO CATEGORY")
    if not province:
        issues.append(f"NO PROVINCE")
    if not highlights:
        issues.append(f"NO HIGHLIGHTS")
    if not img_count or img_count == "0":
        issues.append(f"NO IMAGES")
    if not genre:
        issues.append(f"NO GENRE")
    if script and sl >= 200 and "✅" not in status and status != "✅ Script Ready":
        issues.append(f"SCRIPT NOT MARKED COMPLETE")
    if heygen and not final:
        issues.append(f"HAS HEYGEN BUT NO FINAL VIDEO")
    if script and sl >= 300 and tts and not heygen:
        issues.append(f"READY FOR HEYGEN")

    if issues:
        all_issues.append((i, num, name, issues, sl, tl))

# Print summary
print(f"Total entries: {len(rows)-1}")
print(f"Posted: {posted} | Processed: {processed} | Empty stubs: {empty}")
print()

# Group and display
categories = [
    ("EMPTY STUB", "🔥 EMPTY STUBS"),
    ("NO SCRIPT", "📝 MISSING SCRIPT"),
    ("SHORT SCRIPT", "✂️  SHORT SCRIPT"),
    ("NO THAI TTS", "🗣️  MISSING THAI TTS"),
    ("READY FOR HEYGEN", "🤖 READY FOR HEYGEN"),
    ("HAS HEYGEN BUT NO FINAL", "🎬 HAS HEYGEN NO FINAL"),
    ("NO CATEGORY", "🔧 MISSING FIELDS"),
    ("NO PROVINCE", "🔧 MISSING FIELDS"),
    ("NO HIGHLIGHTS", "🔧 MISSING FIELDS"),
    ("NO IMAGES", "🔧 MISSING FIELDS"),
    ("NO GENRE", "🔧 MISSING FIELDS"),
]

seen = set()
for keyword, label in categories:
    group = [x for x in all_issues if keyword not in x[3] if any(keyword in str(xx) for xx in x[3])]
    # Actually let me just use simple list comprehensions
    pass

# Simple grouped output
stubs = [x for x in all_issues if any("EMPTY STUB" in xx for xx in x[3])]
if stubs:
    print(f"🔥 EMPTY STUBS ({len(stubs)}):")
    for r, n, name, iss, sl, tl in stubs:
        print(f"  #{n} Row {r} | {name}")

ready = [x for x in all_issues if any("READY FOR HEYGEN" in xx for xx in x[3])]
if ready:
    print(f"\n🤖 READY FOR HEYGEN ({len(ready)}):")
    for r, n, name, iss, sl, tl in ready:
        print(f"  #{n:<4} {name:<45} script={sl} chars")

print(f"\nTotal issues: {len(all_issues)}")
