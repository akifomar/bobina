import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from bobina.downloader import (
    QUALITY_PRESETS,
    _mime_for_extension,
    _resolve_output_file,
    build_yt_dlp_command,
    download_media,
    find_binary,
    format_size,
    get_tool_env,
    get_tool_status,
    is_valid_url,
)


class TestHelpers(unittest.TestCase):
    def test_is_valid_url(self):
        self.assertTrue(is_valid_url("https://www.youtube.com/watch?v=jNQXAC9IVRw"))
        self.assertTrue(is_valid_url("http://example.com/video"))
        self.assertFalse(is_valid_url(""))
        self.assertFalse(is_valid_url("not-a-url"))
        self.assertFalse(is_valid_url("ftp://example.com/file.mp4"))

    def test_format_size(self):
        self.assertEqual(format_size(0), "0.0 B")
        self.assertEqual(format_size(512), "512.0 B")
        self.assertEqual(format_size(1024), "1.0 KB")
        self.assertEqual(format_size(5 * 1024 * 1024), "5.0 MB")
        self.assertEqual(format_size(2 * 1024**3), "2.0 GB")


class TestCommandBuilder(unittest.TestCase):
    def test_video_preset_command(self):
        cmd = build_yt_dlp_command(
            url="https://www.youtube.com/watch?v=jNQXAC9IVRw",
            output_dir="/tmp/out",
            quality="720p",
            yt_dlp_path="/usr/local/bin/yt-dlp",
            ffmpeg_path="/usr/local/bin/ffmpeg",
        )
        self.assertEqual(cmd[0], "/usr/local/bin/yt-dlp")
        self.assertIn("--no-playlist", cmd)
        self.assertIn("--merge-output-format", cmd)
        self.assertIn("mp4", cmd)
        self.assertIn("--postprocessor-args", cmd)
        self.assertIn("Merger+ffmpeg:-movflags +faststart", cmd)
        self.assertIn("--ffmpeg-location", cmd)
        self.assertIn("/usr/local/bin/ffmpeg", cmd)
        self.assertIn("vcodec^=avc1", QUALITY_PRESETS["720p"])
        self.assertIn(QUALITY_PRESETS["720p"], cmd)
        self.assertEqual(cmd[-2:], ["--", "https://www.youtube.com/watch?v=jNQXAC9IVRw"])

    def test_audio_only_command(self):
        cmd = build_yt_dlp_command(
            url="https://www.youtube.com/watch?v=jNQXAC9IVRw",
            output_dir="/tmp/out",
            quality="Audio Only (MP3)",
            yt_dlp_path="/usr/local/bin/yt-dlp",
        )
        self.assertIn("-x", cmd)
        self.assertIn("--audio-format", cmd)
        self.assertIn("mp3", cmd)
        self.assertNotIn("--merge-output-format", cmd)

    def test_invalid_quality_raises(self):
        with self.assertRaises(ValueError):
            build_yt_dlp_command("https://example.com", "/tmp", quality="8K Ultra")


