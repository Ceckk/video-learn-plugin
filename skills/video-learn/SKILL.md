---
name: video-learn
description: This skill MUST be used whenever the user shares a video URL — YouTube (youtube.com, youtu.be), Instagram Reel, TikTok, Twitter/X video, Vimeo, or any other video platform. Also use when user says 'watch this', 'learn from this video', 'summarize this video', 'transcribe this', or shares any URL containing /video/, /reel/, /watch, /shorts/. Extracts transcript, summarizes key points, saves notes locally.
user-invocable: true
argument-hint: <video-url> [focus hint]
---

# /video-learn — Learn from Any Video

Extract transcripts from any video platform, summarize key takeaways, and save structured notes to `./video-notes/`.

**YouTube** uses the YouTube transcript MCP (fast, accurate captions).
**All other platforms** use yt-dlp + Whisper local transcription.

## Quick Reference
- **`/video-learn <URL>`** — any video platform: YouTube, Instagram, TikTok, Twitter/X, Vimeo, and 1000+ sites
- **Optional focus hint:** `/video-learn <URL> focus on <topic>` — weights summary toward that topic
- **YouTube:** MCP transcript (fast, accurate) → fallback to yt-dlp + Whisper if unavailable
- **All other platforms:** yt-dlp downloads audio → Whisper transcribes locally (no paid APIs)
- **Steps:** transcript → sequential thinking summary (overview, takeaways, quotes, action items) → save to `./video-notes/`
- **Saves to:** `./video-notes/<video-slug>.md` in the current working directory

## Input

`$ARGUMENTS` must include a video URL. Optionally include a focus hint:
- `/video-learn https://youtube.com/watch?v=abc123` — YouTube (uses MCP)
- `/video-learn https://instagram.com/reel/abc123` — Instagram Reel
- `/video-learn https://tiktok.com/@user/video/123 focus on the trading setup` — with focus
- `/video-learn https://x.com/user/status/123` — Twitter/X video
- `/video-learn https://vimeo.com/123456` — Vimeo

## Workflow

### 1. Parse URL and detect platform

Extract the URL from `$ARGUMENTS`. Everything after the URL is the focus hint.

Detect platform from the URL:
- **YouTube** (youtube.com, youtu.be) → go to Step 2A
- **All other platforms** → go to Step 2B

### 2A. YouTube transcript (MCP)

Use `mcp__youtube-transcript__get_transcript` with the YouTube URL.
- Default language: `en`
- If transcript unavailable, fall back to Step 2B (yt-dlp + Whisper)

Get video title via `WebFetch` on the URL. If that fails, ask the user.

Set `platform` = "youtube", `method` = "youtube-mcp".

→ Go to Step 3.

### 2B. General video transcript (yt-dlp + Whisper)

Get video info:
```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/video-learn/video-transcribe.py "URL" --info --json
```

Extract transcript:
```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/video-learn/video-transcribe.py "URL" --json
```

This tries in order:
1. Download existing subtitles/captions (fastest)
2. Download audio + transcribe with Whisper base model

For long videos (>10 min), use `--model small` for better accuracy.

If transcription fails (private video, login required), report the error.

→ Go to Step 3.

### 3. Summarize

Use `mcp__sequential-thinking__sequentialthinking` to analyze the transcript:

1. **Overview** — What is this video about? (1-2 sentences)
2. **Key Takeaways** — 5-10 bullet points of the most important insights
3. **Notable Quotes** — 2-3 direct quotes that capture the core message
4. **Action Items** — Concrete things to try, implement, or research further
5. **Relevance** — How does this connect to existing knowledge or current projects?

If a focus hint was provided, weight the summary toward that topic.

### 4. Save notes

Save to `./video-notes/<video-slug>.md` in the current working directory. Create the `./video-notes/` folder if it doesn't exist.

The `<video-slug>` is a filesystem-safe lowercased slug derived from the video title — replace spaces with hyphens, strip non-alphanumeric characters, cap at ~60 chars.

Write the notes:

```markdown
---
created: <today YYYY-MM-DD>
type: video-notes
source: <video URL>
platform: <youtube | instagram | tiktok | twitter | vimeo | etc.>
title: <video title>
uploader: <uploader name>
duration: <seconds>
transcription-method: <youtube-mcp | subtitles | whisper-base | whisper-small>
---

# <Video Title>

## Overview
<1-2 sentence summary>

## Key Takeaways
- <bullet points>

## Notable Quotes
> "<quote>"

## Action Items
- [ ] <concrete next steps>

## Relevance
<connection to existing work/knowledge>

## Raw Transcript
<collapsed section with full transcript>
```

### 5. Print summary

Display the Key Takeaways and Action Items. Mention where the full notes were saved (e.g., `./video-notes/<slug>.md`).

---

Command: $ARGUMENTS
