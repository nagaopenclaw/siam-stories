# HeyGen V1 Word Timing API

The V1 API (`api2.heygen.com/v1/pacific/collaboration/video.details`) returns **word-level timing data** needed for karaoke ASS subtitles. This endpoint works WITHOUT fresh cookies — the basic auth headers (`x-space-id`, `x-zid`, `x-ver`) are sufficient.

## Endpoint

```
GET https://api2.heygen.com/v1/pacific/collaboration/video.details?item_id={video_id}
```

## Required Headers

| Header | Value |
|--------|-------|
| `accept` | `application/json` |
| `origin` | `https://app.heygen.com` |
| `x-space-id` | `871b5748dc8641a488189fc019dc64f6` |
| `x-zid` | `48f77545ce3f47c58abdb150e68a1fde` |
| `x-ver` | `4.1.0` |
| `x-last-build` | `1777665061472` |
| `cookie` | `heygen_session=...` (any value — not actually validated) |

## Response Structure

```json
{
  "code": 100,
  "data": {
    "meta": {
      "draft": {
        "text_draft": {
          "script": {
            "timeline": ["element_id_1", "element_id_2"]
          }
        },
        "metadata": {
          "element_id_1": {
            "words": [
              {"word": "Welcome", "start_time": 0.0, "end_time": 0.399},
              {"word": "to", "start_time": 0.452, "end_time": 0.558}
            ],
            "duration": 5.0
          }
        }
      }
    }
  }
}
```

The `words` array contains `<start>` and `<end>` boundary markers — filter them out.

## Word Timing → ASS Karaoke

Each word gets a `\kf{N}` tag where `N = ceil((end_time - start_time) * 100)` in centiseconds.

**Space insertion is CRITICAL**: The API returns individual words WITHOUT spaces. Each `\kf{N}word ` block must have a trailing space appended, or all words concatenate into an unreadable string.

```python
kf_line = ''.join(f"{{\\kf{cs}}}{word} " for word in words).rstrip(' ')
```

## Batch Workflow

All processed entries have HGtaskIDs in column O of the sheet. To regenerate all ASS files with proper word timing:

1. Read sheet → collect all HGtaskIDs
2. For each ID: call V1 API → extract words → generate karaoke ASS
3. Skip entries that already have `\kf` tags in their ASS file
4. Save to `Thai_Travel_Assets/Subs/Karaoke_{pn}_{Display_Name}_{hgid[:8]}.ass`

Run the script `/tmp/heygen_karaoke_ass.py` — it handles the full batch (280+ entries in ~3 min).
