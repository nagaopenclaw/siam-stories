#!/usr/bin/env python3
"""Upload a video + thumbnail to YouTube via Data API v3."""
import argparse
import json
import os

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


def resolve_token_path(explicit_path=None):
    candidates = [
        explicit_path or "",
        os.getenv("YOUTUBE_TOKEN_PATH", "").strip(),
        "/opt/data/youtube_token.json",
        r"H:\OPENCLAW\naka-phayakon-squad\hermes-data\youtube_token.json",
        os.path.join(os.path.dirname(__file__), "youtube_token.json"),
    ]
    for p in candidates:
        if p and os.path.exists(p):
            return p
    checked = [p for p in candidates if p]
    raise FileNotFoundError(
        "YouTube token not found. Set YOUTUBE_TOKEN_PATH or place token at: "
        + ", ".join(checked)
    )


def load_youtube_client(token_path):
    with open(token_path, encoding="utf-8") as f:
        tok = json.load(f)
    creds = Credentials.from_authorized_user_info(tok)
    if creds.expired:
        creds.refresh(Request())
        tok["token"] = creds.token
        with open(token_path, "w", encoding="utf-8") as f:
            json.dump(tok, f, indent=2)
    return build("youtube", "v3", credentials=creds)


def upload_youtube(video_path, thumbnail_path, title, description, tags=None,
                   privacy="public", token_path=None, dry_run=False):
    token_path = resolve_token_path(token_path)
    youtube = load_youtube_client(token_path)

    if dry_run:
        print(f"[dry-run] token ok: {token_path}")
        print(f"[dry-run] would upload: {video_path}")
        print(f"[dry-run] title: {title}")
        return "dry-run"

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags or [],
            "categoryId": "22",  # Travel
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        }
    }
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
    response = youtube.videos().insert(
        part="snippet,status", body=body, media_body=media
    ).execute()
    video_id = response["id"]
    print(f"Uploaded: https://www.youtube.com/watch?v={video_id}")

    if thumbnail_path and os.path.exists(thumbnail_path):
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(thumbnail_path)
        ).execute()
        print("Thumbnail set")

    return video_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("video_path")
    parser.add_argument("thumbnail_path")
    parser.add_argument("title")
    parser.add_argument("description")
    parser.add_argument("--privacy", default="public")
    parser.add_argument("--token-path", default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    upload_youtube(
        args.video_path,
        args.thumbnail_path,
        args.title,
        args.description,
        privacy=args.privacy,
        token_path=args.token_path,
        dry_run=args.dry_run,
    )
