import tempfile
import unittest
from pathlib import Path

from src.utils import format_duration, format_views, load_urls_from_file, validate_url


class URLValidationTests(unittest.TestCase):
    def test_accepts_exact_youtube_hosts(self):
        urls = (
            "https://www.youtube.com/watch?v=abc",
            "https://youtube.com/playlist?list=abc",
            "https://m.youtube.com/watch?v=abc",
            "https://music.youtube.com/watch?v=abc",
            "https://youtu.be/abc",
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertTrue(validate_url(url))

    def test_rejects_lookalikes_and_unsafe_urls(self):
        urls = (
            "https://youtube.com.attacker.example/watch?v=x",
            "https://attacker.example/youtube.com",
            "javascript://youtube.com/watch?v=x",
            "file://youtube.com/watch?v=x",
            "http://youtube.com/watch?v=x",
            "https://youtube.com@attacker.example/watch?v=x",
            "https://user:pass@youtube.com/watch?v=x",
            "https://youtube.com.evil/",
            "https://youtube.com:bad/watch?v=x",
            "https://youtube.com:8443/watch?v=x",
            "https://youtube.com",
            " https://youtube.com/watch?v=x",
            "https://youtube.com/watch?v=x\n",
            "",
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertFalse(validate_url(url))

    def test_bulk_file_rejects_invalid_line(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "urls.txt"
            path.write_text("# comment\nhttps://youtu.be/abc\nhttps://evil.example/x\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_urls_from_file(path)

    def test_bulk_file_accepts_valid_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "urls.txt"
            path.write_text("# comment\n\nhttps://youtu.be/abc\n", encoding="utf-8")
            self.assertEqual(load_urls_from_file(path), ["https://youtu.be/abc"])

    def test_formatters(self):
        self.assertEqual(format_duration(65), "01:05")
        self.assertEqual(format_duration(3661), "01:01:01")
        self.assertEqual(format_views(1500), "1.5K")
        self.assertEqual(format_views(None), "Unknown")


if __name__ == "__main__":
    unittest.main()
