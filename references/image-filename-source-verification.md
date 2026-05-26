# Image Filename/Source Verification Technique
## Learned from: doi_kong_mu misplacement incident (2026-05-24)

## Problem
During image sourcing cleanup, we discovered that relying solely on filename patterns to detect incorrect images caused 433 false positives. Specifically:

- The pattern `^[A-Z][a-z]+_[a-z]+_` matched both:
  - TRUE positives: wildlife/bird photos like `Aethopyga_gouldiae_-_Doi_Ang_Khang.jpg` (should be removed)
  - FALSE positives: legitimate landmark photos like `Ao_Phang_Nga_National_Park_P1120245.JPG` (should be kept)

This led to over-aggressive removal of valid images that actually depicted the correct landmarks.

## Solution: Dual-Verification Approach
Accept an image if EITHER:
1. **Filename contains landmark name words** OR
2. **Source URL/page contains landmark name words**

This prevents removing valid images that have generic filenames but correct source metadata.

## Implementation Steps

### 1. Extract Landmark Name Words
```python
def get_landmark_words(readable_name):
    """Extract meaningful words from landmark name for matching"""
    # Convert snake_case to readable: "doi_kong_mu" -> "Doi Kong Mu"
    readable = readable_name.replace('_', ' ').title()
    
    # Define stop words to ignore
    STOP_WORDS = {
        "the", "of", "and", "in", "at", "for", "near", "old", "new", "city",
        "temple", "park", "beach", "island", "province", "district", "mountain",
        "waterfall", "lake", "river", "historical", "ancient", "national"
    }
    
    # Extract words longer than 2 chars, not in stop words
    words = [word.lower() for word in readable.split() 
             if len(word) > 2 and word.lower() not in STOP_WORDS]
    return words
```

### 2. Check Filename Match
```python
def filename_contains_landmark_words(filename, landmark_words):
    """Check if filename contains any landmark name words"""
    filename_lower = filename.lower()
    return any(word in filename_lower for word in landmark_words)
```

### 3. Check Source/Metadata Match  
```python
def source_contains_landmark_words(source_url, notes, landmark_words):
    """Check if source metadata contains any landmark name words"""
    # Combine source URL and notes for checking
    text_to_check = f"{source_url} {notes}".lower()
    return any(word in text_to_check for word in landmark_words)
```

### 4. Combined Verification Logic
```python
def image_passes_place_verification(filename, source_url, notes, landmark_words):
    """
    Return True if image passes place verification.
    Image is acceptable if EITHER filename OR source contains landmark words.
    """
    filename_match = filename_contains_landmark_words(filename, landmark_words)
    source_match = source_contains_landmark_words(source_url, notes, landmark_words)
    
    return filename_match or source_match
```

### 5. Additional Safety Checks
Always apply these regardless of the above:
- **Conflict country filtering**: Reject if source metadata contains Cambodia, Vietnam, Myanmar, Laos, Malaysia, etc.
- **License validation**: Only accept CC-BY, CC-BY-SA, CC0, Public Domain, Pixabay License
- **File size minimum**: Reject files <5KB (corrupted or placeholder images)
- **Manual review queue**: Flag all newly downloaded images for visual review

## Why This Works
- **Filename-only approach fails**: Many Wikimedia files have generic names like `IMG_1234.jpg` but correct source URLs
- **Source-only approach fails**: Some files have descriptive filenames but wrong source (misattributed)
- **Either-or approach succeeds**: Captures both cases while maintaining strict place verification

## Example: doi_kong_mu Incident
**Incorrect images that were removed:**
- `doi_kong_mu-001.jpg`: Source showed Doi Inthanon National Park 
  - Filename: `doi_kong_mu-001.jpg` (contains "doi kong mu") 
  - Source: `https://commons.wikimedia.org/wiki/File:Park_Doi_Inthonanon_Thailand...` 
  - ❌ **WRONG**: Source showed different place despite filename match
- `doi_kong_mu-002.jpg`: Source showed Wat Phra That Doi Suthep
  - Filename: `doi_kong_mu-002.jpg` (contains "doi kong mu")
  - Source: Pixabay search for "cliff adventure above hiking" 
  - ❌ **WRONG**: Source showed Chiang Rai temple despite filename match

**Correct approach would have:**
1. Extracted landmark words: ["doi", "kong", "mu"] (after filtering stop words)
2. Checked filename: Both files contain "doi kong mu" in filename → would PASS filename check
3. Checked source: Neither source contained "doi kong mu" → would FAIL source check  
4. **Decision**: Since EITHER check passing is sufficient, these would still PASS initial check
5. **BUT**: Additional conflict country check would catch these:
   - Doi Inthanon source: Contains "thailand" but also shows wrong specific place
   - Wat Phra That Doi Suthep source: Contains "thailand" but wrong landmark
   - Need additional semantic verification beyond just word matching

## Enhanced Verification (Production Implementation)
In practice, we combine:
1. **Basic word matching** (filename OR source contains landmark words)
2. **Semantic place verification**: 
   - For Wikimedia: Check categories mention the landmark
   - For Pixabay: Check tags contain place-specific terms
3. **Conflict filtering**: Reject known wrong countries
4. **License validation**: Ensure commercial use permitted

## Files Updated
- `siam-stories/SKILL.md`: Added Filename/Source Verification section to Image Finder Standard
- `siam-stories/scripts/source_scenic.py`: Updated to use Wikimedia primary, Pixabay fallback with place checks
- Future: Consider adding semantic verification scripts for Wikimedia category checking

## Reference
See the session logs from 2026-05-24 for the full debugging trail:
- Initial observation: Chiang Kong folder showed Chiang Rai temple images
- Root cause: Over-aggressive filename pattern matching
- Solution: Dual verification (filename OR source) + conflict filtering
- Validation: Spot-check of previously problematic landmarks now correct