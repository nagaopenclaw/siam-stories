# Thumbnail Generation — Batch Workflow

## Goal

Create YouTube Shorts thumbnails (1080×1920) for each landmark using the existing scenic photo as background, with branded teaser text overlay.

## Where the Script Lives

`/opt/data/workspace/Thai_Travel_Shorts/batch_thumbnails.py` — full batch generator.

## Image Composition

1. **Background**: cover-crop the best scenic image from `Thai_Landmarks_Assets/{lid}/` to 9:16 (1080×1920). Never squeeze — always resize then center-crop.
2. **Dark overlay**: 470px tall, opacity 180, positioned at y=1450 (bottom third).
3. **Gold accent bar**: 4px tall, #FFB300, at y=1447.
4. **Teaser text**: gold (#FFB300), positioned at y=1475, auto-fit if >980px wide.
5. **Display Name**: white (#FFFFFF), at y=1610, truncated to 40 chars.
6. **Channel tag**: `Siam Stories  #{post_number}`, grey (#AAAAAA), at y=1690.

## Teaser Text

Each landmark needs a short 1-3 word teaser. Stored in a TEASERS dict keyed by post_number:

```python
TEASERS = {
    "175": "WOODEN WONDER",
    "176": "MEKONG HOLES",
    ...
}
```

Teaser should be a punchy keyword from the script. Max ~20 chars for the large font.

## Creating New Thumbnails

For a batch of new entries, run a script that:
1. Reads the sheet for the new entries
2. Finds the first scenic photo in `Thai_Landmarks_Assets/{content_title}/`
3. Cover-crops to 1080×1920
4. Draws dark overlay + gold accent bar
5. Draws teaser (gold), display name (white), channel tag (grey)
6. Saves to `Thai_Travel_Assets/Thumbnails/Thumbnail_{post_number}_{safe_name}.jpg`
7. Updates sheet column P with the filename

## Pitfalls

1. **Never squeeze** images — always cover-crop (resize then center-crop)
2. **Auto-fit text** — reduce font iteratively until text fits within 980px width
3. **No photo available** — fall back to gradient background (#1A1A2E → #16213E)
4. **Update sheet column P** after generation so the upload scripts can find the thumbnail
