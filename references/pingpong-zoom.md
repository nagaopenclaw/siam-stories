# Per-Image Pingpong Zoom

## Problem

Simple forward-only Ken Burns zoom (`min(zoom+0.0015, 1.3)`) creates a single-direction zoom on each image. The sequence feels static — each image zooms in once and stays there. Sequence-level pingpong (forward then backward through images) breaks narrative flow because the viewer sees already-seen content.

## Solution

Apply a **sine-wave pingpong** to each image individually. Each scenic image independently zooms in→out and pans left→right within its segment duration, creating a smooth "breathing" motion:

```
zoompan=z='1+0.15*abs(sin(PI*on/(d-1)))':x='iw/2-(iw/zoom)/2+25*sin(2*PI*on/(d-1))':d={frames}:s=1080x1920,fps=25
```

## Expression Breakdown

### Zoom: `z='1+0.15*abs(sin(PI*on/(d-1)))'`

| Frame | `on/(d-1)` | `sin(PI*x)` | `abs(...)` | `z` |
|-------|------------|-------------|------------|-----|
| 0     | 0          | 0           | 0          | 1.0 |
| d/4   | 0.25       | sin(π/4)=0.707 | 0.707   | 1.11|
| d/2   | 0.5        | sin(π/2)=1.0   | 1.0     | 1.15|
| 3d/4  | 0.75       | sin(3π/4)=0.707 | 0.707   | 1.11|
| d-1   | 1          | sin(π)=0    | 0          | 1.0 |

The `abs()` ensures the zoom value never dips below 1 (which would be zoom-out beyond original size). Result: smooth 1.0→1.15→1.0 curve — one full zoom-in/out cycle per image segment.

### Horizontal Pan: `x='iw/2-(iw/zoom)/2+25*sin(2*PI*on/(d-1))'`

- `iw/2-(iw/zoom)/2` — the default zoompan centering formula (keeps crop centered on image center)
- `+25*sin(2*PI*on/(d-1))` — offset by 25px in a full sine cycle

Result: the crop window oscillates 25px left→right within each image segment, creating subtle horizontal motion.

## Sequence

Images still play forward-only (1→2→3→...→12). The pingpong is per-image, not across the sequence. This keeps the narrative linear while making each individual photo feel alive.

## Tuning

| Parameter | Effect | Typical value |
|-----------|--------|---------------|
| `0.15` | Zoom amplitude (0 = static, 0.3 = very dramatic) | 0.15 |
| `25` | Pan amplitude in pixels (0 = no pan, 50 = wide sweep) | 25 |
| `PI` / `2*PI` | Number of oscillations per segment | 1x zoom, 1x pan per segment |
