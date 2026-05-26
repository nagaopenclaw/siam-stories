# WSL Path Mapping for Siam Stories

The Hermes container runs inside WSL2, which has TWO mounts to the Windows E: drive.
Files written via one mount may NOT be visible via the other immediately.

## Mount Points

| Windows Path | WSL 9p Mount (Hermes) | WSL /mnt Mount |
|---|---|---|
| `E:\` | `/opt/data/workspace/` | `/mnt/e/` |
| `E:\Obsidian_Vaults\Openclaw\Thai_Travel_Shorts\` | `/opt/data/workspace/Thai_Travel_Shorts/` | `/mnt/e/Obsidian_Vaults/Openclaw/Thai_Travel_Shorts/` |

## Rule

**Always use the 9p mount path** (`/opt/data/workspace/...`) when:
- Writing files the user needs to see in Windows Explorer
- Referencing files in scripts or batch jobs
- Updating the Google Sheet with file paths

**Use /mnt/e/ when:**
- Reading files the user dropped into Windows (e.g., cookie files in INPUT/)
- Accessing files that don't appear via the 9p mount

## Common Paths

| Directory | 9p Path | /mnt/e Path |
|---|---|---|
| Heygen videos | `/opt/data/workspace/Thai_Travel_Shorts/Thai_Travel_Assets/Heygen/` | `/mnt/e/Obsidian_Vaults/Openclaw/Thai_Travel_Shorts/Thai_Travel_Assets/Heygen/` |
| Final videos | `/opt/data/workspace/Thai_Travel_Shorts/Thai_Travel_Videos_Final/` | `/mnt/e/Obsidian_Vaults/Openclaw/Thai_Travel_Shorts/Thai_Travel_Videos_Final/` |
| Thumbnails | `/opt/data/workspace/Thai_Travel_Shorts/Thai_Travel_Assets/Thumbnails/` | `/mnt/e/Obsidian_Vaults/Openclaw/Thai_Travel_Shorts/Thai_Travel_Assets/Thumbnails/` |
| INPUT (cookies) | - | `/mnt/e/Obsidian_Vaults/Openclaw/Thai_Travel_Shorts/INPUT/` |
| Landmark photos | `/opt/data/workspace/Thai_Travel_Shorts/Thai_Landmarks_Assets/` | `/mnt/e/Obsidian_Vaults/Openclaw/Thai_Travel_Shorts/Thai_Landmarks_Assets/` |

## Diagnostics

If the user says "I can't see the files", check both paths:
```bash
ls /opt/data/workspace/Thai_Travel_Shorts/Thai_Travel_Assets/Heygen/ | wc -l
ls '/mnt/e/Obsidian_Vaults/Openclaw/Thai_Travel_Shorts/Thai_Travel_Assets/Heygen/' | wc -l
```

If the 9p mount shows 0 files but /mnt/e shows files, copy them:
```bash
cp '/mnt/e/...' /opt/data/workspace/...
```
