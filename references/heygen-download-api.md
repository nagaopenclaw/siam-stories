# HeyGen Video Download via Cookie API

## Endpoint

```
GET https://api2.heygen.com/v1/pacific/collaboration/video.details
Params: item_id={HGtaskID}
Headers:
  accept: application/json
  origin: https://app.heygen.com
  referer: https://app.heygen.com/
  user-agent: Mozilla/5.0
  cookie: {cookie_string}
```

Response contains `data.video_url` — the direct download URL for the rendered MP4.

## Authentication

Uses cookies extracted from a browser session on `app.heygen.com`. Cookie file format is Netscape (tab-separated, from browser export):

```
.heygen.com	TRUE	/	FALSE	1702512000	x-movio-v-id	V6xcR1KwUwVrO9B6lVrupC2z1ZjPsrFR
```

Parsed to `x-movio-v-id=...; heygen_space=...; heygen_session=...` header string.

## Current Cookie File

`/opt/data/naka-phayakon-squad/shared-workspace/marketing/input/11-4-26heygen_cookies.txt`

Tested working as of May 19, 2026. Cookies expire after 24-48 hours — refresh from a new browser session when API returns non-200.

## Python Download Pattern

```python
import requests

# Parse cookie file
with open('/path/to/heygen_cookies.txt') as f:
    lines = [l.strip() for l in f.read().splitlines() if l.strip() and not l.startswith('#')]
cookies_list = []
for line in lines:
    parts = line.split('\t')
    if len(parts) >= 7:
        cookies_list.append(f'{parts[5].strip()}={parts[6].strip()}')
cookie_str = '; '.join(cookies_list)

# Get download URL
resp = requests.get(
    'https://api2.heygen.com/v1/pacific/collaboration/video.details',
    params={'item_id': hgtask_id},
    headers={
        'accept': 'application/json',
        'origin': 'https://app.heygen.com',
        'referer': 'https://app.heygen.com/',
        'user-agent': 'Mozilla/5.0',
        'cookie': cookie_str,
    },
    timeout=30
)
video_url = resp.json()['data']['video_url']

# Download video
r = requests.get(video_url, timeout=120)
with open(output_path, 'wb') as f:
    f.write(r.content)
```

## Pitfalls

- **Cookies expire quickly** (24-48h). If download fails with 401/403, extract fresh cookies from a logged-in browser session at `app.heygen.com`.
- **HGtaskID is column O** in the Siam Stories sheet. Not all entries have one - only those with "Voiced by Heygen" or "Processed" post_status.
- **video_url may be null** if the render is still processing on Heygen's side. Check `status: completed` in the response first.
- **Filename convention**: Save as `{post_number}_{Display_Name}_TTS.mp4` to match the Siam Stories assembly pipeline expectations.
- **After download**: Update sheet column N to "Processed" and column Q to the file path.
