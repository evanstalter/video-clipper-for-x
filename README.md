# video-clipper-for-x

Simple automated tool to clip a segment from a YouTube video and post it directly to X.

## Features
- Clips any YouTube video by start/end timestamps using `yt-dlp` + `ffmpeg`
- Uploads the MP4 and posts it to X via the official API
- Credentials stored securely in environment variables or `.env` (never committed)

## Prerequisites
1. Python 3.8 or higher
2. [ffmpeg](https://ffmpeg.org/download.html) installed and available on your PATH
3. An X developer account and app with read/write permissions  
   → Create one at [developer.x.com](https://developer.x.com)
4. Note: The X API is **pay-per-use** as of 2026. Posting costs a small amount of credits per request.

## Setup
```bash
# Clone the repo
git clone https://github.com/evanstalter/video-clipper-for-x.git
cd video-clipper-for-x

# Install dependencies
pip install -r requirements.txt

# Copy the example env file and fill in your X API credentials
cp .env.example .env
# Edit .env with your actual keys (Consumer Key, Secret, Access Token, Access Token Secret)
```

## Usage
```bash
python clip_and_post.py \
  --url "https://youtu.be/lbYw_14zm7M" \
  --start "1:48" \
  --end "3:10" \
  --text "Gen. John Kelly on the words that mattered after losing his son."
```

The script will download only the requested segment, upload it, and post it to your X account.

## Important Notes
- Downloading content from YouTube may violate YouTube’s Terms of Service. Use only for personal, educational, or fair-use purposes.
- Keep your `.env` file private. It is listed in `.gitignore` by default in most setups; do not commit credentials.
- Video length limits on X depend on your account (free accounts are shorter; Premium allows longer).

## Troubleshooting
- If `yt-dlp` fails with 403s, update it: `pip install -U yt-dlp`
- Make sure `ffmpeg` is on your PATH (`ffmpeg -version`)
- Double-check that your X app has the correct permissions and that the keys match the authenticated user.

Contributions and improvements welcome!
