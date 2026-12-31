"""Bobina — Fast, clean video & audio downloader."""

__version__ = "1.0.0"

from .downloader import (
    QUALITY_PRESETS,
    DownloadResult,
    build_yt_dlp_command,
    download_media,
    find_binary,
    format_size,
    get_tool_status,
    is_valid_url,
)

__all__ = [
    "__version__",
    "QUALITY_PRESETS",
    "DownloadResult",
    "build_yt_dlp_command",
    "download_media",
    "find_binary",
    "format_size",
    "get_tool_status",
    "is_valid_url",
]
