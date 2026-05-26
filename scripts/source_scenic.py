#!/usr/bin/env python3
"""Strict scenic image sourcing for Siam Stories.

Fail-closed behavior:
- downloads only files that pass place checks
- writes a per-landmark license manifest
- marks every new file for manual visual review
- exits non-zero if a landmark does not meet minimum required images
"""
import csv
import glob
import json
import os
import re
import subprocess
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

BASE = os.environ.get("SIAM_BASE", "/opt/data/workspace/Thai_Travel_Shorts")
LANDMARKS_DIR = f"{BASE}/Thai_Landmarks_Assets"
MANIFEST_DIR = f"{LANDMARKS_DIR}/_license_manifests"
PIXABAY_KEY = os.environ.get("PIXABAY_KEY", "55914521-a65d63b72a261e0f57b734149")
LICENSE_SHORT = "Pixabay License"
LICENSE_URL = "https://pixabay.com/service/license/"

os.makedirs(LANDMARKS_DIR, exist_ok=True)
os.makedirs(MANIFEST_DIR, exist_ok=True)

# EDIT THIS:
# Preferred format:
# {
#   "landmark_id": "...",
#   "query": "Wat Arun Bangkok Thailand",
#   "must_terms": ["wat arun", "bangkok", "thailand"],
#   "conflict_terms": ["angkor", "cambodia"],
#   "min_required": 8,
#   "target_count": 12
# }
#
# Backward-compatible tuple format still works:
# ("landmark_id", "Landmark Name Province Thailand")
landmarks = [
    ("landmark_id", "Landmark Name Province Thailand"),
]

GLOBAL_CONFLICT_TERMS = {
    "cambodia", "angkor", "laos", "vietnam", "myanmar", "malaysia",
    "indonesia", "bali", "singapore", "philippines", "japan", "korea",
    "china", "india", "nepal", "sri lanka", "taiwan", "bhutan",
}

STOP_WORDS = {
    "the", "of", "and", "in", "at", "for", "near", "old", "new", "city",
    "temple", "park", "beach", "island", "province", "district",
}

MANIFEST_FIELDS = [
    "local_file",
    "landmark_id",
    "source_page_url",
    "direct_image_url",
    "creator",
    "license_short",
    "license_url",
    "retrieved_at_utc",
    "notes",
]


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def tokens(text: str):
    return [t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if t]


def term_list_from_query(query: str):
    out = []
    seen = set()
    for t in tokens(query):
        if len(t) < 3 or t in STOP_WORDS:
            continue
        if t not in seen:
            out.append(t)
            seen.add(t)
    if "thailand" not in seen:
        out.append("thailand")
    return out


def coerce_landmark(item):
    if isinstance(item, dict):
        landmark_id = item["landmark_id"]
        query = normalize_spaces(item["query"])
        must_terms = [normalize_spaces(x.lower()) for x in item.get("must_terms", []) if x]
        if not must_terms:
            must_terms = term_list_from_query(query)
        if "thailand" not in must_terms:
            must_terms.append("thailand")
        conflict_terms = [normalize_spaces(x.lower()) for x in item.get("conflict_terms", []) if x]
        min_required = int(item.get("min_required", 8))
        target_count = int(item.get("target_count", 12))
        return {
            "landmark_id": landmark_id,
            "query": query,
            "must_terms": must_terms,
            "conflict_terms": conflict_terms,
            "min_required": min_required,
            "target_count": target_count,
        }
    if isinstance(item, (list, tuple)) and len(item) >= 2:
        landmark_id = str(item[0]).strip()
        query = normalize_spaces(str(item[1]))
        return {
            "landmark_id": landmark_id,
            "query": query,
            "must_terms": term_list_from_query(query),
            "conflict_terms": [],
            "min_required": 8,
            "target_count": 12,
        }
    raise ValueError(f"Unsupported landmark config: {item}")


def search_pixabay(query, per=50):
    params = {
        "key": PIXABAY_KEY,
        "q": query,
        "per_page": str(per),
        "safesearch": "true",
        "image_type": "photo",
        "order": "popular",
    }
    url = "https://pixabay.com/api/?" + urllib.parse.urlencode(params)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=20).read())
        hits = data.get("hits", [])
        hits.sort(key=lambda x: (x.get("likes", 0), x.get("downloads", 0)), reverse=True)
        return hits
    except Exception as e:
        print(f"  Pixabay error: {e}")
        return []


def hit_text(hit: dict):
    parts = [
        str(hit.get("tags", "")),
        str(hit.get("type", "")),
        str(hit.get("user", "")),
        str(hit.get("pageURL", "")),
        str(hit.get("previewURL", "")),
    ]
    return " ".join(parts).lower()


