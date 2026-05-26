#!/usr/bin/env python3
"""Strict topic-image sourcing for Siam Stories.

Fail-closed behavior:
- topic queries are anchored to the landmark place
- every file is written into a license manifest
- every file is queued for manual visual review
- exits non-zero if a landmark cannot reach minimum topic count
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
TOPIC_DIR = f"{BASE}/Thai_Travel_Topic_Images"
MANIFEST_DIR = f"{BASE}/Thai_Landmarks_Assets/_license_manifests"
PIXABAY_KEY = os.environ.get("PIXABAY_KEY", "55914521-a65d63b72a261e0f57b734149")
LICENSE_SHORT = "Pixabay License"
LICENSE_URL = "https://pixabay.com/service/license/"

os.makedirs(TOPIC_DIR, exist_ok=True)
os.makedirs(MANIFEST_DIR, exist_ok=True)

# EDIT THIS:
# {
#   "landmark_id": {
#       "script": "...",
#       "place_query": "Koh Tao Surat Thani Thailand",
#       "must_terms": ["koh tao", "thailand"],
#       "conflict_terms": ["philippines", "bali"],
#       "target_count": 4
#   }
# }
#
# Backward compatible:
# { "landmark_id": "script text..." }
scripts = {
    "landmark_id": "Script text from sheet column J...",
}

GLOBAL_CONFLICT_TERMS = {
    "cambodia", "angkor", "laos", "vietnam", "myanmar", "malaysia",
    "indonesia", "bali", "singapore", "philippines", "japan", "korea",
    "china", "india", "nepal", "sri lanka", "taiwan", "bhutan",
}

CAP_STOP_WORDS = {
    "This", "That", "These", "Those", "There", "Here", "When", "What", "They",
    "With", "From", "Them", "Been", "Into", "Over", "Some", "Than", "Also",
    "Were", "Have", "More", "Your", "Their", "Then", "Most", "Very",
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


def derive_must_terms(place_query: str):
    ts = []
    for t in tokens(place_query):
        if len(t) >= 3 and t not in {"the", "and", "for", "with", "from"}:
            ts.append(t)
    if "thailand" not in ts:
        ts.append("thailand")
    return list(dict.fromkeys(ts))


def parse_script_entry(landmark_id: str, value):
    if isinstance(value, dict):
        script_text = value.get("script", "")
        place_query = normalize_spaces(value.get("place_query", landmark_id.replace("_", " ") + " Thailand"))
        must_terms = [normalize_spaces(x.lower()) for x in value.get("must_terms", []) if x]
        if not must_terms:
            must_terms = derive_must_terms(place_query)
        if "thailand" not in must_terms:
            must_terms.append("thailand")
        conflict_terms = [normalize_spaces(x.lower()) for x in value.get("conflict_terms", []) if x]
        target_count = int(value.get("target_count", 4))
        min_required = int(value.get("min_required", 4))
    else:
        script_text = str(value or "")
        place_query = f"{landmark_id.replace('_', ' ')} Thailand"
        must_terms = derive_must_terms(place_query)
        conflict_terms = []
        target_count = 4
        min_required = 4

    return {
        "landmark_id": landmark_id,
        "script": script_text,
        "place_query": place_query,
        "must_terms": must_terms,
        "conflict_terms": conflict_terms,
        "target_count": target_count,
        "min_required": min_required,
    }


def extract_topics(script_text, landmark_id):
    topics = [landmark_id.replace("_", " ").title()]
    phrases = re.findall(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b", script_text or "")
    for p in phrases:
        low = p.lower()
        if len(p) > 5 and not any(sw.lower() in low for sw in CAP_STOP_WORDS):
            topics.append(p)

    singles = []
    for m in re.finditer(r"\b([A-Z][a-z]{3,})\b", script_text or ""):
        word = m.group(1)
        if word not in CAP_STOP_WORDS and word not in singles:
            singles.append(word)
    singles.sort(key=len, reverse=True)
    topics.extend(singles[:8])
    return list(dict.fromkeys(topics))[:12]


def search_pixabay(query, per=20):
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
        data = json.loads(urllib.request.urlopen(url, timeout=20).read())
        hits = data.get("hits", [])
        hits.sort(key=lambda x: (x.get("likes", 0), x.get("downloads", 0)), reverse=True)
        return hits
    except Exception:
        return []


def hit_text(hit):
    parts = [
        str(hit.get("tags", "")),
        str(hit.get("type", "")),
        str(hit.get("user", "")),
        str(hit.get("pageURL", "")),
        str(hit.get("previewURL", "")),
    ]
    return " ".join(parts).lower()


def is_place_match(hit, must_terms, conflict_terms):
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


def download(url, out):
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

    for landmark_id, raw_value in scripts.items():
        cfg = parse_script_entry(landmark_id, raw_value)
        landmark_id = cfg["landmark_id"]
        script_text = cfg["script"]
        place_query = cfg["place_query"]
        must_terms = cfg["must_terms"]
        conflict_terms = cfg["conflict_terms"]
        target_count = cfg["target_count"]
        min_required = cfg["min_required"]

        folder = os.path.join(TOPIC_DIR, landmark_id)
        os.makedirs(folder, exist_ok=True)
        manifest_path = os.path.join(MANIFEST_DIR, f"{landmark_id}_manifest.csv")
        _, known_files, known_urls = load_manifest_rows(manifest_path)

        existing = sorted(glob.glob(f"{folder}/*.jpg"))
        downloaded = len(existing)

        if downloaded >= target_count:
            print(f"{landmark_id}: already {downloaded}, skip")
            continue

        topic_candidates = extract_topics(script_text, landmark_id)
        anchored_queries = []
        for topic in topic_candidates:
            anchored_queries.append(f"{topic} {place_query}")
        anchored_queries.append(place_query)

        print(f"\n{landmark_id}: target={target_count}, min_required={min_required}")
        print(f"  place_query={place_query}")
        print(f"  must_terms={must_terms}")

        seen_urls = set()
        for query in anchored_queries:
            if downloaded >= target_count:
                break
            hits = search_pixabay(query, 25)
            for hit in hits:
                if downloaded >= target_count:
                    break
                url = hit.get("largeImageURL")
                if not url or url in seen_urls or url in known_urls:
                    continue
                seen_urls.add(url)

                ok, matched, _reason = is_place_match(hit, must_terms, conflict_terms)
                if not ok:
                    continue

                name_root = re.sub(r"[^a-z0-9]+", "_", query.lower())[:25].strip("_")
                if not name_root:
                    name_root = landmark_id
                local_file = f"{name_root}_{downloaded}.jpg"
                if local_file in known_files:
                    continue
                fpath = os.path.join(folder, local_file)
                if os.path.exists(fpath):
                    downloaded += 1
                    continue

                if not download(url, fpath):
                    continue

                downloaded += 1
                total_downloaded += 1
                print(f"  OK {local_file} (matched={matched})")

                row = {
                    "local_file": local_file,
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
                add_manual_review_queue(landmark_id, local_file, hit.get("pageURL", ""))
                known_files.add(local_file)
                known_urls.add(url)
                time.sleep(0.3)

        final_count = len(glob.glob(f"{folder}/*.jpg"))
        if final_count < min_required:
            failures.append((landmark_id, f"insufficient_topic_images:{final_count}"))
            print(f"  FAIL: only {final_count} topic images")
        else:
            print(f"  PASS: {final_count} topic images")

    print("\n=== SUMMARY ===")
    print(f"downloaded_new={total_downloaded}")
    if failures:
        for landmark_id, reason in failures:
            print(f"FAIL {landmark_id}: {reason}")
        raise SystemExit(2)
    print("all landmarks passed")


if __name__ == "__main__":
    main()
