#!/usr/bin/env python3
"""
Clip a YouTube video and post it to X.

Setup:
1. pip install yt-dlp requests-oauthlib
2. Install ffmpeg
3. Create a .env file or export these env vars:
   X_API_KEY=your_consumer_key
   X_API_SECRET=your_consumer_secret
   X_ACCESS_TOKEN=your_access_token
   X_ACCESS_TOKEN_SECRET=your_access_token_secret

Get keys from https://developer.x.com/en/portal/dashboard
Note: X API is pay-per-use.

Usage:
  python clip_and_post.py "https://youtu.be/ID" --start 1:48 --end 2:30 --text "Gen. Kelly on his son's sacrifice"
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

try:
    from requests_oauthlib import OAuth1Session
except ImportError:
    print("Install requests-oauthlib: pip install requests-oauthlib")
    sys.exit(1)

# Load from env
API_KEY = os.getenv("X_API_KEY")
API_SECRET = os.getenv("X_API_SECRET")
ACCESS_TOKEN = os.getenv("X_ACCESS_TOKEN")
ACCESS_SECRET = os.getenv("X_ACCESS_TOKEN_SECRET")

UPLOAD_URL = "https://upload.x.com/1.1/media/upload.json"
TWEET_URL = "https://api.x.com/2/tweets"

def check_deps():
    for cmd in ["yt-dlp", "ffmpeg"]:
        if subprocess.run([cmd, "--version"], capture_output=True).returncode != 0:
            print(f"{cmd} not found. Please install it.")
            sys.exit(1)
    if not all([API_KEY, API_SECRET, ACCESS_TOKEN, ACCESS_SECRET]):
        print("Missing X API credentials in environment variables.")
        print("Set X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_TOKEN_SECRET")
        sys.exit(1)

def clip_video(url, start, end, output="clip.mp4"):
    print(f"Clipping {url} [{start} -> {end}]...")
    temp = "temp_full.mp4"
    subprocess.run([
        "yt-dlp", "-f", "best[height<=720]", "-o", temp, "--no-playlist", url
    ], check=True)
    subprocess.run([
        "ffmpeg", "-y", "-ss", start, "-to", end,
        "-i", temp, "-c", "copy", "-avoid_negative_ts", "make_zero",
        output
    ], check=True)
    os.remove(temp)
    print(f"Clip saved: {output}")
    return output

def upload_video(file_path):
    oauth = OAuth1Session(API_KEY, API_SECRET, ACCESS_TOKEN, ACCESS_SECRET)
    total_bytes = os.path.getsize(file_path)
    
    # INIT
    print("Initializing upload...")
    resp = oauth.post(UPLOAD_URL, data={
        "command": "INIT",
        "total_bytes": total_bytes,
        "media_type": "video/mp4",
        "media_category": "tweet_video"
    })
    resp.raise_for_status()
    media_id = resp.json()["media_id_string"]
    
    # APPEND in chunks
    print("Uploading chunks...")
    segment_index = 0
    chunk_size = 4 * 1024 * 1024
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            files = {"media": chunk}
            data = {"command": "APPEND", "media_id": media_id, "segment_index": segment_index}
            resp = oauth.post(UPLOAD_URL, data=data, files=files)
            resp.raise_for_status()
            segment_index += 1
    
    # FINALIZE
    print("Finalizing...")
    resp = oauth.post(UPLOAD_URL, data={"command": "FINALIZE", "media_id": media_id})
    resp.raise_for_status()
    
    # Wait for processing
    processing_info = resp.json().get("processing_info")
    while processing_info and processing_info.get("state") in ("pending", "in_progress"):
        time.sleep(processing_info.get("check_after_secs", 5))
        status = oauth.get(UPLOAD_URL, params={"command": "STATUS", "media_id": media_id})
        processing_info = status.json().get("processing_info")
    
    if processing_info and processing_info.get("state") == "failed":
        raise Exception(f"Processing failed: {processing_info}")
    
    return media_id

def post_tweet(media_id, text):
    oauth = OAuth1Session(API_KEY, API_SECRET, ACCESS_TOKEN, ACCESS_SECRET)
    payload = {
        "text": text,
        "media": {"media_ids": [media_id]}
    }
    resp = oauth.post(TWEET_URL, json=payload)
    resp.raise_for_status()
    tweet_id = resp.json()["data"]["id"]
    return f"https://x.com/i/status/{tweet_id}"

def main():
    parser = argparse.ArgumentParser(description="Clip YouTube video and post to X")
    parser.add_argument("url")
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--text", required=True, help="Tweet text")
    parser.add_argument("--output", default="clip.mp4")
    args = parser.parse_args()

    check_deps()
    clip_path = clip_video(args.url, args.start, args.end, args.output)
    media_id = upload_video(clip_path)
    url = post_tweet(media_id, args.text)
    print(f"Posted! {url}")

if __name__ == "__main__":
    main()
