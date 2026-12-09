#!/usr/bin/env python3
"""Command-line interface for yt-download."""
from __future__ import annotations

import argparse

from colorama import Fore, init

from src.downloader import YouTubeDownloader
from src.utils import format_duration, format_views, load_urls_from_file, validate_url

init(autoreset=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Download content you own or are authorized to save from YouTube.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("url", nargs="?", help="YouTube video or playlist URL")
    parser.add_argument("-f", "--format", choices=("video", "audio"), default="video")
    parser.add_argument("-q", "--quality", choices=(
        "144p", "240p", "360p", "480p", "720p", "1080p", "1440p", "2160p",
        "best", "worst", "128k", "192k", "256k", "320k",
    ), default="best")
    parser.add_argument("-o", "--output", choices=("mp4", "mp3", "m4a"), default="mp4")
    parser.add_argument("-d", "--dir", default="downloads", help="Download directory")
    parser.add_argument("-p", "--playlist", action="store_true")
    parser.add_argument("--start-index", type=int, default=1,
                        help="1-based playlist video number to start from")
    parser.add_argument("-b", "--bulk", help="Text file with one YouTube URL per line")
    parser.add_argument("-i", "--info", action="store_true", help="Metadata only")
    parser.add_argument("--version", action="version", version="yt-download 2.0.0")
    return parser


def interactive_mode(downloader: YouTubeDownloader, args: argparse.Namespace) -> int:
    """Interactive mode; every entered URL is validated before use."""
    print("yt-download interactive mode. Type 'quit' to exit.")
    while True:
        try:
            url = input("YouTube URL: ").strip()
        except EOFError:
            print()
            return 0
        if url.lower() in {"quit", "exit", "q"}:
            return 0
        if not url:
            continue
        if not validate_url(url):
            print(f"{Fore.RED}Rejected: enter a valid HTTPS YouTube URL.")
            continue
        print("1. Download video/audio")
        print("2. Download playlist")
        print("3. Show metadata")
        print("4. Enter another URL")
        choice = input("Choice [1-4]: ").strip()
        if choice == "1":
            downloader.download_single(url, args.format, args.quality, args.output)
        elif choice == "2":
            raw_start = input("Start from which video number? [1]: ").strip()
            try:
                start_index = int(raw_start) if raw_start else 1
                if start_index < 1:
                    raise ValueError
            except ValueError:
                print(f"{Fore.RED}Enter a positive video number.")
                continue
            downloader.download_playlist(
                url, args.format, args.quality, args.output, start_index=start_index
            )
        elif choice == "3":
            info = downloader.get_video_info(url)
            if info:
                print(f"Title: {info['title']}")
                print(f"Duration: {format_duration(info['duration'])}")
                print(f"Uploader: {info['uploader']}")
                print(f"Views: {format_views(info['view_count'])}")
                print(f"Upload date: {info['upload_date']}")
        elif choice != "4":
            print("Invalid choice. Select 1-4.")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.start_index < 1:
        print(f"{Fore.RED}--start-index must be at least 1.")
        return 2
    if args.start_index != 1 and not args.playlist:
        print(f"{Fore.RED}--start-index can only be used with --playlist.")
        return 2
    if args.format == "video" and args.quality.endswith("k"):
        print(f"{Fore.RED}Audio bitrates require --format audio.")
        return 2
    if args.format == "audio" and args.quality.endswith("p"):
        print(f"{Fore.RED}Video resolutions require --format video.")
        return 2
    if args.format == "video" and args.output != "mp4":
        print(f"{Fore.RED}Video output currently supports MP4 only.")
        return 2
    if args.info and (args.bulk or args.playlist):
        print(f"{Fore.RED}--info cannot be combined with --bulk or --playlist.")
        return 2
    try:
        downloader = YouTubeDownloader(args.dir)
        if args.bulk:
            urls = load_urls_from_file(args.bulk)
            if not urls:
                print("No valid URLs in input file.")
                return 1
            result = downloader.bulk_download(urls, args.format, args.quality, args.output)
            return 0 if result["failed"] == 0 else 1
        if not args.url:
            return interactive_mode(downloader, args)
        if not validate_url(args.url):
            print(f"{Fore.RED}Rejected: URL is not on an allowed YouTube hostname.")
            return 2
        if args.info:
            info = downloader.get_video_info(args.url)
            if not info:
                return 1
            print(f"Title: {info['title']}")
            print(f"Duration: {format_duration(info['duration'])}")
            print(f"Uploader: {info['uploader']}")
            print(f"Views: {format_views(info['view_count'])}")
            print(f"Upload date: {info['upload_date']}")
            return 0
        if args.playlist:
            return 0 if downloader.download_playlist(
                args.url, args.format, args.quality, args.output,
                start_index=args.start_index,
            ).get("success") else 1
        return 0 if downloader.download_single(
            args.url, args.format, args.quality, args.output
        ) else 1
    except (ValueError, OSError) as exc:
        print(f"{Fore.RED}Error: {exc}")
        return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nInterrupted.")
        raise SystemExit(130) from None
