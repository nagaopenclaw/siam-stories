# Sheet Quality Audit

Run this deep audit on the Siam Stories master sheet to find low-quality entries.

## Usage

```bash
python3 /tmp/deep_audit.py
```

Or run inline:

```python
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import json

SHEET_ID = "14avn2JP7x7ew3gpu4czcY4OD1ddFLA-R88EExWvq9tc"
# ... (paste full audit script)
```

## What It Checks

| Level | Check | Score Weight |
|-------|-------|-------------|
| Critical | Empty stub (no script, TTS, Heygen, final) | Immediate flag |
| Critical | Missing English script (col J) | -30 |
| High | Missing Thai TTS (col M) | -20 |
| High | Script < 200 chars | -10 |
| Medium | Missing category, province, highlights, images, genre | -10 each |
| Medium | Script not marked complete (missing ✅ in col K) | -10 |
| Low | Has full script+TTS but no Heygen yet | Info only (ready for processing) |

## Output Categories

- 🔥 **Empty stubs** — Need full content creation
- 📝 **Missing script** — Need English narration
- 🗣️  **Missing Thai TTS** — Need English copy from col J (not Thai translation)
- 🤖 **Ready for Heygen** — Full script+TTS, just needs avatar video
- 🎬 **Has Heygen but no final video** — Needs ffmpeg assembly

## Quality Score Formula

| Field | Max Points |
|-------|-----------|
| Script length (≥500:30, ≥300:20, ≥200:15, ≥100:10, else:5) | 30 |
| Thai TTS length (≥300:20, ≥150:15, ≥100:10, else:5) | 20 |
| Category filled | 10 |
| Province filled | 10 |
| Highlights filled | 10 |
| Image count > 0 | 10 |
| Status has ✅ | 10 |
| **Total** | **100** |

## Last Audit Results (2026-05-22)

- **577 total entries** after full cleanup (removed 408 fabricated entries)
- 300 template entries deleted (#701-#1000: "Temple Point", "Beach Point", "Mountain Trail")
- 100 fake Khmer temple entries deleted (#601-#700)
- 48 zero-script Wat Phra That entries deleted (#548-#595)
- 5 entries fixed with proper research-backed scripts
- 15 new proper entries added (#548-#577) — all researched with web_search
- TTS_Script_TH (col M) standardized: contains English script from col J, NOT Thai translation

## Fix Pattern

When cleaning up low-quality entries:
1. **Audit first**: Check script length, duplicate title_ids, near-identical Display Names
2. **Delete obvious garbage**: Template entries with 0-scripts, fabricated landmarks, identical names (delete rows via batchUpdate API, working from bottom up to avoid index shifts)
3. **Fix 5 at a time**: The user prefers methodical batches of 5 fixes, not bulk operations
4. **Each fix requires**: web_search for verification → proper 400-600 char script → TTS_Script_TH (English copy from col J) → hook-driven Display Name
5. **New entries**: Must be verified REAL landmarks. Research via web_search. Cover different provinces/categories per batch. No templates, no duplicates.
6. **TTS_Script_TH (col M) MUST contain English script from col J**, not a Thai translation. The "TH" in the column name is legacy — the automation reads script text from this column regardless of language.
