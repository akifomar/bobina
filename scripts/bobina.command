#!/usr/bin/env bash
set -euo pipefail

DIR="$HOME/.bobina"
if [ ! -x "$DIR/yt-dlp" ] && [ -x "$HOME/.church-downloader/yt-dlp" ]; then
    DIR="$HOME/.church-downloader"
fi

YT_DLP="$DIR/yt-dlp"
FFMPEG="$DIR/ffmpeg"
export PATH="$DIR:$PATH"

if [ ! -x "$YT_DLP" ]; then
    echo "Bobina tools not found. Run scripts/setup.sh first."
    read -r -p "Press Enter to close..."
    exit 1
fi

clear
echo "========================================="
echo "             Bobina CLI"
echo "========================================="
echo ""
read -r -p "Paste video URL: " URL
echo ""
echo "Downloading to ~/Downloads..."
echo ""

ARGS=(
    --no-playlist
    -f "bestvideo[ext=mp4][vcodec^=hvc1]+bestaudio[ext=m4a]/bestvideo[ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
    --merge-output-format mp4
    --postprocessor-args "Merger+ffmpeg:-movflags +faststart"
    -o "$HOME/Downloads/%(title)s.%(ext)s"
)
if [ -x "$FFMPEG" ]; then
    ARGS+=(--ffmpeg-location "$FFMPEG")
fi

"$YT_DLP" "${ARGS[@]}" "$URL"

echo ""
echo "Done! Check your ~/Downloads folder."
read -r -p "Press Enter to close..."
