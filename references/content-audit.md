# Content Audit & Cleanup Workflow

## When to Audit

- After any large batch append (>15 entries)
- When the user reports fabricated/hallucinated content
- When duplicate entries or zero-script entries are discovered

## Audit Script

Run `/tmp/audit_sheet.py` to check for quality issues:

```bash
python3 /tmp/audit_sheet.py
```

This checks:
- Empty scripts (column J)
- Scripts shorter than 80 chars
- Template filler patterns ("Temple Point", "Beach Point", etc.)
- Duplicate title_ids (same landmark added twice)
- Duplicate Display Names

## Fixing Issues

### 1. Deleting Bad Rows

Use the Google Sheets API `deleteDimension` method. **Always delete from bottom to top** so row indices don't shift:

```python
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SHEET_ID = '...'
creds = Credentials.from_authorized_user_info(json.load(open('/opt/data/google_token.json')))
if creds.expired: creds.refresh(Request())
service = build('sheets', 'v4', credentials=creds)

# Find the sheet's internal ID
spreadsheet = service.spreadsheets().get(spreadsheetId=SHEET_ID).execute()
sheet_id = next(s['properties']['sheetId'] for s in spreadsheet['sheets'] if s['properties']['title'] == 'Sheet1')

# Delete posts #601-#700 (indices 601-700 in data, 0-indexed)
for end_idx in range(700, 599, -5):
    start = end_idx - 4
    body = {'requests': [{
        'deleteDimension': {
            'range': {
                'sheetId': sheet_id,
                'dimension': 'ROWS',
                'startIndex': start,
                'endIndex': end_idx + 1
            }
        }
    }]}
    service.spreadsheets().batchUpdate(spreadsheetId=SHEET_ID, body=body).execute()
```

### 2. Finding Data Indices

The sheet rows are 0-indexed with header at index 0:
- Post #1 → data index 1 (sheet row 2)
- Post #N → data index N (sheet row N+1)

To find where a post number lives after rows have been deleted:

```python
result = service.spreadsheets().values().get(spreadsheetId=SHEET_ID, range='Sheet1!A:A').execute()
rows = result.get('values', [])
for i, r in enumerate(rows):
    if r and r[0] == '601':
        print(f'post #601 at data index {i}')
```

### 3. Writing Replacement Scripts

For entries with short/empty scripts, research the landmark and update:

```python
updates = [
    {'range': f'Sheet1!J{row}', 'values': [[new_script]]},    # column J
    {'range': f'Sheet1!M{row}', 'values': [[new_tts_th]]},   # column M
    {'range': f'Sheet1!K{row}', 'values': [['✅ Long Story Written']]},  # column K
]
body = {'valueInputOption': 'RAW', 'data': updates}
service.spreadsheets().values().batchUpdate(spreadsheetId=SHEET_ID, body=body).execute()
```

## Common Patterns

### Pattern 1: Template Spam
300 entries with identical names ("Temple Point", "Beach Point", "Mountain Trail") and identical scripts. Delete entirely.

### Pattern 2: Animal-Variant Spam
50+ entries named "Prasat Hin [Animal] Temple" — only the animal name changes, the "script" is the same 12-17 chars. Delete entirely.

### Pattern 3: Zero-Script Entries
Entries where column J is empty. Either write a proper script or delete.

### Pattern 4: Duplicate Landmarks
Same title_id appearing at two post numbers (e.g. both #1 and #88 for Grand Palace). These were added in separate batches. Either merge or keep both with different scripts.

## Verification

After cleanup:
```bash
# Check remaining count
result = service.spreadsheets().values().get(...)
count = len(result.get('values', [])) - 1

# Verify no short scripts remain
bad = [r for r in rows if len(r[9]) < 50]  # column J
```
