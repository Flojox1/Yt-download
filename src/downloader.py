"""Downloader wrapper with conservative yt-dlp options."""
from __future__ import annotations

from pathlib import Path
import os
from typing import Any

import yt_dlp
from colorama import Fore, init

from .utils import validate_url

init(autoreset=True)


class YouTubeDownloader:
    VIDEO_QUALITIES = {
        "144p": "bestvideo[height<=144]+bestaudio/best[height<=144]",
        "240p": "bestvideo[height<=240]+bestaudio/best[height<=240]",
        "360p": "bestvideo[height<=360]+bestaudio/best[height<=360]",
        "480p": "bestvideo[height<=480]+bestaudio/best[height<=480]",
        "720p": "bestvideo[height<=720]+bestaudio/best[height<=720]",
        "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
        "1440p": "bestvideo[height<=1440]+bestaudio/best[height<=1440]",
        "2160p": "bestvideo[height<=2160]+bestaudio/best[height<=2160]",
        "best": "bestvideo+bestaudio/best",
        "worst": "worst",
    }
    AUDIO_QUALITIES = {
        "best": "bestaudio/best", "worst": "worstaudio/worst",
        "128k": "bestaudio[abr<=128]/bestaudio",
        "192k": "bestaudio[abr<=192]/bestaudio",
        "256k": "bestaudio[abr<=256]/bestaudio",
        "320k": "bestaudio[abr<=320]/bestaudio",
    }

    def __init__(self, output_dir: str | Path = "downloads") -> None:
        self.output_dir = Path(output_dir).expanduser().resolve()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        if not self.output_dir.is_dir():
            raise ValueError("Output path must be a directory.")

    def get_ydl_opts(
        self, format_type: str = "video", quality: str = "best",
        output_format: str = "mp4", *, playlist: bool = False,
        start_index: int = 1,
    ) -> dict[str, Any]:
        if not isinstance(start_index, int) or start_index < 1:
            raise ValueError("Playlist start index must be a positive integer.")
        if format_type not in {"video", "audio"}:
            raise ValueError("Format must be video or audio.")
        if format_type == "video" and output_format != "mp4":
            raise ValueError("Video output supports MP4 only.")
        if format_type == "audio" and output_format not in {"mp3", "m4a"}:
            raise ValueError("Audio output must be MP3 or M4A.")
        qualities = self.AUDIO_QUALITIES if format_type == "audio" else self.VIDEO_QUALITIES
        if quality not in qualities:
            raise ValueError("Unsupported quality for selected format.")

        # Prefer a Render Secret File for the user's own YouTube session cookies.
        # Cookie contents are never copied into source control or logs.
        cookie_path = Path(os.environ.get("YOUTUBE_COOKIES_FILE", "/etc/secrets/youtube_cookies.txt"))
        cookie_file = str(cookie_path) if cookie_path.is_file() else None

        opts: dict[str, Any] = {
            "format": qualities[quality],
            "outtmpl": str(self.output_dir / "%(title).180B [%(id)s].%(ext)s"),
            "restrictfilenames": True,
            "windowsfilenames": True,
            "noplaylist": not playlist,
            "ignoreerrors": False,
            "quiet": False,
            "continuedl": True,
            "overwrites": False,
            "retries": 3,
            "fragment_retries": 3,
            "socket_timeout": 20,
            "cachedir": False,
            "writethumbnail": False,
            "writeinfojson": False,
            "writesubtitles": False,
            "writeautomaticsub": False,
            "usenetrc": False,
            "cookiefile": cookie_file,
            "cookiesfrombrowser": None,
        }
        if playlist and start_index > 1:
            opts["playlist_items"] = f"{start_index}:"
        if format_type == "audio":
            opts["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": output_format,
                "preferredquality": quality.removesuffix("k") if quality.endswith("k") else "192",
            }]
        return opts

    @staticmethod
    def _check_url(url: str) -> None:
        if not validate_url(url):
            raise ValueError("Only HTTPS URLs on an exact YouTube hostname are accepted.")

    def download_single(self, url: str, format_type: str = "video",
                        quality: str = "best", output_format: str = "mp4") -> bool:
        try:
            self._check_url(url)
            print(f"{Fore.CYAN}Starting download…")
            with yt_dlp.YoutubeDL(self.get_ydl_opts(format_type, quality, output_format)) as ydl:
                code = ydl.download([url])
            return code == 0
        except (ValueError, yt_dlp.utils.DownloadError, OSError) as exc:
            print(f"{Fore.RED}Download error: {exc}")
            return False

    def download_playlist(self, url: str, format_type: str = "video",
                          quality: str = "best", output_format: str = "mp4",
                          start_index: int = 1) -> dict[str, Any]:
        try:
            self._check_url(url)
            opts = self.get_ydl_opts(
                format_type, quality, output_format, playlist=True, start_index=start_index
            )
            with yt_dlp.YoutubeDL(opts) as ydl:
                code = ydl.download([url])
            return {"success": code == 0}
        except (ValueError, yt_dlp.utils.DownloadError, OSError) as exc:
            print(f"{Fore.RED}Playlist error: {exc}")
            return {"success": False, "error": str(exc)}

    def bulk_download(self, urls: list[str], format_type: str = "video",
                      quality: str = "best", output_format: str = "mp4") -> dict[str, Any]:
        invalid = [url for url in urls if not validate_url(url)]
        if invalid:
            raise ValueError(f"Refusing {len(invalid)} invalid/non-YouTube URL(s).")
        result: dict[str, Any] = {"successful": 0, "failed": 0, "errors": []}
        for index, url in enumerate(urls, 1):
            print(f"{Fore.CYAN}[{index}/{len(urls)}] {url}")
            if self.download_single(url, format_type, quality, output_format):
                result["successful"] += 1
            else:
                result["failed"] += 1
                result["errors"].append(url)
        return result

    def get_video_info(self, url: str) -> dict[str, Any] | None:
        try:
            self._check_url(url)
            cookie_path = Path(os.environ.get("YOUTUBE_COOKIES_FILE", "/etc/secrets/youtube_cookies.txt"))
            opts = {
                "quiet": True, "no_warnings": True, "noplaylist": True,
                "cachedir": False, "socket_timeout": 20, "retries": 2,
                "usenetrc": False, "cookiefile": str(cookie_path) if cookie_path.is_file() else None, "cookiesfrombrowser": None,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
            if not info:
                return None
            return {
                "title": info.get("title") or "Unknown",
                "duration": info.get("duration"),
                "uploader": info.get("uploader") or "Unknown",
                "view_count": info.get("view_count"),
                "upload_date": info.get("upload_date") or "Unknown",
            }
        except (ValueError, yt_dlp.utils.DownloadError, OSError) as exc:
            print(f"{Fore.RED}Metadata error: {exc}")
            return None
