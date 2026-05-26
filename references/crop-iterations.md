> Historical log only. Active production standard is now locked in: `references/avatar-gold-standard-2026-05-24.md`

# Avatar Crop â€” Trial & Error Log

## Problem
The HeyGen AI avatar (1080Ã—1920 portrait) needed to be displayed as a circular PiP â€” but the crop position was wrong in every attempt until the final spec.

## Wrong Approaches

| Attempt | Filter | Result |
|---------|--------|--------|
| 1 | `scale=540:960,crop=324:324:0:180` | Face skewed right (crop from left edge) |
| 2 | `crop=324:324:108:180` on scaled 540:960 | Same result â€” wrong X |
| 3 | `scale=324:576,crop=324:324:0:0` | Face completely out (top edge, too high) |
| 4 | `crop=324:324:378:238` on original | Face out of frame entirely (wrong Y) |
| 5 | `scale=324:576,crop=324:324:0:126` | **PERFECT** |

## Root Causes

- **Scaling first then cropping**: `scale=540:960` then `crop=324:324:0:180` â€” the x=0 takes leftmost 324px of a 540-wide frame, missing the face that's centered at x=270
- **Y offset guessing**: Trying y=0 (top), y=238 (center), y=126 (between top and middle) â€” only y=126 hit correctly
- **Crop from original vs scaled**: Cropping `378:238` from original 1080Ã—1920 assumed face at x=540, but Heygen avatars aren't always dead-center

## The Fix

```
scale=324:576          # Full width (1080â†’324) fills circle horizontally
crop=324:324:0:126     # Y=126 in scaled = y=960 in original = midpoint between top 1/3rd and 2/3rd
```

**Key insight**: Scale the full width FIRST (preserving 9:16), THEN crop the square from the top-center region. This guarantees the face is visible because the avatar's head is always in the upper portion of the frame.

## Y-offset Math

- Original 1080Ã—1920
- Scale to 324Ã—576 (factor: 324/1080 = 0.3)
- Target Y in original = 960 (mid between top 1/3rd at 640 and mid at 1280)
- Y in scaled = 960 Ã— 0.3 = 288
- Crop from Y = 288 âˆ’ 162 (radius) = 126

