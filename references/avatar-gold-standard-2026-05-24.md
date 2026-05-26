# Avatar Gold Standard (Locked) — 2026-05-24

This document defines the production-locked avatar crop and placement used by Siam Stories.

## Locked Parameters

Input assumptions:
- HeyGen source: 1080x1920 portrait
- Output canvas: 1080x1920 portrait

Crop and sizing pipeline:
1. `scale=421:749`
2. `crop=324:324:49:163`
3. `scale=277:277`
4. apply circular alpha mask centered at `(138,138)` with radius `138`

Placement:
- `right_margin = 108`
- `bottom_margin = 222`
- overlay position:
  - `x = 1080 - pip_size - right_margin`
  - `y = 1920 - pip_size - bottom_margin`
  - with `pip_size=277` => `overlay=695:1421`

## Why This Is Locked

This configuration is the current approved visual standard after repeated positioning/crop corrections.
Changing these values without user approval causes output drift between reruns.

## Mandatory Change Protocol

Before changing any of the above constants, ask exactly:

`Do you want to change the Siam Stories avatar GOLD STANDARD spec (scale=421:749, crop=324:324:49:163, pip_size=277, right_margin=108, bottom_margin=222)?`

If user answer is not explicit approval:
- do not edit values
- render with locked values

If approved:
- update this file
- update `../SKILL.md` avatar section
- update `../../travel-short-video/templates/make_video.py`

## Verification Checklist Per Render Batch

- Avatar appears in lower-right quadrant with 10% right margin.
- Avatar vertical anchor is higher than old baseline by 10% of frame height.
- Avatar diameter is 277px.
- Crop shows centered upper-body framing from the specified crop window.
- Random 2-frame spot-check per rendered file confirms no drift.
