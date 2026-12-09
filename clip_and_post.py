#!/usr/bin/env python3
"""
YouTube video clipper that automatically posts the clip to X.

Usage:
  python clip_and_post.py --url <youtube_url> --start 1:30 --end 2:45 --text "Your tweet text"

Requires:
  - Python 3.8+
  - ffmpeg on PATH
  - pip install -r requirements.txt
  - X API credentials in environment variables or .env file

X API is pay-per-use. Create a developer app at https://developer.x.com
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

import tweepy
from dotenv import load_dotenv

load_dotenv()

def get_credentials():
    required = ["X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_TOKEN_SECRET"]
    creds = {k: os.getenv(k) for k in required}
    missing = [k for k, v in creds.items() if not v]
    if missing:
        print(f"Missing environment variables: {', '.join(missing)}")
        print("Set them in a .env file or export them before running.")
        sys.exit(1)
    return creds

def clip_youtube(url: str, start: str, end: str, output: str = "clip.mp4") -> str:
    """Download and clip using yt-dlp --download-sections."""
    output_path = Path(output)
    if output_path.exists():
        output_path.unlink()

    cmd = [
        "yt-dlp",
        "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--merge-output-format", "mp4",
        "--download-sections", f"*{start}-{end}",
        "--force-keyframes-at-cuts",
        "-o", str(output_path),
        url,
    ]
    print("Clipping video...")
    print(" ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("yt-dlp failed:", result.stderr)
        sys.exit(1)
    if not output_path.exists():
        print("Clip file was not created.")
        sys.exit(1)
    print(f"Clip saved to {output_path}")
    return str(output_path)

def post_to_x(video_path: str, text: str, creds: dict):
    """Upload video and post to X using tweepy."""
    auth = tweepy.OAuth1UserHandler(
        creds["X_API_KEY"],
        creds["X_API_SECRET"],
        creds["X_ACCESS_TOKEN"],
        creds["X_ACCESS_TOKEN_SECRET"],
    )
    api = tweepy.API(auth)
    client = tweepy.Client(
        consumer_key=creds["X_API_KEY"],
        consumer_secret=creds["X_API_SECRET"],
        access_token=creds["X_ACCESS_TOKEN"],
        access_token_secret=creds["X_ACCESS_TOKEN_SECRET"],
    )

    print("Uploading video to X (this may take a moment)...")
    media = api.media_upload(
        video_path,
        media_category="tweet_video",
        chunked=True,
    )
    media_id = media.media_id

    print("Creating post...")
    response = client.create_tweet(text=text, media_ids=[media_id])
    post_id = response.data["id"]
    url = f"https://x.com/i/status/{post_id}"
    print(f"Posted successfully: {url}")
    return url

def main():
    parser = argparse.ArgumentParser(description="Clip a YouTube video and post it to X")
    parser.add_argument("--url", required=True, help="YouTube video URL")
    parser.add_argument("--start", required=True, help="Start time (e.g. 1:30 or 90)")
    parser.add_argument("--end", required=True, help="End time (e.g. 2:45 or 165)")
    parser.add_argument("--text", required=True, help="Text for the X post")
    parser.add_argument("--output", default="clip.mp4", help="Output clip filename")
    args = parser.parse_args()

    creds = get_credentials()
    clip_path = clip_youtube(args.url, args.start, args.end, args.output)
    post_to_x(clip_path, args.text, creds)

if __name__ == "__main__":
    main()
