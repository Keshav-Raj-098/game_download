import argparse
import os
import logging
from load_dotenv import load_dotenv

load_dotenv()

from scripts.extract_link import LinkExtractor
from scripts.download import GameDownloader


def get_env_or_error(key: str, description: str) -> str:
    val = os.getenv(key)
    if not val:
        raise SystemExit(f"Error: {key} not set in .env file. {description}")
    return val


def cmd_extract(args):
    """Extract links from a paste URL and save to links.txt."""
    source_url = args.url or get_env_or_error("SOURCE_URL", "Set it to the paste URL containing download links.")
    browser_path = args.browser or get_env_or_error("BRAVE_APPLICATION_PATH", "Set it to your Brave browser executable path.")
    output = args.output

    extractor = LinkExtractor(
        source_url=source_url,
        browser_path=browser_path,
        output_file=output,
        log_level=logging.DEBUG if args.verbose else logging.INFO,
    )
    extractor.extract()


def cmd_download(args):
    """Download files from links.txt."""
    download_dir = args.dir or get_env_or_error("DOWNLOAD_DIR", "Set it to your desired download directory.")
    browser_path = args.browser or get_env_or_error("BRAVE_APPLICATION_PATH", "Set it to your Brave browser executable path.")
    links_file = args.input

    downloader = GameDownloader(
        download_dir=download_dir,
        brave_application_path=browser_path,
        log_level=logging.DEBUG if args.verbose else logging.INFO,
    )
    links = downloader.load_links(links_file)
    downloader.download(links)


def cmd_run(args):
    """Extract links then download — full pipeline."""
    source_url = args.url or get_env_or_error("SOURCE_URL", "Set it to the paste URL containing download links.")
    download_dir = args.dir or get_env_or_error("DOWNLOAD_DIR", "Set it to your desired download directory.")
    browser_path = args.browser or get_env_or_error("BRAVE_APPLICATION_PATH", "Set it to your Brave browser executable path.")
    links_file = args.output
    log_level = logging.DEBUG if args.verbose else logging.INFO

    # Step 1: Extract
    extractor = LinkExtractor(
        source_url=source_url,
        browser_path=browser_path,
        output_file=links_file,
        log_level=log_level,
    )
    extractor.extract()

    # Step 2: Download
    downloader = GameDownloader(
        download_dir=download_dir,
        brave_application_path=browser_path,
        log_level=log_level,
    )
    links = downloader.load_links(links_file)
    downloader.download(links)


def main():
    parser = argparse.ArgumentParser(
        prog="game_download",
        description="Extract and download game files from paste links.",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    parser.add_argument("--browser", type=str, default=None, help="Path to Brave browser executable (overrides .env)")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # --- extract ---
    p_extract = subparsers.add_parser("extract", help="Extract download links from a paste URL")
    p_extract.add_argument("--url", type=str, default=None, help="Paste URL (overrides SOURCE_URL from .env)")
    p_extract.add_argument("-o", "--output", type=str, default="links.txt", help="Output file for links (default: links.txt)")

    # --- download ---
    p_download = subparsers.add_parser("download", help="Download files from links.txt")
    p_download.add_argument("-i", "--input", type=str, default="links.txt", help="Input file with links (default: links.txt)")
    p_download.add_argument("-d", "--dir", type=str, default=None, help="Download directory (overrides DOWNLOAD_DIR from .env)")

    # --- run ---
    p_run = subparsers.add_parser("run", help="Extract links then download (full pipeline)")
    p_run.add_argument("--url", type=str, default=None, help="Paste URL (overrides SOURCE_URL from .env)")
    p_run.add_argument("-o", "--output", type=str, default="links.txt", help="Links file (default: links.txt)")
    p_run.add_argument("-d", "--dir", type=str, default=None, help="Download directory (overrides DOWNLOAD_DIR from .env)")

    args = parser.parse_args()

    if args.command == "extract":
        cmd_extract(args)
    elif args.command == "download":
        cmd_download(args)
    elif args.command == "run":
        cmd_run(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
