<p align="center">
  <img src="assets/banner.svg" alt="Bobina — Fast, clean video & audio downloader" width="100%" />
</p>

<p align="center">
  <strong>Bobina</strong> (<em>reel</em> in Spanish, Italian, and Portuguese) is a clean, lightweight web and CLI downloader powered by <code>yt-dlp</code>, <code>ffmpeg</code>, and <code>deno</code>.
</p>

<p align="center">
  <a href="https://github.com/akifomar/bobina/actions/workflows/ci.yml"><img src="https://github.com/akifomar/bobina/actions/workflows/ci.yml/badge.svg" alt="CI Status" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
</p>

---

## Features

- **Quality selector** — Choose `Best Available`, `1080p HD`, `720p`, `480p`, or `Audio Only (MP3)`.
- **Flexible saving** — Download through your browser for quick clips, or stream straight to `~/Downloads` for long videos and livestreams.
- **Standalone engine** — Automatically uses the latest `yt-dlp` binary, `deno` JS runtime, and `ffmpeg` so downloads keep working reliably even on older system Python installs.
- **Single-video safety** — Uses `--no-playlist` so pasting a link from a playlist won't unexpectedly pull the whole queue.
- **Engine status panel** — Sidebar shows live availability for `yt-dlp`, `ffmpeg`, and `deno`.
- **CLI launcher included** — Double-click `scripts/bobina.command` on macOS for a fast terminal download straight to `~/Downloads`.

## Quick Start

```bash
git clone https://github.com/akifomar/bobina.git
cd bobina
chmod +x scripts/setup.sh scripts/bobina.command
./scripts/setup.sh
```

Then start the web app:

```bash
.venv/bin/streamlit run app.py
```

Open **http://localhost:8501** in your browser.

Or use the macOS terminal launcher directly (saves to `~/Downloads`):

```bash
./scripts/bobina.command
```

## Project Structure

```text
bobina/
├── .github/workflows/
│   └── ci.yml                # Unit test workflow (Python 3.10–3.12)
├── app.py                    # Streamlit web UI
├── bobina/
│   ├── __init__.py           # Package exports & version
│   └── downloader.py         # Core download engine & binary resolution
├── scripts/
│   ├── setup.sh              # One-command installer (yt-dlp, deno, ffmpeg, venv)
│   └── bobina.command        # macOS double-click CLI launcher
├── assets/
│   └── banner.svg            # README header poster
├── tests/
│   └── test_downloader.py    # Unit tests
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

## Running Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## License

MIT — Copyright (c) 2026 Akif Omar
