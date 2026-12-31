"""Core download engine and binary resolution for Bobina."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import Dict, List, Optional
from urllib.parse import urlparse

TOOLS_DIRS: List[str] = [
    os.path.expanduser("~/.bobina"),
    os.path.expanduser("~/.church-downloader"),
]

QUALITY_PRESETS: Dict[str, str] = {
    "Best Available": (
        "bestvideo[ext=mp4][vcodec^=hvc1]+bestaudio[ext=m4a]/"
        "bestvideo[ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/"
        "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
        "best[ext=mp4]/best"
    ),
    "1080p HD": (
        "bestvideo[height<=1080][ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/"
        "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/"
        "best[height<=1080][ext=mp4]/best[height<=1080]/best"
    ),
    "720p": (
        "bestvideo[height<=720][ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/"
        "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/"
        "best[height<=720][ext=mp4]/best[height<=720]/best"
    ),
    "480p": (
        "bestvideo[height<=480][ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/"
        "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/"
        "best[height<=480][ext=mp4]/best[height<=480]/best"
    ),
    "Audio Only (MP3)": "bestaudio/best",
}


@dataclass
class DownloadResult:
    filepath: str
    title: str
    size_bytes: int
    extension: str
    mime_type: str


def is_valid_url(url: str) -> bool:
    """Return True if *url* looks like an HTTP(S) URL with a host."""
    if not url or not isinstance(url, str):
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def format_size(num_bytes: int) -> str:
    """Format a byte count into a human-readable string."""
    size = float(max(0, num_bytes))
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


def _is_executable(path: str) -> bool:
    return os.path.isfile(path) and os.access(path, os.X_OK)


def find_binary(name: str) -> Optional[str]:
    """Locate a binary across Bobina's tool directories, PATH, and fallbacks."""
    for directory in TOOLS_DIRS:
        candidate = os.path.join(directory, name)
        if _is_executable(candidate):
            return candidate

    found = shutil.which(name)
    if found:
        return found

    if name == "ffmpeg":
        try:
            import imageio_ffmpeg

            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if exe and _is_executable(exe):
                return exe
        except Exception:
            return None

    return None


def get_tool_status() -> Dict[str, Optional[str]]:
    """Return resolved paths (or None) for yt-dlp, ffmpeg, and deno."""
    return {
        "yt-dlp": find_binary("yt-dlp"),
        "ffmpeg": find_binary("ffmpeg"),
        "deno": find_binary("deno"),
    }


def get_tool_env() -> Dict[str, str]:
    """Return a copy of os.environ with available tool directories on PATH."""
    env = os.environ.copy()
    existing_dirs = [d for d in TOOLS_DIRS if os.path.isdir(d)]
    if existing_dirs:
        env["PATH"] = os.pathsep.join(existing_dirs) + os.pathsep + env.get("PATH", "")
    return env


def build_yt_dlp_command(
    url: str,
    output_dir: str,
    quality: str = "Best Available",
    yt_dlp_path: Optional[str] = None,
    ffmpeg_path: Optional[str] = None,
) -> List[str]:
    """Build the yt-dlp CLI command for the given URL and quality preset."""
    if quality not in QUALITY_PRESETS:
        raise ValueError(f"Unsupported quality preset: {quality}")

    binary = yt_dlp_path or "yt-dlp"
    output_template = os.path.join(output_dir, "%(title)s.%(ext)s")
    fmt = QUALITY_PRESETS[quality]

    cmd = [
        binary,
        "--no-playlist",
        "-f",
        fmt,
        "--socket-timeout",
        "30",
        "--retries",
        "3",
        "--print",
        "after_move:filepath",
        "-o",
        output_template,
    ]

    if quality == "Audio Only (MP3)":
        cmd.extend(["-x", "--audio-format", "mp3", "--audio-quality", "0"])
    else:
        cmd.extend(
            [
                "--merge-output-format",
                "mp4",
                "--postprocessor-args",
                "Merger+ffmpeg:-movflags +faststart",
            ]
        )

    if ffmpeg_path:
        cmd.extend(["--ffmpeg-location", ffmpeg_path])

    cmd.extend(["--", url.strip()])
    return cmd


