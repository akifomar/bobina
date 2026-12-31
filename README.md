<p align="center">
  <img src="assets/banner.svg" alt="Bobina — Fast, clean video & audio downloader" width="100%" />
</p>

<p align="center">
  <strong>Bobina</strong> (<em>reel</em> in Spanish, Italian, and Portuguese) is a clean, lightweight web and CLI downloader powered by <code>yt-dlp</code>, <code>ffmpeg</code>, and <code>deno</code>.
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

## Project Structure

```text
bobina/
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
├── LICENSE
└── README.md
```

## Running Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## License

MIT — Copyright (c) 2026 Akif Omar
