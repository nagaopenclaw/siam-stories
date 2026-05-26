# Batch Video Assembly — ffmpeg Filter Complex Pitfall

## Problem: `filter_complex_script` Broken in ffmpeg 7.1.4

ffmpeg 7.1.4 on Debian 13 consistently fails with "Invalid argument" for `-filter_complex_script` with complex filter chains. Also affects `-filter_complex` when passed via shell or file.

## Solution

Pass filter string as direct Python subprocess argument:

```python
ff = "".join(filter_parts)
cmd = ["ffmpeg", "-y"]
for img in images:
    cmd.extend(["-loop", "1", "-i", img])
cmd.extend(["-filter_complex", ff, ...])
r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
```

## Image Count Limit

Max **8 images** for xfade chains. More exceeds ffmpeg's argument length limit. Proven: 44/44 videos succeeded with MAX_IMAGES=8.

## Proven Batch Assembly Pipeline

Two-step approach (gold standard from `travel-short-video/templates/make_video.py`):

### Step 1: Base video (images + xfade + drawtext)
- Use HeyGen video duration to calculate `idur = heygen_dur / n_images` (target ~5.6s per shot)
- Build zoompan + xfade + drawtext filter chain
- Slow linear zoom: `z='{z}'` where z increments by 0.0005 per step
- Every 3rd image zooms OUT (start zoomed in, zoom out)
- Crossfade: `xfade=transition=fade:duration=0.5:offset={off}`
- Drawtext for display name (top-left, shadow, box background)
- Use NVENC: `-c:v h264_nvenc -preset p4 -tune hq`
- Output: 1080x1920

### Step 2: Overlay HeyGen + ASS subtitles
- HeyGen avatar: circular crop, bottom-right placement (see Avatar Gold Standard in SKILL.md)
- ASS karaoke subtitles with Garuda font
- Mix HeyGen audio (voiceover) with background music
- `-c:v h264_nvenc` for final output

### Complete subprocess pattern:
```python
cmd = ["ffmpeg", "-y",
    "-i", base_video,
    "-i", heygen_video,
    "-i", ass_file,
    "-i", music_file,
    "-filter_complex", filter_string,
    "-map", "[v_out]", "-map", "[a_out]",
    "-c:v", "h264_nvenc", "-preset", "p4", "-tune", "hq",
    "-c:a", "aac", "-b:a", "128k",
    "-shortest",
    output_path]
```

## ASS File Matching

Match by post_number prefix: `Karaoke_{pn}_*.ass`. Do NOT match by slug.

## Sanitize Display Names

```python
text = text.replace("'", "").replace(":", "—")
```
