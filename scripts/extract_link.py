import os
import sys
import time
import logging
import requests
from playwright.sync_api import sync_playwright
from load_dotenv import load_dotenv

load_dotenv()


class LinkExtractor:
    def __init__(self, source_url: str, headless: bool = True,
        browser_path: str = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        output_file: str = "links.txt",
        log_level: int = logging.INFO):
        self.source_url = source_url
        self.headless = headless
        self.browser_path = browser_path
        self.output_file = output_file
        self.links = []

        # Setup logger
        self.logger = logging.getLogger("LinkExtractor")
        self.logger.setLevel(log_level)
        if not self.logger.handlers:
            # Console handler
            ch = logging.StreamHandler()
            ch.setLevel(log_level)
            ch.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S"))
            self.logger.addHandler(ch)


    def extract(self) -> list[str]:
        """Extract download links from a PrivateBin paste URL."""
        self.logger.info("Launching browser...")
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=self.headless,
                executable_path=self.browser_path,
            )
            page = browser.new_page()
            self.logger.info("Browser launched. Navigating to URL...")
            self.logger.debug(f"URL: {self.source_url}")

            page.goto(self.source_url)
            self.logger.info("Page loaded. Waiting for network idle...")

            page.wait_for_load_state("networkidle")
            self.logger.info("Network idle. Waiting for decrypted content (#plaintext)...")

            page.wait_for_selector("#plaintext li a", state="visible", timeout=60000)
            self.logger.info("Content visible. Extracting links...")

            self.links = page.eval_on_selector_all(
                "#plaintext li a", "elements => elements.map(el => el.href)"
            )
            self.logger.info(f"Found {len(self.links)} links. Writing to {self.output_file}...")

            with open(self.output_file, "w") as f:
                for link in self.links:
                    f.write(link + "\n")

            browser.close()
            self.logger.info(f"All done! {len(self.links)} links saved to {self.output_file}")

        return self.links


if __name__ == "__main__":
        url = os.getenv("SOURCE_URL", None)
        if not url:
            raise Exception("SOURCE_URL not set in .env file. Please set it to the URL of the paste containing the links.")

        extractor = LinkExtractor(source_url=url)
        extractor.extract()