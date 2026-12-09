# yt-download

A cross-platform command-line downloader for YouTube videos and playlists, built on the maintained yt-dlp project.

> **Responsible use:** Download only content you own, have permission to save, or that is licensed for downloading. Respect copyright, YouTube's terms, and local law. This project does not bypass DRM, paywalls, or access controls.

## Requirements
- Python 3.11+
- FFmpeg (needed for MP3/M4A conversion and merging separate streams)

## Install

**Windows PowerShell**
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

**macOS / Linux**
```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Usage

```bash
# Single video
python youtube_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Set resolution
python youtube_downloader.py "https://youtu.be/VIDEO_ID" --quality 720p

# Audio extraction (FFmpeg required)
python youtube_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID" --format audio --output mp3

# Playlist from the beginning
python youtube_downloader.py "https://www.youtube.com/playlist?list=PLAYLIST_ID" --playlist

# Start at playlist video 35 (1-based position)
python youtube_downloader.py "https://www.youtube.com/playlist?list=PLAYLIST_ID" --playlist --start-index 35

# Metadata only
python youtube_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID" --info

# Bulk: one URL per line; blank lines and # comments are ignored
python youtube_downloader.py --bulk urls.txt

# Help
python youtube_downloader.py --help
```

## Security
- Exact parsed hostname allowlist; lookalike hosts such as `youtube.com.attacker.example` are rejected.
- URL validation is applied to single, playlist, interactive-library, and bulk download entry points.
- No shell execution, downloaded-file execution, URL-supplied commands, yt-dlp exec hooks, or external plugins are enabled.
- Filename output is restricted and downloads are kept in the selected directory.
- Runtime dependencies are pinned. Automated CI runs tests, Ruff, Bandit, and pip-audit.

## Tests and security checks
```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
python -m bandit -r src youtube_downloader.py
python -m pip_audit -r requirements.txt
```

Review upstream release notes and security advisories before changing dependency pins.

## License
MIT. See [LICENSE](LICENSE). yt-dlp and Colorama remain third-party projects under their own licenses.
