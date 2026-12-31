#!/usr/bin/env bash
set -euo pipefail

DIR="$HOME/.bobina"
YT_DLP="$DIR/yt-dlp"
DENO="$DIR/deno"
FFMPEG="$DIR/ffmpeg"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

mkdir -p "$DIR"

OS="$(uname -s)"
ARCH="$(uname -m)"

if [ ! -f "$YT_DLP" ]; then
    echo "Installing latest yt-dlp..."
    if [ "$OS" = "Darwin" ]; then
        curl -fL "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp_macos" -o "$YT_DLP"
    else
        curl -fL "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp" -o "$YT_DLP"
    fi
    chmod +x "$YT_DLP"
    xattr -d com.apple.quarantine "$YT_DLP" 2>/dev/null || true
fi

if [ ! -f "$DENO" ]; then
    echo "Installing deno JS runtime..."
    if [ "$OS" = "Darwin" ] && [ "$ARCH" = "arm64" ]; then
        DENO_URL="https://github.com/denoland/deno/releases/latest/download/deno-aarch64-apple-darwin.zip"
    elif [ "$OS" = "Darwin" ]; then
        DENO_URL="https://github.com/denoland/deno/releases/latest/download/deno-x86_64-apple-darwin.zip"
    elif [ "$ARCH" = "aarch64" ] || [ "$ARCH" = "arm64" ]; then
        DENO_URL="https://github.com/denoland/deno/releases/latest/download/deno-aarch64-unknown-linux-gnu.zip"
    else
        DENO_URL="https://github.com/denoland/deno/releases/latest/download/deno-x86_64-unknown-linux-gnu.zip"
    fi
    curl -fL "$DENO_URL" -o "$DIR/deno.zip"
    unzip -o "$DIR/deno.zip" -d "$DIR"
    rm -f "$DIR/deno.zip"
    chmod +x "$DENO"
    xattr -d com.apple.quarantine "$DENO" 2>/dev/null || true
fi

echo "Setting up Python virtual environment..."
if [ ! -d "$ROOT_DIR/.venv" ]; then
    python3 -m venv "$ROOT_DIR/.venv"
fi
"$ROOT_DIR/.venv/bin/pip" install --upgrade pip
"$ROOT_DIR/.venv/bin/pip" install -r "$ROOT_DIR/requirements.txt"

if [ ! -e "$FFMPEG" ]; then
    if command -v ffmpeg >/dev/null 2>&1; then
        ln -sf "$(command -v ffmpeg)" "$FFMPEG"
    else
        FFMPEG_BIN="$("$ROOT_DIR/.venv/bin/python" -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')"
        ln -sf "$FFMPEG_BIN" "$FFMPEG"
    fi
fi

echo ""
echo "Bobina is ready! Run:"
echo "  .venv/bin/streamlit run app.py"
