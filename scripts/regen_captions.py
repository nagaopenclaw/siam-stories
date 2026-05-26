#!/usr/bin/env python3
"""
Regenerate all degraded/batch captions to gold-standard format.
Gold standard = Hook from script first sentence + 🇹🇭 + 📍 + highlights + 🎬 CTA + genre hashtags.

Reads from CSV export of sheet, generates new captions, pushes to Google Sheet col T.

Usage:
  1. Download CSV: curl -sL "https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={GID}" -o /tmp/sheet_data.csv
  2. Run: python3 regen_captions.py
  3. Push: python3 regen_captions.py --push

Requires: gspread, google-auth, google-auth-oauthlib
Token files: /opt/data/google_token.json, /opt/data/google_client_secret.json
"""

import csv
import re
import json
import time
import sys
import os

SHEET_ID = '14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc'
GID = 312859125
CSV_PATH = '/tmp/sheet_data.csv'
UPDATES_PATH = '/tmp/caption_updates.json'

# Genre → hashtag mapping (from references/caption-patterns.md)
GENRE_HASHTAGS = {
    'epic':       '#EpicThailand #History #Ancient #ThaiHistory',
    'peaceful':   '#Peaceful #Temple #Spiritual #Meditation',
    'mystery':    '#Mystery #HiddenGems #SecretPlaces #UntoldStories',
    'ambient':    '#BeachParadise #IslandLife #OceanView #Tropical',
    'upbeat':     '#TravelFun #Markets #StreetFood #NightLife',
    'sorrow':     '#History #Ancient #Ruins #LostKingdom',
    'thriller':   '#Adventure #Nature #Wildlife #Explore',
    'funny':      '#TravelFun #Markets #ThaiStreetFood #LocalLife',
}

PILLAR_HASHTAGS = '#Thailand #TravelThailand'
FALLBACK_TAGS = '#Thailand #Travel #Explore'


def extract_first_sentence(script):
    """Extract the first sentence from the script for use as caption hook."""
    if not script:
        return ''
    match = re.match(r'^(.+?(?<=[.!?]))\s+(?=[A-Z])', script, re.DOTALL)
    if match:
        sentence = match.group(1).strip()
        sentence = ' '.join(sentence.split())
        return sentence
    text = ' '.join(script[:200].split())
    if len(text) >= 200:
        last_space = text.rfind(' ')
        if last_space > 100:
            text = text[:last_space]
    return text.strip()


def truncate_hook(hook, max_len=120):
    """Truncate hook to max_len, breaking at word boundary."""
    if len(hook) <= max_len:
        return hook
    truncated = hook[:max_len]
    last_space = truncated.rfind(' ')
    if last_space > max_len * 0.6:
        truncated = truncated[:last_space]
    return truncated.strip() + '...'


def slug_to_display(slug):
    """Convert content_title slug to readable display name."""
    if not slug:
        return ''
    name = slug.replace('_', ' ')
    name = name.title()
    name = re.sub(r'\bWat\b', 'Wat', name)
    name = re.sub(r'\bKoh\b', 'Koh', name)
    name = re.sub(r'\bRama\s+([IVX]+)\b', r'Rama \1', name)
    return name


def clean_highlights(highlights):
    """Clean up highlights text - fix spacing, skip raw data dumps."""
    if not highlights:
        return ''
    h = highlights.strip().rstrip('.')
    h = re.sub(r',(?!\s)', ', ', h)
    # Skip if looks like raw data (hectares, criteria references)
    if re.search(r'\d{3,}\s*ha\b', h) and len(h) > 80:
        return ''
    if 'criteria i' in h.lower() and 'iii' in h.lower():
        return ''
    return h


def make_gold_caption(script, display_name, content_title, genre, highlights):
    """Generate a gold-standard caption from script."""
    hook = extract_first_sentence(script)
    hook = truncate_hook(hook)
    if not hook:
        return ''

    location = display_name if display_name else slug_to_display(content_title)
    highlights_text = clean_highlights(highlights)
    genre_lower = (genre or '').lower().strip()
    genre_tags = GENRE_HASHTAGS.get(genre_lower, FALLBACK_TAGS)

    parts = [f"{hook} 🇹🇭", "", f"📍 {location}"]
    if highlights_text:
        parts.extend(["", highlights_text])
    parts.extend(["", "🎬 Full story in the video!", "", f"{genre_tags} {PILLAR_HASHTAGS}"])
    return '\n'.join(parts)