_IGNORED_SUFFIXES = (".part", ".ytdl", ".temp", ".tmp")


def _list_media_files(output_dir: str) -> set[str]:
    """Return existing complete-looking filenames in *output_dir*."""
    if not os.path.isdir(output_dir):
        return set()
    return {
        f
        for f in os.listdir(output_dir)
        if not f.endswith(_IGNORED_SUFFIXES)
        and os.path.isfile(os.path.join(output_dir, f))
    }


def _resolve_output_file(
    stdout: str,
    output_dir: str,
    existing_files: Optional[set[str]] = None,
) -> str:
    """Resolve the downloaded file path from yt-dlp output or newly created files."""
    lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    if lines and os.path.isfile(lines[-1]):
        return lines[-1]

    candidates = _list_media_files(output_dir)
    if existing_files is not None:
        candidates -= existing_files

    files = sorted(
        candidates,
        key=lambda f: os.path.getmtime(os.path.join(output_dir, f)),
        reverse=True,
    )
    if not files:
        raise RuntimeError("Download finished, but no output file was found.")
    return os.path.join(output_dir, files[0])


def _mime_for_extension(ext: str) -> str:
    ext = ext.lower().lstrip(".")
    if ext == "mp3":
        return "audio/mpeg"
    if ext == "m4a":
        return "audio/mp4"
    if ext == "webm":
        return "video/webm"
    return "video/mp4"


def download_media(
    url: str,
    output_dir: str,
    quality: str = "Best Available",
    timeout: Optional[int] = None,
) -> DownloadResult:
    """Download video or audio from *url* into *output_dir*."""
    if not is_valid_url(url):
        raise ValueError("Please enter a valid http(s) URL.")
    if quality not in QUALITY_PRESETS:
        raise ValueError(f"Unsupported quality preset: {quality}")

    os.makedirs(output_dir, exist_ok=True)
    existing_files = _list_media_files(output_dir)

    yt_dlp_path = find_binary("yt-dlp")
    ffmpeg_path = find_binary("ffmpeg")

    if yt_dlp_path:
        cmd = build_yt_dlp_command(
            url=url,
            output_dir=output_dir,
            quality=quality,
            yt_dlp_path=yt_dlp_path,
            ffmpeg_path=ffmpeg_path,
        )
        result = subprocess.run(
            cmd,
            env=get_tool_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "Unknown yt-dlp error").strip()
            raise RuntimeError(err)

        filepath = _resolve_output_file(
            result.stdout, output_dir, existing_files=existing_files
        )
    else:
        import yt_dlp

        ydl_opts = {
            "outtmpl": os.path.join(output_dir, "%(title)s.%(ext)s"),
            "format": QUALITY_PRESETS[quality],
            "noplaylist": True,
            "socket_timeout": 30,
            "retries": 3,
        }
        if quality == "Audio Only (MP3)":
            ydl_opts["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "0",
                }
            ]
        else:
            ydl_opts["merge_output_format"] = "mp4"
            ydl_opts["postprocessor_args"] = {"merger": ["-movflags", "+faststart"]}
        if ffmpeg_path:
            ydl_opts["ffmpeg_location"] = ffmpeg_path

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.extract_info(url.strip(), download=True)

        filepath = _resolve_output_file("", output_dir, existing_files=existing_files)

    filename = os.path.basename(filepath)
    title, ext = os.path.splitext(filename)
    return DownloadResult(
        filepath=filepath,
        title=title,
        size_bytes=os.path.getsize(filepath),
        extension=ext.lstrip("."),
        mime_type=_mime_for_extension(ext),
    )
