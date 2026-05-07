#!/usr/bin/env python3
"""Download and transcribe video from any platform using yt-dlp + Whisper.

Supports: Instagram, TikTok, Twitter/X, Vimeo, Facebook, Reddit, and 1000+ sites.
Falls back to Whisper local transcription when no subtitles are available.

Usage:
    python3 video-transcribe.py "URL"                          # Auto-detect, base model
    python3 video-transcribe.py "URL" --model small            # Better accuracy
    python3 video-transcribe.py "URL" --subs-only              # Try subtitles first, skip Whisper
    python3 video-transcribe.py "URL" --output /tmp/result     # Custom output prefix
    python3 video-transcribe.py "URL" --json                   # JSON output
    python3 video-transcribe.py "URL" --info                   # Just print video info, no transcription

Requires: brew install yt-dlp ffmpeg && pip3 install openai-whisper
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time


def detect_platform(url):
    """Detect which platform the URL is from."""
    url_lower = url.lower()
    if "youtube.com" in url_lower or "youtu.be" in url_lower:
        return "youtube"
    elif "instagram.com" in url_lower:
        return "instagram"
    elif "tiktok.com" in url_lower:
        return "tiktok"
    elif "twitter.com" in url_lower or "x.com" in url_lower:
        return "twitter"
    elif "vimeo.com" in url_lower:
        return "vimeo"
    elif "facebook.com" in url_lower or "fb.watch" in url_lower:
        return "facebook"
    elif "reddit.com" in url_lower:
        return "reddit"
    else:
        return "unknown"


def get_video_info(url):
    """Get video metadata using yt-dlp."""
    cmd = [
        "yt-dlp", "--dump-json", "--no-download", url
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            return {
                "title": data.get("title", "Unknown"),
                "uploader": data.get("uploader", "Unknown"),
                "duration": data.get("duration", 0),
                "description": (data.get("description") or "")[:500],
                "platform": data.get("extractor", "unknown"),
                "url": data.get("webpage_url", url),
                "upload_date": data.get("upload_date", ""),
            }
        return {"title": "Unknown", "uploader": "Unknown", "duration": 0,
                "description": "", "platform": detect_platform(url), "url": url}
    except Exception as e:
        return {"title": "Unknown", "uploader": "Unknown", "duration": 0,
                "description": "", "platform": detect_platform(url), "url": url,
                "error": str(e)}


def try_get_subtitles(url, workdir):
    """Try to download existing subtitles/captions."""
    cmd = [
        "yt-dlp", "--skip-download",
        "--write-subs", "--write-auto-subs",
        "--sub-lang", "en",
        "--sub-format", "srt/vtt/best",
        "--convert-subs", "srt",
        "-o", os.path.join(workdir, "subs"),
        url
    ]
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        # Look for subtitle files
        for f in os.listdir(workdir):
            if f.endswith(".srt") or f.endswith(".vtt"):
                with open(os.path.join(workdir, f)) as fh:
                    content = fh.read()
                # Parse SRT to plain text
                text = re.sub(r'\d+\n[\d:,\s-]+-->\s+[\d:,\s-]+\n', '', content)
                text = re.sub(r'<[^>]+>', '', text)
                text = re.sub(r'\n{3,}', '\n\n', text).strip()
                if len(text) > 50:
                    return text
    except Exception:
        pass
    return None


def download_audio(url, workdir):
    """Download audio from video using yt-dlp."""
    output_path = os.path.join(workdir, "audio.mp3")
    cmd = [
        "yt-dlp",
        "-x", "--audio-format", "mp3",
        "--audio-quality", "5",  # Medium quality, smaller file
        "-o", os.path.join(workdir, "audio.%(ext)s"),
        url
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            return None, result.stderr[:500]
        # Find the audio file (yt-dlp may name it differently)
        for f in os.listdir(workdir):
            if f.endswith(".mp3") or f.endswith(".m4a") or f.endswith(".wav"):
                return os.path.join(workdir, f), None
        return None, "Audio file not found after download"
    except subprocess.TimeoutExpired:
        return None, "Download timed out after 120 seconds"
    except Exception as e:
        return None, str(e)


def transcribe_audio(audio_path, model="base"):
    """Transcribe audio using Whisper."""
    cmd = [
        "whisper", audio_path,
        "--model", model,
        "--output_format", "txt",
        "--output_dir", os.path.dirname(audio_path),
        "--language", "en",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            return None, result.stderr[:500]
        # Read the output text file
        txt_path = audio_path.rsplit(".", 1)[0] + ".txt"
        if os.path.exists(txt_path):
            with open(txt_path) as f:
                return f.read().strip(), None
        return None, "Transcript file not found"
    except subprocess.TimeoutExpired:
        return None, "Transcription timed out after 5 minutes"
    except Exception as e:
        return None, str(e)


def main():
    parser = argparse.ArgumentParser(
        description="Download and transcribe video from any platform"
    )
    parser.add_argument("url", help="Video URL (Instagram, TikTok, Twitter, etc.)")
    parser.add_argument("--model", default="base",
                        choices=["tiny", "base", "small", "medium", "large"],
                        help="Whisper model size (default: base)")
    parser.add_argument("--subs-only", action="store_true",
                        help="Only try subtitles, skip Whisper transcription")
    parser.add_argument("--output", help="Output file prefix")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--info", action="store_true", help="Print video info only")
    args = parser.parse_args()

    platform = detect_platform(args.url)

    # Step 1: Get video info
    info = get_video_info(args.url)

    if args.info:
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            print(f"Title: {info['title']}")
            print(f"Uploader: {info['uploader']}")
            print(f"Platform: {info['platform']}")
            print(f"Duration: {info['duration']}s")
            print(f"Description: {info['description'][:200]}")
        return

    with tempfile.TemporaryDirectory() as workdir:
        transcript = None
        method = None

        # Step 2: Try subtitles first
        transcript = try_get_subtitles(args.url, workdir)
        if transcript:
            method = "subtitles"

        # Step 3: Fall back to Whisper
        if not transcript and not args.subs_only:
            audio_path, err = download_audio(args.url, workdir)
            if audio_path:
                transcript, err = transcribe_audio(audio_path, args.model)
                if transcript:
                    method = f"whisper-{args.model}"
                else:
                    print(f"Error transcribing: {err}", file=sys.stderr)
                    sys.exit(1)
            else:
                print(f"Error downloading audio: {err}", file=sys.stderr)
                sys.exit(1)

        if not transcript:
            print("No transcript available (no subtitles found, use without --subs-only for Whisper)", file=sys.stderr)
            sys.exit(1)

        # Step 4: Output
        result = {
            "url": args.url,
            "platform": platform,
            "title": info["title"],
            "uploader": info["uploader"],
            "duration": info["duration"],
            "method": method,
            "transcript": transcript,
            "word_count": len(transcript.split()),
        }

        if args.output:
            output_path = args.output + ".json" if args.json else args.output + ".txt"
            with open(output_path, "w") as f:
                if args.json:
                    json.dump(result, f, indent=2)
                else:
                    f.write(f"Title: {info['title']}\n")
                    f.write(f"Uploader: {info['uploader']}\n")
                    f.write(f"Platform: {platform}\n")
                    f.write(f"Method: {method}\n")
                    f.write(f"Words: {result['word_count']}\n")
                    f.write("---\n")
                    f.write(transcript)
            print(f"Saved to: {output_path}")
        elif args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"Title: {info['title']}")
            print(f"Uploader: {info['uploader']}")
            print(f"Platform: {platform}")
            print(f"Method: {method}")
            print(f"Words: {result['word_count']}")
            print("---")
            print(transcript)


if __name__ == "__main__":
    main()
