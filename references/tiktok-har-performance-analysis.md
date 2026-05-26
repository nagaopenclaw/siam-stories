# TikTok Studio Upload — Performance Analysis from HAR

**Source**: `@24-5-26Post-tiktok-studio.com.har` (237MB, 658 network entries)

## Upload Flow Architecture

```
Phase 1: AUTH → GET /api/v1/video/upload/auth/ (137-164ms)
Phase 2: CANDIDATES → GET /top/v1?Action=GetUploadCandidates (122ms)
Phase 3: SPEED TEST → POST to 3 CDN endpoints (85-236ms each)
Phase 4: APPLY → GET /top/v1?Action=ApplyUploadInner (132ms)
Phase 5: UPLOAD → POST video chunks to tos-*.tiktokcdn.com (52ms-2.7s per chunk)
Phase 6: COMMIT → POST /top/v1?Action=CommitUploadInner (117-140ms)
Phase 7: CONTENT CHECK → GET /creator/content/check/ (81-101ms, polled 5x)
Phase 8: MUSIC CHECK → GET /copyright/music/check/ (5,672ms)
Phase 9: PUBLISH → POST /tiktok/web/project/post/v1/ (400ms)
```

**Total upload time: ~15-20 seconds per video**

## Timing Breakdown

| Phase | Time | % of Total |
|-------|------|-----------|
| Auth | ~150ms | 1% |
| Speed Test (3 endpoints) | ~530ms | 3% |
| Apply Upload | ~132ms | <1% |
| Video Upload (10 chunks) | ~10,149ms | 55% |
| Commit | ~140ms | <1% |
| Content Check (5 polls) | ~499ms | 3% |
| Music Copyright Check | ~5,672ms | 31% |
| Publish | ~400ms | 2% |

**Bottleneck: Video upload (55%) + Music copyright check (31%) = 86%**

## Factors That INCREASE Performance

- **CDN optimization**: 3 endpoints tested before upload
- **Store region TH**: Optimal for account's region
- **POI tagging**: Location POI attached (poi_id, city_code, region_code)
- **Content check lite**: AB test flag active — faster review
- **Music pre-clearance**: `music_precheck_extend: 1` active
- **Auto checks**: Both `enable_auto_music_copyright_check` and `enable_auto_post_check` are true

## Factors That DECREASE Performance

| Factor | Current | Impact | Fix |
|--------|---------|--------|-----|
| Duet disabled | `allow_duet: 0` | Limits viral spread | Set to 1 |
| Stitch disabled | `allow_stitch: 0` | Limits viral spread | Set to 1 |
| Content reuse disabled | `allow_content_reuse: 0` | Limits remix distribution | Set to 1 |
| No playlist | `playlist_id: ""` | Misses playlist discovery | Add to playlist |
| Music copyright check | 5,700ms blocking | Adds latency | Use pre-cleared music |
| Content check polling | 5 sequential polls | Adds ~500ms | Not controllable |
| Incomplete sessions | 6 sessions, only 1 full | Orphaned uploads | Fix Playwright retry logic |

## AB Test Flags Active

Key flags that may affect distribution:
- `async_post: 1` — async publishing (faster UX)
- `support_large_file: 1` — large file support
- `content_check_lite: 1` — faster content review
- `enable_new_post_api: 1` — new publish API
- `description_reform: 1` — may affect description display
- `not_1k_plus_user: 1` — account has <1K followers
- `has_posted_1minplus: 2` — has posted 1min+ videos

## Publish Request Video Settings

```json
{
  "video_id": "v29025g50000d88uodvog65jrtnbtoj0",
  "is_long_video": 1,
  "visibility_type": 0,
  "allow_duet": 0,
  "allow_stitch": 0,
  "allow_comment": 1,
  "allow_content_reuse": 0
}
```

## Error Signals

- `/tiktok/v1/creator/m10n_center/reward_analytics` returned `status: 3016030, msg: "Invalid parameters"` — indicates account not eligible for creator rewards (low risk, doesn't affect upload)
