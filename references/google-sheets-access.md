# Google Sheets Access for Siam Stories

## Credentials Location

- OAuth token: `/opt/data/google_token.json`
- Client secret: `/opt/data/google_client_secret.json`
- Sheet ID: `14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc`
- GID (Sheet1): `312859125`

## Dependencies

```
uv pip install gspread google-auth google-auth-oauthlib
```

If the main venv is root-owned, create a temp venv:
```
uv venv /tmp/caption_venv --python 3.13
uv pip install --python /tmp/caption_venv/bin/python3 gspread google-auth google-auth-oauthlib
```

**`execute_code` sandbox limitation:** The `execute_code` tool runs in a minimal Python sandbox that does NOT have `gspread` or `google-api-python-client` installed, and the main venv at `/opt/hermes/.venv` is root-owned (cannot `uv pip install` into it). For any sheet read/write that requires gspread:

1. Write your Python script to a temp file (e.g. `/tmp/sheet_update.py`)
2. Run it via `terminal` with the temp venv's Python: `/tmp/caption_venv/bin/python3 /tmp/sheet_update.py`
3. Create the temp venv once per session and reuse it

For YouTube uploads via `upload_youtube.py`, also install `google-api-python-client` in the same temp venv:
```
uv pip install --python /tmp/caption_venv/bin/python3 google-api-python-client
```

## Connection Pattern

```python
import gspread, json
from google.oauth2.credentials import Credentials

with open('/opt/data/google_token.json') as f:
    token_data = json.load(f)
with open('/opt/data/google_client_secret.json') as f:
    client_secret = json.load(f)
installed = client_secret['installed']
```python
creds = Credentials(
    token=token_data['token'],
    refresh_token=token_data['refresh_token'],
    token_uri=token_data['token_uri'],
    client_id=installed['client_id'],
    client_secret=installed['client_secret'],  # ← key name is 'client_secret', NOT 'secret'
    scopes=token_data.get('scopes', ['https://www.googleapis.com/auth/spreadsheets']),
)
```
sh = gc.open_by_key('14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc')
ws = sh.get_worksheet_by_id(312859125)
```

## Batch Cell Update Pattern

```python
cells = [gspread.Cell(row=row_num, col=col_num, value=value) for ...]
BATCH_SIZE = 100
for i in range(0, len(cells), BATCH_SIZE):
    batch = cells[i:i+BATCH_SIZE]
    ws.update_cells(batch, value_input_option='USER_ENTERED')
    time.sleep(1)
```

Row numbers are 1-indexed (header = row 1, data starts row 2).
Col T (Caption) = col 20.

## CSV Export (no auth needed)

```bash
curl -sL "https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={GID}" -o /tmp/sheet_data.csv
```

Use this for bulk reads — faster than cell-by-cell API calls. Then only use the write API for updates.
