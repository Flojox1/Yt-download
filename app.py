"""HTTP API for the yt-download service.

Only publicly accessible YouTube URLs are accepted. This service does not use
cookies, accounts, DRM workarounds, or other access-control bypasses.
"""
from __future__ import annotations

import logging
import shutil
import tempfile
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.downloader import YouTubeDownloader
from src.utils import validate_url

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("yt-download-api")

app = FastAPI(
    title="yt-download API",
    version="1.0.0",
    description="Download publicly accessible videos you own or are authorized to save.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


class DownloadRequest(BaseModel):
    url: str = Field(min_length=12, max_length=2048)
    format: Literal["video", "audio"] = "video"
    quality: str = Field(default="best", max_length=8)
    output: Literal["mp4", "mp3", "m4a"] = "mp4"


class InfoRequest(BaseModel):
    url: str = Field(min_length=12, max_length=2048)


def _remove_directory(path: str) -> None:
    shutil.rmtree(path, ignore_errors=True)


@app.api_route("/", methods=["GET", "HEAD"])
def root() -> dict[str, str]:
    return {
        "service": "yt-download API",
        "status": "online",
        "docs": "/docs",
        "health": "/health",
    }


@app.api_route("/health", methods=["GET", "HEAD"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/info")
def video_info(request: InfoRequest) -> dict:
    if not validate_url(request.url):
        raise HTTPException(status_code=400, detail="Only HTTPS YouTube URLs are accepted.")
    downloader = YouTubeDownloader(tempfile.mkdtemp(prefix="yt-info-"))
    try:
        info = downloader.get_video_info(request.url)
        if not info:
            raise HTTPException(status_code=422, detail="Video information could not be read.")
        return info
    finally:
        _remove_directory(str(downloader.output_dir))


@app.post("/api/download")
def download(request: DownloadRequest, background_tasks: BackgroundTasks):
    if not validate_url(request.url):
        raise HTTPException(status_code=400, detail="Only HTTPS YouTube URLs are accepted.")

    if request.format == "video":
        if request.output != "mp4":
            raise HTTPException(status_code=400, detail="Video output must be MP4.")
        allowed_quality = {"144p", "240p", "360p", "480p", "720p", "1080p", "1440p", "2160p", "best", "worst"}
    else:
        if request.output not in {"mp3", "m4a"}:
            raise HTTPException(status_code=400, detail="Audio output must be MP3 or M4A.")
        allowed_quality = {"best", "worst", "128k", "192k", "256k", "320k"}

    if request.quality not in allowed_quality:
        raise HTTPException(status_code=400, detail="Unsupported quality for selected format.")

    work_dir = tempfile.mkdtemp(prefix="yt-download-")
    downloader = YouTubeDownloader(work_dir)
    try:
        ok = downloader.download_single(
            request.url, request.format, request.quality, request.output
        )
        if not ok:
            raise HTTPException(
                status_code=422,
                detail="Download failed. The video may be unavailable or require authorization.",
            )

        expected_ext = request.output
        candidates = [
            item for item in Path(work_dir).iterdir()
            if item.is_file() and item.suffix.lower() == f".{expected_ext}"
        ]
        if not candidates:
            raise HTTPException(status_code=500, detail="The downloaded file was not produced.")

        result = max(candidates, key=lambda item: item.stat().st_mtime)
        # FileResponse streams the file; remove its private temporary directory afterwards.
        background_tasks.add_task(_remove_directory, work_dir)
        return FileResponse(
            path=result,
            filename=result.name,
            media_type="audio/mpeg" if expected_ext == "mp3" else (
                "audio/mp4" if expected_ext == "m4a" else "video/mp4"
            ),
            background=background_tasks,
        )
    except HTTPException:
        _remove_directory(work_dir)
        raise
    except Exception:
        logger.exception("Unexpected download failure")
        _remove_directory(work_dir)
        raise HTTPException(status_code=500, detail="Unexpected server error.") from None
