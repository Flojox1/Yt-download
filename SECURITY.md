# Security policy

## Supported versions

The latest commit on `main` is the supported version. Runtime dependencies are pinned in `requirements.txt`.

## Reporting a vulnerability

Please do not publish exploit details in a public issue. Use GitHub's private vulnerability reporting feature for this repository, if enabled, or contact the repository owner privately.

## Security design

- URL parsing and exact-host allowlisting are performed before handing a URL to yt-dlp.
- The application does not accept arbitrary yt-dlp options from URL input.
- No shell command, post-download execution hook, external plugin, cookie import, or browser-profile access is configured.
- Bulk input is validated in full before downloads begin.
- CI runs tests, Ruff, Bandit, and pip-audit.

Security checks reduce risk but do not guarantee that the application or its dependencies are vulnerability-free. Keep Python, FFmpeg, and dependencies updated.
