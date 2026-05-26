# YouTube Audio Library Scraper — yt-dlp Based

## Technique

Use yt-dlp's `ytsearch` extractor to find YouTube Audio Library tracks by genre, then download as MP3. No YouTube API key needed.

## Search Queries

For each genre, search multiple queries to maximize coverage:
```
"Audio Library ambient no copyright"
"Audio Library epic cinematic powerful" 
"Audio Library funny comedy"
```

Filter results to keep only tracks uploaded by known Audio Library uploaders:
- `Audio Library`
- `YouTube Audio Library`
- `Audio Library Plus`
- `Audio Library Beats`

## Download

```bash
yt-dlp -x --audio-format mp3 --audio-quality 192K \
  -o "/path/{video_id}_{title}.mp3" \
  "https://www.youtube.com/watch?v={video_id}"
```

## Parallel Execution

Search and download are separate phases:
1. Search all genres in parallel (ThreadPoolExecutor, 6 workers) — each query returns up to 100 results
2. Download all found tracks (ThreadPoolExecutor, 4 workers) — deduplicated by video ID
3. Track progress by counting MP3s in genre output directories

## Results (2026-05-25 run)

| Genre | Raw Downloads | Curated |
|-------|-------------|---------|
| ambient | 117 | 40 |
| epic | 145 | 38 |
| funny | 67 | 36 |
| mystery | 109 | 58 |
| peaceful | 41 | 30 |
| sorrow | 90 | 27 |
| thriller | 64 | 30 |
| upbeat | 132 | 28 |
| **TOTAL** | **765** | **287** |

## Curation

After raw download, curate by selecting the best tracks from each genre (avoid duplicates, prefer tracks 60-400s duration, exclude tutorials/playlists/remixes). Copy curated tracks to `Thai_Travel_Music/{genre}/` with clean names.

## Usage

The `get_music(genre)` function in `make_video.py` randomly selects from the top 5 longest tracks in the genre folder — not always the single longest:
```python
tracks.sort(key=lambda x: x[1], reverse=True)
top_n = tracks[:min(5, len(tracks))]
return random.choice(top_n)[0]
```

## Files

- `/opt/data/workspace/YT_AUDIO/{genre}/` — raw downloads (765 total)
- `/opt/data/workspace/Thai_Travel_Shorts/Thai_Travel_Music/{genre}/` — curated library (287 tracks)
- `/opt/data/workspace/Thai_Travel_Shorts/yt_library_scraper_v3.py` — scraper script

## Pitfalls

- **Music doesn't match video duration**: The video is 30-180s but plays 1 full music loop. The music is ducked to 12% volume under the HeyGen voiceover — most tracks work as long as they're in the right mood.
- **Content ID claims**: Some YouTube Audio Library tracks registered in Content ID. Flags caught by monitoring. Replace flagged tracks.
- **Pixabay music**: Avoid — many are Content ID registered. YouTube Audio Library is safer.