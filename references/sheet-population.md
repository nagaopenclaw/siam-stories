# Sheet Population — File Matching Rules

## Goal
For each row in Sheet1 (tab gid=312859125), populate columns Q (Heygen), R (ASS), S (Finished) with the correct file paths.

## Column Q — Downloaded_Heygen

**Match by post_number prefix (column A).**

HeyGen files are named `{post_number}_{Display_Name}_TTS.mp4`.
Example: `1_Grand Palace  Wat Phra Kaew_TTS.mp4`

```python
for f in os.listdir(HEYGEN_DIR):
    if f.endswith('.mp4') and f.startswith(num + '_'):
        # Found match
```

**Do NOT match by content_title or display name** — duplicate landmarks exist with different numbers (e.g. `1_Grand Palace...` and `88_Grand Palace...`). Only post_number is unique.

## Column R — ASS_File

**Match by `Karaoke_{num}_` prefix first, fallback by name.**

ASS files are named `Karaoke_{post_number}_{Display_Name}_{hash}.ass`.
Example: `Karaoke_1_Grand Palace  Wat Phra Kaew_7af120a8.ass`

```python
# Primary: match by number prefix
for f in os.listdir(SUBS_DIR):
    if f.endswith('.ass') and f.lower().startswith('karaoke_' + num + '_'):
        # Found match

# Fallback: normalize both sides, strip parentheticals and hashes
if not found:
    lid_norm = re.sub(r'[^a-z0-9]', '', content_title.lower())
    name_norm = re.sub(r'[^a-z0-9]', '', display_name.lower())
    for f in os.listdir(SUBS_DIR):
        fn = f.lower()
        fn = re.sub(r'^karaoke_\d+_', '', fn)    # strip number
        fn = fn.replace('.ass', '')
        fn = re.sub(r'_[a-f0-9]+$', '', fn)        # strip hash
        fn = re.sub(r'\([^)]*\)', '', fn)           # strip parentheticals
        fn_norm = re.sub(r'[^a-z0-9]', '', fn)
        if lid_norm in fn_norm or fn_norm in lid_norm:
            # Found match
```

## Column S — Finished

**Match by content_title or display_name against the final filename.**

Final files are named `{post_number}_{Display_Name}_TTS_final.mp4`.

```python
lid_norm = re.sub(r'[^a-z0-9]', '', content_title.lower())
for f in os.listdir(FINAL_DIR):
    fn_norm = re.sub(r'[^a-z0-9]', '', f.lower()).replace('final','').replace('tts','')
    if lid_norm in fn_norm or fn_norm in lid_norm:
        # Found match
```

## Column T — Caption (Social Media)

Generate from column J (Story / Voiceover Script):

```python
hook = script.split('.')[0] + '.'
caption = f"{hook} 🇹🇭\n\n📍 {place}\n\n{highlights}\n\n🎬 Full story in the video!\n\n{genre_hashtags} #Wanderlust #ExploreMore"
```

## Column U — YouTube_URL

Written after successful YouTube upload. Format: `https://www.youtube.com/watch?v={video_id}`