def needs_update(caption, script):
    """Check if a caption needs regeneration."""
    if not caption:
        return True
    if '🇹🇭' not in caption:
        return True
    # Thai caption for English script
    if len(re.findall(r'[\u0E00-\u0E7F]', caption)) > 20:
        return True
    return False


def generate():
    """Generate captions for all rows needing update."""
    rows = []
    with open(CSV_PATH, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        for row in reader:
            rows.append(row)

    print(f"Loaded {len(rows)} rows from CSV")

    updates = []
    for i, r in enumerate(rows):
        pn = r[0].strip() if len(r) > 0 else ''
        dn = r[2].strip() if len(r) > 2 else ''
        ct = r[1].strip() if len(r) > 1 else ''
        genre = r[6].strip() if len(r) > 6 else ''
        highlights = r[8].strip() if len(r) > 8 else ''
        script = r[9].strip() if len(r) > 9 else ''
        caption = r[19].strip() if len(r) > 19 else ''

        if not script:
            continue

        if needs_update(caption, script):
            new_caption = make_gold_caption(script, dn, ct, genre, highlights)
            if new_caption:
                updates.append((i, pn, new_caption))

    print(f"Generated {len(updates)} new captions")

    with open(UPDATES_PATH, 'w', encoding='utf-8') as f:
        json.dump([{'row': idx+2, 'post': pn, 'caption': cap} for idx, pn, cap in updates],
                  f, ensure_ascii=False, indent=2)

    # Show samples
    for idx, pn, cap in updates[:3]:
        print(f"\n--- Post #{pn} ---")
        print(cap[:200])

    return updates


def push():
    """Push generated captions to Google Sheet."""
    import gspread
    from google.oauth2.credentials import Credentials

    with open(UPDATES_PATH, 'r', encoding='utf-8') as f:
        updates = json.load(f)
    print(f"Loaded {len(updates)} caption updates")

    with open('/opt/data/google_token.json', 'r') as f:
        token_data = json.load(f)
    with open('/opt/data/google_client_secret.json', 'r') as f:
        client_secret = json.load(f)
    installed = client_secret['installed']

    creds = Credentials(
        token=token_data['token'],
        refresh_token=token_data['refresh_token'],
        token_uri=token_data['token_uri'],
        client_id=installed['client_id'],
        client_secret=installed['client_secret'],
        scopes=token_data.get('scopes', ['https://www.googleapis.com/auth/spreadsheets']),
    )

    gc = gspread.authorize(creds)
    sh = gc.open_by_key(SHEET_ID)
    ws = sh.get_worksheet_by_id(GID)
    print(f"Connected to sheet: {sh.title}, worksheet: {ws.title}")

    # Col T = column 20 (1-indexed)
    cells = [gspread.Cell(row=u['row'], col=20, value=u['caption']) for u in updates]

    BATCH_SIZE = 100
    total = 0
    for i in range(0, len(cells), BATCH_SIZE):
        batch = cells[i:i+BATCH_SIZE]
        try:
            ws.update_cells(batch, value_input_option='USER_ENTERED')
            total += len(batch)
            print(f"  Batch {i//BATCH_SIZE+1}: {len(batch)} cells OK")
        except Exception as e:
            print(f"  Batch {i//BATCH_SIZE+1} ERROR: {e}")
            time.sleep(2)
            try:
                ws.update_cells(batch, value_input_option='USER_ENTERED')
                total += len(batch)
                print(f"  Retry OK")
            except Exception as e2:
                print(f"  Retry FAILED: {e2}")
        time.sleep(1)

    print(f"\nUpdated {total}/{len(cells)} cells")


if __name__ == '__main__':
    if '--push' in sys.argv:
        push()
    else:
        generate()
