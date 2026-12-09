import tempfile
import unittest
from pathlib import Path

from src.downloader import YouTubeDownloader


class DownloaderSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.downloader = YouTubeDownloader(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_output_directory_is_resolved(self):
        self.assertEqual(self.downloader.output_dir, Path(self.temp_dir.name).resolve())

    def test_rejects_invalid_hosts_before_network(self):
        with self.assertRaises(ValueError):
            self.downloader._check_url("https://youtube.com.attacker.example/watch?v=x")

    def test_no_shell_exec_or_plugin_options(self):
        options = self.downloader.get_ydl_opts()
        self.assertNotIn("exec", options)
        self.assertNotIn("postprocessors", options)
        self.assertNotIn("plugin_dirs", options)
        self.assertFalse(options["overwrites"])
        self.assertTrue(options["restrictfilenames"])

    def test_playlist_start_index_sets_playlist_items(self):
        options = self.downloader.get_ydl_opts(playlist=True, start_index=12)
        self.assertEqual(options["playlist_items"], "12:")

    def test_rejects_invalid_playlist_start_index(self):
        with self.assertRaises(ValueError):
            self.downloader.get_ydl_opts(playlist=True, start_index=0)

    def test_rejects_unsupported_format_combinations(self):
        with self.assertRaises(ValueError):
            self.downloader.get_ydl_opts("video", "best", "mp3")
        with self.assertRaises(ValueError):
            self.downloader.get_ydl_opts("audio", "8k", "mp3")


if __name__ == "__main__":
    unittest.main()
