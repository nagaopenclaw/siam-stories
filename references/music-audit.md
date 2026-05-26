# Music Audit & Copyright Compliance

## Current Library (May 2026)

All 8 genres have 3+ verified royalty-free tracks from Pixabay.

| Genre | Folder | Tracks | Status |
|-------|--------|--------|--------|
| Ambient | ambient/ | 5 | ✅ |
| Epic | epic/ | 5 | ✅ |
| Funny | funny/ | 4 | ✅ |
| Mystery | mystery/ | 3 | ✅ |
| Peaceful | peaceful/ | 4 | ✅ |
| Sorrow | sorrow/ | 5 | ✅ |
| Thriller | thriller/ | 4 | ✅ |
| Upbeat | upbeat/ | 5 | ✅ |

## Verified Track List

### ambient/ (mood: ambient-)
- ambient-516434.mp3 — "The Wind Is Still" by Tenellus
- ambient-517098.mp3 — "Ambient Electronica" by alex-morgan
- ambient-519872.mp3 — "Background Music" by JonasBlakewood
- ambient-523178.mp3 — "LoFi" from Pixabay
- ambient-523576.mp3 — "Meditation Music" from Pixabay

### epic/ (mood: epic-)
- epic-518710.mp3 — "Adventure Dark" by leberch
- epic-522431.mp3 — "Adventure Inspirational"
- epic-522433.mp3 — "Build Up Scenes Love"
- epic-522437.mp3 — "Adventure Motivational"
- epic-522440.mp3 — "Adventure Teaser"

### funny/ (mood: bright-)
- bright-517090.mp3 — "Jazz Bebop Coffee Shop"
- bright-523700.mp3 — "Beats Intro"
- bright-523705.mp3 — "Corporate Corporate"
- bright-524133.mp3 — "Corporate Inspirational"

### mystery/ (mood: mysterious-)
- mysterious-516605.mp3 — "Mystical" by Pixabay
- mysterious-519318.mp3 — "Future Abstract" by leberch
- mysterious-519913.mp3 — "Ambient" by Pixabay

### peaceful/ (mood: peaceful-)
- peaceful-523178.mp3 — "LoFi" from Pixabay
- peaceful-523576.mp3 — "Meditation Music" from Pixabay
- peaceful-517362.mp3 — "Ambient Soundscapes" by alex-morgan
- peaceful-519872.mp3 — "Background Music" by JonasBlakewood

### sorrow/ (mood: sad-)
- sentimental-519613.mp3 — "Solo Piano Depressed" from Pixabay
- sad-516966.mp3 — "Sad LoFi" by AtlasAudio
- sad-519649.mp3 — "Sad Dramatic" by AtlasAudio
- sad-517689.mp3 — "Sorrowful" by leberch
- sad-509805.mp3 — "Sorrow Piano" by AtlasAudio

### thriller/ (mood: suspense-)
- suspense-520374.mp3 — "Dystopian Thriller" by alex-morgan
- suspense-522409.mp3 — "Adventure" from Pixabay
- suspense-522411.mp3 — "Aggressive" from Pixabay
- suspense-524142.mp3 — "Trap" from Pixabay

### upbeat/ (mood: energetic-)
- energetic-518712.mp3 — "Adventure Action" from Pixabay
- energetic-522411.mp3 — "Aggressive" from Pixabay
- energetic-522437.mp3 — "Motivational" from Pixabay
- energetic-522456.mp3 — "Rock Energetic" from Pixabay
- energetic-522477.mp3 — "Rock Sport" from Pixabay

## Copyright & YouTube Content ID

### Pixabay License
All tracks are under the Pixabay Content License:
- Free for commercial use
- No attribution required
- Safe for YouTube monetization
- Content ID is registered so the system knows these are free tracks

### If a Content ID Claim Appears
If YouTube flags a Pixabay track, **do not remove the video**. Instead:
1. Click "Dispute" on the Content ID claim
2. Select "I have a license or permission to use this content"
3. Cite: "This track is licensed under the Pixabay Content License. Downloaded from pixabay.com/music/ with track ID [XXX]"
4. The claim will be released automatically

### Artists to Avoid
**The_Mountain** — this artist has tracks on Pixabay BUT their track "Noir Armada" is distributed on Spotify/YouTube Music through a copyright holder. Their Pixabay tracks are safe, but any non-Pixabay files attributed to The_Mountain should be removed immediately.

### File Naming Convention
All safe files follow: `{mood}-{numeric_id}.mp3`
Example: `epic-522433.mp3` → mood=epic, Pixabay track ID=522433

### Flagged Files (Removed)
The following files were removed because they did NOT follow the naming convention and could not be verified as royalty-free:
- `depressed-piano.mp3` — suspected to contain "Noir Armada" by The_Mountain
- `adventure-suspense.mp3` — untrusted source
- `psychological-horror.mp3` — untrusted source

## Downloading New Tracks

### Via Playwright (Recommended — bypasses Cloudflare)

```python
import asyncio, re, os, base64
from playwright.async_api import async_playwright

async def download_track(track_url, dest_path):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent="Mozilla/5.0...")
        page = await context.new_page()
        await page.goto("https://pixabay.com/music/")
        await page.goto(track_url)
        
        content = await page.content()
        match = re.search(r'"contentUrl"\s*:\s*"([^"]+)"', content)
        mp3_url = match.group(1).replace('\\/', '/')
        
        result = await page.evaluate(f'''async() => {{
            const resp = await fetch("{mp3_url}");
            const blob = await resp.blob();
            const buffer = await blob.arrayBuffer();
            const bytes = new Uint8Array(buffer);
            let binary = '';
            for (let i = 0; i < bytes.length; i++)
                binary += String.fromCharCode(bytes[i]);
            return btoa(binary);
        }}''')
        
        with open(dest_path, 'wb') as f:
            f.write(base64.b64decode(result))
```

### Track URL pattern
`https://pixabay.com/music/{slug}-{track_id}/`

### Save naming
`{mood}-{track_id}.mp3` into the appropriate genre folder.

## Re-rendering After Music Changes

If tracks are added, removed, or changed:
1. Identify all videos in the affected genre from the sheet (column G)
2. The `get_music(genre)` function in `make_video.py` picks the longest track in that genre folder
3. Re-run the batch renderer with the same output filenames (overwrites in-place)
4. Verify re-renders completed: `find Thai_Travel_Videos_Final/ -name "*_final.mp4" -cmin -60 | wc -l`
