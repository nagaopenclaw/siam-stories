# Image Licensing and YouTube Monetization

## Purpose
This document defines the image sourcing standard for Siam Stories so rendered videos are safe for commercial YouTube publishing.

This is an operational policy, not legal advice.

## Allowed Image Licenses
Use these license classes:
- Pixabay License
- Pexels License
- Public Domain / CC0
- CC BY (2.0/3.0/4.0)
- CC BY-SA (2.0/3.0/4.0)

## Blocked Image Licenses
Do not use:
- All Rights Reserved
- Unknown / unverifiable license
- Editorial-only assets
- CC BY-NC, CC BY-NC-SA, CC BY-NC-ND
- CC BY-ND

If the source page does not clearly expose creator and license URL, skip the image.

## Place-Correctness Rule
Every file in `Thai_Landmarks_Assets/{landmark_id}` must be about that same landmark/place.

Minimum place checks:
1. Title/category/description includes the target place terms.
2. No known-conflict place terms (for example a different province/island name).
3. Manual visual spot-check for each folder before final render.

## Required License Manifest
For each landmark folder, store:
- `Thai_Landmarks_Assets/_license_manifests/{landmark_id}_manifest.csv`

Required columns:
- `local_file`
- `landmark_id`
- `source_page_url`
- `direct_image_url`
- `creator`
- `license_short`
- `license_url`
- `retrieved_at_utc`
- `notes`

## YouTube Upload Requirements
Before upload:
1. Verify every used image has a manifest row.
2. Verify no blocked licenses are present.
3. Verify manifest rows map to actual files on disk.
4. Generate attribution text for CC BY / CC BY-SA files.

Description block format:

```text
Image Credits:
- {landmark} - "{title}" by {creator}, {license_short} ({license_url}), source: {source_page_url}
```

## Notes by Source
- Pixabay/Pexels: commercial use is generally allowed by platform license terms. Keep source URL and creator in manifest anyway.
- CC BY: attribution required.
- CC BY-SA: attribution required. Keep an edit trail in `notes` (crop/zoom/color edits). If obligations are unclear for a use case, replace with CC0/PD/Pixabay/Pexels asset.

## Fail-Closed Rule
If there is any uncertainty about license or ownership:
- Do not render with that file.
- Replace with a clearly licensed alternative.
