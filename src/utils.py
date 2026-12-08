"""Input validation and display helpers."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

YOUTUBE_HOSTS = frozenset({
    "youtube.com", "www.youtube.com", "m.youtube.com",
    "music.youtube.com", "youtu.be",
})


def validate_url(url: str) -> bool:
    """Accept only HTTPS URLs on exact YouTube hostnames."""
    if not isinstance(url, str) or not url or url != url.strip():
        return False
    if any(ord(char) < 32 or char.isspace() for char in url):
        return False
    try:
        parsed = urlsplit(url)
        hostname = (parsed.hostname or "").rstrip(".").lower()
        if parsed.username is not None or parsed.password is not None:
            return False
        port = parsed.port
        return (
            parsed.scheme.lower() == "https"
            and hostname in YOUTUBE_HOSTS
            and port in (None, 443)
            and parsed.path not in ("", "/")
        )
    except ValueError:
        return False


def load_urls_from_file(file_path: str | Path) -> list[str]:
    """Read a UTF-8 URL list; reject the file if any active line is unsafe."""
    path = Path(file_path).expanduser()
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Could not read URL list '{path}': {exc}") from exc
    urls: list[str] = []
    invalid: list[int] = []
    for number, raw in enumerate(lines, 1):
        item = raw.strip()
        if not item or item.startswith("#"):
            continue
        if validate_url(item):
            urls.append(item)
        else:
            invalid.append(number)
    if invalid:
        raise ValueError("Invalid/non-YouTube URL on line(s): " + ", ".join(map(str, invalid)))
    return urls


def format_duration(seconds: int | float | None) -> str:
    if seconds is None or seconds <= 0:
        return "Unknown"
    hours, remainder = divmod(int(seconds), 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def format_views(views: int | None) -> str:
    if views is None or views < 0:
        return "Unknown"
    if views >= 1_000_000_000:
        return f"{views / 1_000_000_000:.1f}B"
    if views >= 1_000_000:
        return f"{views / 1_000_000:.1f}M"
    if views >= 1_000:
        return f"{views / 1_000:.1f}K"
    return str(views)
