# Postiz releaseURL Polling Quirk (2026-05-23)

## Symptom

`wait_for_postiz_release_urls()` loops for up to 300s (POSTIZ_PUBLISH_TIMEOUT_SECONDS) polling
`GET /api/public/v1/posts` for `post["state"]=="PUBLISHED" && post.get("releaseURL")`.

In production, **the list API never populates `releaseURL`** — even when Facebook Reels clearly published
(because the `releaseURL` is visible in the sheet/UI). The loop times out and marks the integration as
failed.

## Root Causes

1. **Facebook Reels URL delay**: Postiz publishes the FB Reel within seconds, but the `releaseURL` field
   in the list API response may not appear until much later (hours). The poll window is too short.

2. **Instagram `state=ERROR`**: When the Postiz IG integration fails (wrong account linkage, permissions),
   the post goes `state=ERROR` and **will never have a `releaseURL`**. No amount of polling will find it.

3. **List API response structure**: The list API returns `posts[]` items with `{id, content, state,
   publishDate, releaseURL, releaseId, ...}`. The `posts` inner array (individual social posts per
   integration) is absent from the list response — only the top-level post entity has `state` and
   `releaseURL`. You cannot extract per-integration URLs from individual items.

## Proven Fix Strategy

Instead of waiting for `releaseURL` to appear in the list API:

1. After `POST /api/public/v1/posts` succeeds, extract `fb_id` and/or `ig_id` from the **create
   response list** (each item is `{postId: str, integration: str}`).

2. Poll each integration post **individually** by fetching the list API filtered to that ID:
   ```python
   def check_post(post_id, api_key):
       posts = postiz_list_posts(api_key, start_10min_ago, future)
       for p in posts:
           if p["id"] == post_id:
               return p.get("state"), p.get("releaseURL")
       return None, None
   ```

3. After `POSTIZ_PUBLISH_TIMEOUT_SECONDS`, check `state` regardless of `releaseURL`:
   - `state == "PUBLISHED"` → success (releaseURL may still be absent from list API; store the post ID
     and fetch the detail URL manually from Postiz UI)
   - `state == "ERROR"` → permanent failure; write col-L note with Postiz post ID and error state

4. In the sheet col-L note, include the **actual Postiz post ID** so the user can look it up:
   `"Social retry needed: Instagram: Postiz post cmphu5gg50035s2adig70uyff did not expose a published URL before timeout; state=ERROR"`

## Auth Header Format

This instance (`postiz.netaff1212.uk`) uses **raw key** (no `Bearer ` prefix):
```
Authorization: {POSTIZ_API_KEY}
```

## Integration IDs (Siam Stories)

| Platform | Integration ID |
|----------|----------------|
| Facebook | `cmpf3mss9000ps2ad4b6f5gn2` |
| Instagram | `cmpf45k6e000rs2adok8h62y2` |

## Create Response Expected Structure

```json
[
  {
    "postId": "cmpf3mss9000ps2ad4b6f5gn2",
    "integration": "cmpf3mss9000ps2ad4b6f5gn2"
  },
  {
    "postId": "cmpf45k6e000rs2adok8h62y2",
    "integration": "cmpf45k6e000rs2adok8h62y2"
  }
]
```

Note: `"integration"` is a **string**, not a nested `{"id": ...}` object. Extract with
`item.get("integration") == FB_INTEGRATION_ID`.
