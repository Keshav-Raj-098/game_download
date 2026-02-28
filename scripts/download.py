import os
import sys
import time
import logging
import requests
from playwright.sync_api import sync_playwright
from load_dotenv import load_dotenv
import time

load_dotenv()



class GameDownloader:
    def __init__(self, download_dir: str,brave_application_path:str, headless: bool = True,
        log_level: int = logging.INFO):
        self.download_dir = download_dir
        self.headless = headless
        self.browser_path = brave_application_path
        self.completed = []
        self.failed = []

        # Setup logger
        self.logger = logging.getLogger("GameDownloader")
        self.logger.setLevel(log_level)
        if not self.logger.handlers:
            # Console handler
            ch = logging.StreamHandler()
            ch.setLevel(log_level)
            ch.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S"))
            self.logger.addHandler(ch)

    @staticmethod
    def format_size(size_bytes):
        for unit in ["B", "KB", "MB", "GB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} TB"

    def _download_with_progress(self, download_url, dest_path, cookies_dict=None):
        """Stream-download a file with a live progress bar."""
        session = requests.Session()
        if cookies_dict:
            session.cookies.update(cookies_dict)

        resp = session.get(download_url, stream=True, timeout=600)
        resp.raise_for_status()
        total = int(resp.headers.get("content-length", 0))
        downloaded = 0
        start = time.time()

        with open(dest_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 64):
                f.write(chunk)
                downloaded += len(chunk)
                elapsed = time.time() - start
                speed = downloaded / elapsed if elapsed > 0 else 0

                global_elapsed = self.format_elapsed(time.time() - self._global_start)

                if total:
                    pct = downloaded / total * 100
                    filled = int(30 * downloaded / total)
                    bar = "█" * filled + "░" * (30 - filled)
                    print(
                        f"\r  [{global_elapsed}] {bar} {pct:5.1f}% | {self.format_size(downloaded)}/{self.format_size(total)} | {self.format_size(speed)}/s   ",
                        end="",
                        flush=True,
                    )
                else:
                    print(
                        f"\r  [{global_elapsed}] Downloaded: {self.format_size(downloaded)} | {self.format_size(speed)}/s   ",
                        end="",
                        flush=True,
                    )

        elapsed = time.time() - start
        print()  # newline after progress bar
        self.logger.info(f"Done in {elapsed:.1f}s (avg {self.format_size(downloaded / elapsed if elapsed else 0)}/s)")

    def _extract_download_url(self, page):
        """Extract the real download URL from the page's JS."""
        return page.evaluate("""() => {
            const scripts = document.querySelectorAll('script');
            for (const s of scripts) {
                const match = s.textContent.match(/window\\.open\\("(https:\\/\\/fuckingfast\\.co\\/dl\\/[^"]+)"/);
                if (match) return match[1];
            }
            return null;
        }""")

    def _notify_server(self, page, link):
        """Notify the server about the download (mimics the real button behavior)."""
        file_id = link.split("/")[-1].split("#")[0]
        self.logger.debug(f"Notifying server for file_id: {file_id}")
        page.evaluate(f"fetch('/f/{file_id}/dl', {{method: 'post'}})")

    @staticmethod
    def format_elapsed(seconds):
        h, rem = divmod(int(seconds), 3600)
        m, s = divmod(rem, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def download(self, links: list[str]):
        """Download all files from a list of fuckingfast.co links."""
        os.makedirs(self.download_dir, exist_ok=True)
        total = len(links)
        self.completed = []
        self.failed = []
        self._global_start = time.time()

        self.logger.info(f"{'='*60}")
        self.logger.info(f"Starting download of {total} files to {self.download_dir}")
        self.logger.info(f"{'='*60}")

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=self.headless,
                executable_path=self.browser_path,
            )
            context = browser.new_context(accept_downloads=True)
            page = context.new_page()

            for i, link in enumerate(links, 1):
                filename = link.split("#")[-1] if "#" in link else f"file_{i}"
                self.logger.info(f"[{i}/{total}] {filename}")
                self.logger.debug(f"Opening: {link}")

                try:
                    page.goto(link, timeout=60000)
                    page.wait_for_load_state("networkidle")

                    page.wait_for_selector(
                        "button:has-text('DOWNLOAD')", state="visible", timeout=30000
                    )

                    dl_url = self._extract_download_url(page)
                    if not dl_url:
                        self.logger.error(f"Could not find download URL in page JS for {filename}")
                        self.failed.append({"link": link, "filename": filename, "error": "No download URL found"})
                        continue

                    self.logger.debug(f"Got download URL: {dl_url[:80]}...")
                    self._notify_server(page, link)

                    cookies = context.cookies()
                    cookies_dict = {c["name"]: c["value"] for c in cookies}

                    dest_path = os.path.join(self.download_dir, filename)
                    self.logger.info(f"Downloading: {filename}")
                    self._download_with_progress(dl_url, dest_path, cookies_dict)
                    self.logger.info(f"Saved: {dest_path}")
                    self.completed.append({"link": link, "filename": filename, "path": dest_path})

                except Exception as e:
                    self.logger.error(f"FAILED {filename}: {e}")
                    self.failed.append({"link": link, "filename": filename, "error": str(e)})
                    continue

            browser.close()

        total_elapsed = self.format_elapsed(time.time() - self._global_start)
        self.logger.info(f"{'='*60}")
        self.logger.info(f"Completed: {len(self.completed)}/{total} | Failed: {len(self.failed)}/{total} | Total time: {total_elapsed}")
        if self.failed:
            self.logger.warning("Failed files:")
            for f in self.failed:
                self.logger.warning(f"  - {f['filename']}: {f['error'][:80]}")
        self.logger.info(f"Files saved to {self.download_dir}")
        self.logger.info(f"{'='*60}")

    @staticmethod
    def load_links(filepath: str = "links.txt") -> list[str]:
        """Load links from a text file."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"{filepath} not found. Please run extract_link.py first.")
        with open(filepath) as f:
            links = [line.strip() for line in f if line.strip()]
        logging.getLogger("GameDownloader").info(f"Loaded {len(links)} links from {filepath}")
        return links


if __name__ == "__main__":
    
    DOWNLOAD_DIR = os.getenv("DOWNLOAD_DIR", None)
    BRAVE_APPLICATION_PATH = os.getenv("BRAVE_APPLICATION_PATH", None)

    if not DOWNLOAD_DIR:
        raise Exception("DOWNLOAD_DIR not set in .env file. Please set it to your desired download directory.")

    if not BRAVE_APPLICATION_PATH:
        raise Exception("BRAVE_APPLICATION_PATH not set in .env file. Please set it to the path of your Brave browser executable.")

    downloader = GameDownloader(brave_application_path=BRAVE_APPLICATION_PATH, download_dir=DOWNLOAD_DIR)
    links = downloader.load_links()
    downloader.download(links)