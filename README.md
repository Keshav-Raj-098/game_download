# Game Download

CLI tool to extract and download game files from FitGirl paste links.

## Setup

```bash
# Install dependencies
uv sync

# Install Playwright browser
playwright install chromium
```

Create a `.env` file:

```env
BRAVE_APPLICATION_PATH="C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
DOWNLOAD_DIR="D:\Games\MyGame"
SOURCE_URL="https://paste.fitgirl-repacks.site/?xxxx#yyyy"
```

## Usage

```bash
# Full pipeline: extract links + download all files
uv run main.py run

# Extract links only (saves to links.txt)
uv run main.py extract

# Download from existing links.txt
uv run main.py download
```

### Override .env values with CLI args

```bash
uv run main.py extract --url "https://paste.fitgirl-repacks.site/?xxxx#yyyy"
uv run main.py download -d "D:\Games\AnotherGame"
uv run main.py run --url "..." -d "D:\Games\Test"
```

### Other flags

| Flag | Description |
|------|-------------|
| `-v, --verbose` | Enable debug logging |
| `--browser` | Path to Brave executable |
| `-o, --output` | Output links file (default: `links.txt`) |
| `-i, --input` | Input links file (default: `links.txt`) |
| `-d, --dir` | Download directory |

```bash
# Show help
uv run main.py -h
uv run main.py download -h
```

## How it works

1. **Extract** — Opens the paste URL in headless Brave, waits for PrivateBin to decrypt, scrapes all download links
2. **Download** — Visits each link, extracts the real download URL from page JS, downloads with a live progress bar

## Logs

- Console: timestamped info messages
- `extract_link.log` / `download.log`: full debug logs