def is_place_match(hit: dict, must_terms, conflict_terms):
    text = hit_text(hit)
    matched = [t for t in must_terms if t in text]
    if "thailand" not in matched:
        return False, matched, "missing_thailand"
    if len(matched) < min(2, len(must_terms)):
        return False, matched, "insufficient_place_terms"

    conflicts = set(GLOBAL_CONFLICT_TERMS) | {x for x in conflict_terms if x}
    for bad in conflicts:
        if bad and bad in text:
            return False, matched, f"conflict_term:{bad}"
    return True, matched, "ok"


def download_image(url, out):
    try:
        urllib.request.urlretrieve(url, out)
        if os.path.getsize(out) > 5000:
            return True
        if os.path.exists(out):
            os.remove(out)
        return False
    except Exception:
        pass
    try:
        subprocess.run(
            ["curl", "-sL", "-o", out, url, "--max-time", "20"],
            capture_output=True,
            timeout=25,
            check=False,
        )
        if os.path.getsize(out) > 5000:
            return True
        if os.path.exists(out):
            os.remove(out)
        return False
    except Exception:
        return False


def load_manifest_rows(manifest_path):
    existing = []
    known_files = set()
    known_urls = set()
    if not os.path.exists(manifest_path):
        return existing, known_files, known_urls
    with open(manifest_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            existing.append(row)
            known_files.add(row.get("local_file", ""))
            known_urls.add(row.get("direct_image_url", ""))
    return existing, known_files, known_urls


def append_manifest_row(manifest_path, row):
    file_exists = os.path.exists(manifest_path)
    with open(manifest_path, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def add_manual_review_queue(landmark_id, local_file, source_page_url):
    queue_path = os.path.join(MANIFEST_DIR, f"{landmark_id}_manual_review_queue.txt")
    with open(queue_path, "a", encoding="utf-8") as f:
        f.write(f"{local_file}\t{source_page_url}\n")


def main():
    failures = []
    total_downloaded = 0

    for raw in landmarks:
        cfg = coerce_landmark(raw)
        landmark_id = cfg["landmark_id"]
        query = cfg["query"]
        must_terms = cfg["must_terms"]
        conflict_terms = cfg["conflict_terms"]
        min_required = cfg["min_required"]
        target_count = cfg["target_count"]

        folder = os.path.join(LANDMARKS_DIR, landmark_id)
        os.makedirs(folder, exist_ok=True)
        manifest_path = os.path.join(MANIFEST_DIR, f"{landmark_id}_manifest.csv")

        existing_files = sorted(glob.glob(f"{folder}/*.jpg"))
        existing_count = len(existing_files)
        print(f"\n{landmark_id}: {query}")
        print(f"  existing={existing_count}, target={target_count}, min_required={min_required}")
        print(f"  must_terms={must_terms}")

        manifest_rows, known_files, known_urls = load_manifest_rows(manifest_path)
        _ = manifest_rows

        if existing_count >= target_count:
            print("  already at target, skip")
            continue

        hits = search_pixabay(query, 60)
        if not hits:
            failures.append((landmark_id, "no_hits"))
            print("  FAIL: no results from Pixabay")
            continue

        downloaded = existing_count
        seen_urls = set()
        for hit in hits:
            if downloaded >= target_count:
                break
            url = hit.get("largeImageURL")
            if not url or url in seen_urls or url in known_urls:
                continue
            seen_urls.add(url)

            ok, matched, reason = is_place_match(hit, must_terms, conflict_terms)
            if not ok:
                continue

            fname = f"{landmark_id}-{downloaded + 1:03d}.jpg"
            if fname in known_files:
                continue
            fpath = os.path.join(folder, fname)
            if os.path.exists(fpath):
                downloaded += 1
                continue

            if not download_image(url, fpath):
                continue

            downloaded += 1
            total_downloaded += 1
            print(f"  OK {fname} (matched={matched})")

            row = {
                "local_file": fname,
                "landmark_id": landmark_id,
                "source_page_url": hit.get("pageURL", ""),
                "direct_image_url": url,
                "creator": hit.get("user", ""),
                "license_short": LICENSE_SHORT,
                "license_url": LICENSE_URL,
                "retrieved_at_utc": now_utc_iso(),
                "notes": f"query={query};tags={hit.get('tags', '')};manual_review_required=true",
            }
            append_manifest_row(manifest_path, row)
            add_manual_review_queue(landmark_id, fname, hit.get("pageURL", ""))
            known_files.add(fname)
            known_urls.add(url)
            time.sleep(0.4)

        final_count = len(glob.glob(f"{folder}/*.jpg"))
        if final_count < min_required:
            failures.append((landmark_id, f"insufficient_images:{final_count}"))
            print(f"  FAIL: only {final_count} images (need >= {min_required})")
        else:
            print(f"  PASS: {final_count} images")

    print("\n=== SUMMARY ===")
    print(f"downloaded_new={total_downloaded}")
    if failures:
        for landmark_id, reason in failures:
            print(f"FAIL {landmark_id}: {reason}")
        raise SystemExit(2)
    print("all landmarks passed")


if __name__ == "__main__":
    main()
