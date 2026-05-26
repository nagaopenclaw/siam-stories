# Display Name Convention (Column C)

## Goal

The Display Name (column C) is used in:
- **Video filenames**: `{post_number}_{Display_Name}_TTS_final.mp4`
- **YouTube titles**: `{hook} — {Display_Name} 🇹🇭 #shorts`
- **TikTok titles**: `{Display_Name}` (standalone, no prefixes)

The name should make the viewer ask "why?" or "how?" — not just describe what the landmark is.

## Convention

### DO: Pull a hook from the script's opening

The first sentence of the script contains the most surprising/unique fact. Extract 2-6 words from it.

```
Script: "In the year 1782, King Rama I looked across the Chao Phraya River and decided to build a palace. But the Emerald Buddha inside isn't emerald — it's jade."
Name:    "Not Emerald — Jade"  ✓

Script: "Maya Bay was an obscure cove until 2000 when 'The Beach' made it world-famous. Within years, it received 5,000 visitors daily."
Name:    "The Beach That Was Closed to Save It"  ✓

Script: "King U Thong founded Wat Yai Chai Mongkhon in 1357 to commemorate a victory. But the real story is about a monk who sat in meditation for so long, birds nested in his robes."
Name:    "The Victory Temple of King U Thong"  ✓
```

### DON'T: Use the plain landmark name

```
"The Grand Palace"          ✗ — tells nothing
"Wat Pho"                   ✗ — viewer doesn't know the name yet
"Maya Bay"                  ✗ — no hook
```

### DO: Be specific and surprising

```
"The 92-Meter Seated Buddha"        ✓ — number hooks
"The Bridge Built Through Hell"     ✓ — contrast hooks
"The Island That Time Forgot"       ✓ — superlative hooks
"Where Opium Became Strawberries"   ✓ — transformation hooks
```

### DON'T: Use generic descriptions

```
"A Beautiful Temple in Bangkok"     ✗ — too generic
"A Nice Beach in Krabi"             ✗ — tells nothing unique
"An Old Historical Park"            ✗ — could be anything
```

### DO: Check for duplicates

Before setting a name, check all existing column C values. If your name already exists, differentiate with a location or more specific fact:

```
Conflict: "The Giant Reclining Buddha" → both Wat Pho and Wat Lokaya Sutha
Fix:  "The 46-Meter Reclining Buddha"   (Wat Pho — includes scale)
Fix:  "Ayutthaya's Giant Reclining Buddha"  (Wat Lokaya Sutha — includes location)
```

## Filename Safety Rules

Display Name becomes part of the filename `{num}_{Name}_TTS_final.mp4`. Avoid these characters:
```
/ : * ? " < > |   — will break filesystem paths
```

Safe characters:
```
Letters, numbers, spaces, commas, apostrophes, dashes, underscores, parentheses, ampersands
```

## Examples from Existing Entries

```
#1   Not Emerald — Jade
#6   The Golden Buddha Hidden in Plaster
#20  The Buddha Head in the Banyan Roots
#47  Where the Full Moon Party Was Born
#57  The Bay That Changed an Island
#74  The Island Made Famous by 007
#86  The Bridge Built Through Hell
#144 The Most Photographed Bay in Thailand
#156 The Beach That Was Closed to Save It
#175 Wooden Temple Without Nails
#176 3,000 Holes in the Mekong
#182 The World's Biggest Water Fight
```

## Post-Update: File Rename

If Display Names are updated for entries that already have Heygen MP4s or final videos, rename the actual files to match:

```bash
cd Thai_Travel_Assets/Heygen/
for old_name in *_old_name_TTS.mp4; do
  # rename to match new Display Name
  num=$(echo "$old_name" | sed 's/_.*//')
  mv "$old_name" "${num}_${new_name}_TTS.mp4"
done
```

Same for `Thai_Travel_Videos_Final/*_final.mp4`.