class TestDownloadMedia(unittest.TestCase):
    def test_invalid_url_raises(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValueError):
                download_media("bad-url", tmpdir)

    @patch("bobina.downloader.find_binary")
    @patch("bobina.downloader.subprocess.run")
    def test_download_media_success_with_binary(self, mock_run, mock_find):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = os.path.join(tmpdir, "Sample Video.mp4")
            with open(out_file, "wb") as fh:
                fh.write(b"0" * 2048)

            mock_find.side_effect = lambda name: {
                "yt-dlp": "/bin/yt-dlp",
                "ffmpeg": "/bin/ffmpeg",
            }.get(name)

            mock_result = MagicMock()
            mock_result.returncode = 0
            mock_result.stdout = f"{out_file}\n"
            mock_result.stderr = ""
            mock_run.return_value = mock_result

            res = download_media(
                "https://www.youtube.com/watch?v=jNQXAC9IVRw",
                tmpdir,
                quality="1080p HD",
            )
            self.assertEqual(res.filepath, out_file)
            self.assertEqual(res.title, "Sample Video")
            self.assertEqual(res.extension, "mp4")
            self.assertEqual(res.mime_type, "video/mp4")
            self.assertEqual(res.size_bytes, 2048)

    @patch("bobina.downloader.find_binary")
    @patch("bobina.downloader.subprocess.run")
    def test_download_media_failure_raises_runtime_error(self, mock_run, mock_find):
        with tempfile.TemporaryDirectory() as tmpdir:
            mock_find.side_effect = lambda name: "/bin/yt-dlp" if name == "yt-dlp" else None

            mock_result = MagicMock()
            mock_result.returncode = 1
            mock_result.stdout = ""
            mock_result.stderr = "ERROR: Video unavailable"
            mock_run.return_value = mock_result

            with self.assertRaises(RuntimeError) as ctx:
                download_media("https://www.youtube.com/watch?v=bad", tmpdir)
            self.assertIn("Video unavailable", str(ctx.exception))

    def test_get_tool_status_keys(self):
        status = get_tool_status()
        self.assertEqual(set(status.keys()), {"yt-dlp", "ffmpeg", "deno"})

    def test_invalid_quality_raises_value_error_upfront(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValueError):
                download_media(
                    "https://www.youtube.com/watch?v=jNQXAC9IVRw",
                    tmpdir,
                    quality="8K Ultra",
                )

    def test_resolve_output_file_ignores_partial_and_existing_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            old_file = os.path.join(tmpdir, "unrelated.mp4")
            part_file = os.path.join(tmpdir, "clip.mp4.part")
            ytdl_file = os.path.join(tmpdir, "clip.mp4.ytdl")
            temp_file = os.path.join(tmpdir, "clip.temp")
            for path in (old_file, part_file, ytdl_file, temp_file):
                with open(path, "wb") as fh:
                    fh.write(b"x")

            with self.assertRaises(RuntimeError):
                _resolve_output_file("", tmpdir, existing_files={"unrelated.mp4"})

            new_file = os.path.join(tmpdir, "new_clip.mp4")
            with open(new_file, "wb") as fh:
                fh.write(b"video")
            resolved = _resolve_output_file("", tmpdir, existing_files={"unrelated.mp4"})
            self.assertEqual(resolved, new_file)

    def test_mime_for_extension(self):
        self.assertEqual(_mime_for_extension(".mp3"), "audio/mpeg")
        self.assertEqual(_mime_for_extension("m4a"), "audio/mp4")
        self.assertEqual(_mime_for_extension(".webm"), "video/webm")
        self.assertEqual(_mime_for_extension(".mp4"), "video/mp4")

    @patch("bobina.downloader.find_binary")
    def test_download_media_python_fallback(self, mock_find):
        mock_find.return_value = None
        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = os.path.join(tmpdir, "Fallback Clip.mp4")

            class FakeYDL:
                def __init__(self, opts):
                    self.opts = opts

                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def extract_info(self, url, download=True):
                    with open(out_file, "wb") as fh:
                        fh.write(b"1234")

            fake_module = SimpleNamespace(YoutubeDL=FakeYDL)
            with patch.dict(sys.modules, {"yt_dlp": fake_module}):
                res = download_media(
                    "https://www.youtube.com/watch?v=jNQXAC9IVRw",
                    tmpdir,
                    quality="720p",
                )
            self.assertEqual(res.filepath, out_file)
            self.assertEqual(res.size_bytes, 4)

    @patch("bobina.downloader.os.path.isdir", return_value=True)
    def test_get_tool_env_prepends_tool_dirs(self, _mock_isdir):
        env = get_tool_env()
        self.assertIn(os.path.expanduser("~/.bobina"), env["PATH"].split(os.pathsep))

    @patch("bobina.downloader._is_executable", return_value=False)
    @patch("bobina.downloader.shutil.which", return_value="/usr/bin/deno")
    def test_find_binary_uses_path_fallback(self, _mock_which, _mock_exec):
        self.assertEqual(find_binary("deno"), "/usr/bin/deno")


if __name__ == "__main__":
    unittest.main()
