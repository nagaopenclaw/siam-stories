# Daily Upload Cron — Self-Scheduling Pipeline

The Siam Stories pipeline runs as a cron job that self-schedules by updating its own `schedule` field after each run.

## Current Configuration

| Field | Value |
|-------|-------|
| Job ID | `9cfee99fb598` |
| Name | `siam-stories-pipeline` |
| Skills loaded | `siam-stories` |
| Seed schedule | `0 4 * * *` (4:00 AM first run) |
| Enabled toolsets | terminal, file, web, browser, cronjob |
| Deliver | origin (reports back here) |

## How Self-Scheduling Works

1. Cron triggers at its current `next_run_at` time
2. The agent runs the pipeline (posts 1 video, or assembles/downloads/researches)
3. **After completing work**, the agent picks a random number between 4 and 8
4. Calculates: `now + random(4-8) hours` in Asia/Bangkok timezone
5. Calls: `cronjob(action='update', job_id='9cfee99fb598', schedule='{ISO_TIMESTAMP}')`
6. Next run happens at that random time
7. Each run repeats this — times are never fixed, always randomized

## Pipeline Priority (STOP at first step with work)

| Priority | Step | Max per run |
|----------|------|-------------|
| 1 | Post 1 video (TikTok if U empty, else YouTube if V empty) | 1 |
| 2 | Assemble 1 final video (ffmpeg) | 1 |
| 3 | Download 1 Heygen MP4 + ASS | 1 |
| 4 | Research + write 1 new landmark script | 1 |
| 5 | Report "Pipeline complete" | — |

## Cross-Posting Logic

### Current flow (single video per run, randomized schedule 4-8h):

1. **Post to TikTok** (column U empty) → via Playwright
2. **Post to YouTube** (column V empty) → via YouTube API
3. **Post to Facebook & Instagram** (columns W/X empty) → via Postiz Public API
4. Only post 1 video per run, then reschedule
5. If all 4 columns (U, V, W, X) populated → skip (already posted everywhere)

### Platforms checked per run:

| Platform | Column | Method | Priority |
|----------|--------|--------|----------|
| TikTok | U | Playwright | 1 |
| YouTube | V | YouTube API | 2 |
| Facebook | W | Postiz Public API | 3 |
| Instagram | X | Postiz Public API | 3 |

## Token Management

- **Google Sheets token**: `/opt/data/google_token.json` (sheets + gmail scope)
- **YouTube token**: `/opt/data/youtube_token.json` (youtube.upload + youtube scope)
- **TikTok cookies**: `INPUT/Siam_tiktok.com_cookies.txt` (Netscape format)
- **IMPORTANT**: YouTube token cannot write to Sheets. Sheets token cannot upload to YouTube. Use the correct token for each operation.

## Updating the Cron

To change the cron behavior, update via:
```
cronjob(action='update', job_id='9cfee99fb598', prompt='...', schedule='...')
```

To trigger an immediate run:
```
cronjob(action='run', job_id='9cfee99fb598')
```
Note: `run` changes `next_run_at` but may not execute immediately. The 4:00 AM seed schedule is the reliable trigger.
