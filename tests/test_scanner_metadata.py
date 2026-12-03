import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from clasifoto.metadata import ExifToolReader, inspect_media, parse_metadata_date, parse_partial_metadata_date
from clasifoto.scanner import PathValidationError, scan_source, validate_paths
from tests.helpers import StaticReader


class ScannerTests(unittest.TestCase):
    def test_scans_extensions_recursively_and_counts_unsupported_case_insensitively(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            dest = Path(temp) / "dest"
            (root / "nested").mkdir(parents=True)
            dest.mkdir()
            for name in ("a.JPG", "b.jpeg", "c.Png", "d.HEIC", "e.MP4", "f.avi"):
                (root / ("nested" if name.startswith(("b", "d")) else ".")).joinpath(name).write_bytes(b"x")
            result = scan_source(root, dest)
            self.assertEqual(len(result.media_paths), 5)
            self.assertEqual(result.ignored_count, 1)

    def test_rejects_equal_or_nested_paths_and_bad_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            with self.assertRaises(PathValidationError):
                validate_paths(root, root)
            with self.assertRaises(PathValidationError):
                validate_paths(root, root / "out")
            with self.assertRaises(PathValidationError):
                validate_paths(root / "missing", Path(temp) / "out")

    def test_rejects_symlink_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            alias = Path(temp) / "alias"
            alias.symlink_to(root, target_is_directory=True)
            with self.assertRaises(PathValidationError):
                validate_paths(alias, Path(temp) / "dest")

    def test_scanner_does_not_follow_symlink_directories_or_files(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "source"
            other = base / "other"
            root.mkdir()
            other.mkdir()
            (other / "secret.jpg").write_bytes(b"x")
            (root / "linkdir").symlink_to(other, target_is_directory=True)
            (root / "link.jpg").symlink_to(other / "secret.jpg")
            result = scan_source(root, base / "dest")
            self.assertEqual(result.media_paths, ())

    def test_scanner_excludes_destination_subtree_when_called_directly(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "source"
            destination = root / "organized"
            destination.mkdir(parents=True)
            (root / "a.jpg").write_bytes(b"source")
            (destination / "copy.jpg").write_bytes(b"destination")
            result = scan_source(root, destination)
            self.assertEqual([path.name for path in result.media_paths], ["a.jpg"])


class MetadataTests(unittest.TestCase):
    def test_parses_date_and_preserves_displayed_wall_time(self):
        parsed = parse_metadata_date("2024:05:18 11:10:23")
        self.assertEqual(parsed.value, datetime(2024, 5, 18, 11, 10, 23))
        self.assertTrue(parsed.has_time)
        offset = parse_metadata_date("2024-05-18T11:10:23+03:00")
        self.assertEqual(offset.value, datetime(2024, 5, 18, 11, 10, 23))

    def test_partial_date_hint_and_invalid_date(self):
        self.assertEqual(parse_partial_metadata_date("2024-05").month, 5)
        self.assertEqual(parse_partial_metadata_date("2024").year, 2024)
        self.assertIsNone(parse_metadata_date("2024:13:52 99:00:00"))

    def test_partial_year_hint_is_used_only_when_mtime_is_unavailable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            media = root / "partial.jpg"
            media.write_bytes(b"synthetic")
            reader = StaticReader(tags={"EXIF:DateTimeOriginal": "2024"})
            with patch.object(Path, "stat", side_effect=OSError("stat unavailable")):
                item = inspect_media(media, root, reader)
            self.assertIsNone(item.captured_at)
            self.assertEqual((item.year_hint, item.month_hint), (2024, None))

    def test_image_date_and_mtime_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            media = root / "img.jpg"
            media.write_bytes(b"synthetic")
            original = inspect_media(media, root, StaticReader())
            self.assertEqual(original.date_source, "original_metadata:EXIF:DateTimeOriginal")
            fallback = inspect_media(media, root, StaticReader(tags={}))
            self.assertEqual(fallback.date_source, "filesystem_mtime_estimated")
            self.assertTrue(fallback.date_has_time)

    def test_mp4_uses_quicktime_creation_date(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            media = root / "video.mp4"
            media.write_bytes(b"synthetic")
            reader = StaticReader(tags={"QuickTime:CreateDate": "2022:06:07 08:09:10"})
            item = inspect_media(media, root, reader)
            self.assertEqual(item.media_type, "video")
            self.assertEqual(item.date_source, "original_metadata:QuickTime:CreateDate")

    def test_conflicting_original_dates_are_reported_and_fallback_used(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            media = root / "img.jpg"
            media.write_bytes(b"synthetic")
            reader = StaticReader(tags={
                "EXIF:DateTimeOriginal": "2022:06:07 08:09:10",
                "XMP:DateCreated": "2023:06:07 08:09:10",
            })
            item = inspect_media(media, root, reader)
            self.assertEqual(item.date_source, "filesystem_mtime_estimated")
            self.assertIn("contradictorias", item.metadata_error)

    def test_exiftool_adapter_reports_missing_tool_without_running(self):
        with patch("clasifoto.metadata.shutil.which", return_value=None):
            reader = ExifToolReader()
        tags, error = reader.read(Path("no.jpg"))
        self.assertIsNone(tags)
        self.assertIn("ExifTool", error)

    def test_exiftool_adapter_parses_json_output(self):
        fake_result = type("Completed", (), {"returncode": 0, "stdout": json.dumps([{"EXIF:DateTimeOriginal": "2024:01:02 03:04:05"}]), "stderr": ""})()
        reader = ExifToolReader(executable="exiftool", runner=lambda *args, **kwargs: fake_result)
        tags, error = reader.read(Path("sample.jpg"))
        self.assertEqual(tags["EXIF:DateTimeOriginal"], "2024:01:02 03:04:05")
        self.assertIsNone(error)

    def test_exiftool_invocation_uses_json_read_only_metadata_arguments(self):
        calls = []
        fake_result = type("Completed", (), {"returncode": 0, "stdout": "[{}]", "stderr": ""})()

        def runner(args, **kwargs):
            calls.append((args, kwargs))
            return fake_result

        reader = ExifToolReader(executable="exiftool", runner=runner)
        reader.read(Path("sample.mp4"))
        args, kwargs = calls[0]
        self.assertIn("-json", args)
        self.assertIn("-time:all", args)
        self.assertNotIn("-overwrite_original", args)
        self.assertEqual(kwargs["timeout"], 30)


if __name__ == "__main__":
    unittest.main()
