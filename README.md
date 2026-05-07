# video-learn

A Claude Code plugin that turns any video URL — YouTube, Instagram, TikTok, Twitter/X, Vimeo, and 1000+ other sites — into structured notes: overview, key takeaways, notable quotes, action items, and the raw transcript.

- **YouTube** → fast caption fetch via the `youtube-transcript` MCP server.
- **Everything else** → `yt-dlp` downloads audio, then `whisper` transcribes locally. No paid APIs.

Notes are saved to `./video-notes/<slug>.md` in whatever directory Claude Code is running in.

## Install

### 1. Add this marketplace and install the plugin

In Claude Code:

```
/plugin marketplace add https://github.com/REPLACE_WITH_YOUR_USERNAME/video-learn-plugin
/plugin install video-learn
```

### 2. Install the system dependencies

The plugin shells out to `yt-dlp` and `whisper`, so you need them on your `$PATH`.

**macOS:**
```bash
brew install yt-dlp ffmpeg
pip3 install openai-whisper
```

**Linux (Debian/Ubuntu):**
```bash
sudo apt install yt-dlp ffmpeg python3-pip
pip3 install openai-whisper
```

**Windows:**
```powershell
winget install yt-dlp ffmpeg
pip install openai-whisper
```

The first time you transcribe a non-YouTube video, Whisper will download its `base` model (~140 MB). This is a one-time cost.

### 3. Configure the required MCP servers

`/video-learn` calls two MCP servers. Add them to your Claude Code MCP config (`~/.claude/settings.json` or via the `/mcp` UI):

| MCP server | Used for | Repo |
| --- | --- | --- |
| `youtube-transcript` | Fast caption fetch on YouTube URLs | https://github.com/kimtaeyoon83/mcp-server-youtube-transcript |
| `sequential-thinking` | The summarization step | https://github.com/modelcontextprotocol/servers/tree/main/src/sequentialthinking |

Without `sequential-thinking` the skill cannot summarize. Without `youtube-transcript` YouTube URLs fall back to the `yt-dlp` + Whisper path (slower but functional).

## Usage

```
/video-learn <video-url> [focus hint]
```

Examples:

```
/video-learn https://youtu.be/dQw4w9WgXcQ
/video-learn https://www.tiktok.com/@user/video/123456
/video-learn https://vimeo.com/76979871 focus on the cinematography
```

The plugin writes the result to `./video-notes/<slug>.md` and prints the key takeaways inline.

## What's in the notes file

```yaml
---
created: 2026-05-07
type: video-notes
source: https://...
platform: youtube
title: ...
uploader: ...
duration: 612
transcription-method: youtube-mcp
---

# <title>
## Overview
## Key Takeaways
## Notable Quotes
## Action Items
## Relevance
## Raw Transcript
```

## Limits

- Whisper transcription has a 5-minute hard timeout per call. Very long videos (>1 hour) may time out — use `--model tiny` for speed, or split the video first.
- Some platforms (private Instagram, login-walled Twitter) cannot be downloaded by `yt-dlp` and will fail with an authentication error.
- The `youtube-transcript` MCP relies on official captions. If a YouTube video has captions disabled, the skill falls back to `yt-dlp` + Whisper automatically.

## License

MIT — see [LICENSE](./LICENSE).
