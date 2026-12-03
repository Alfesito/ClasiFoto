import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from clasifoto.classification import classify_items
from clasifoto.integrity import same_content, sha256_file
from clasifoto.manifest_store import ManifestError, load_manifest, save_manifest
from clasifoto.models import Assignment
from clasifoto.organizer import copy_without_overwrite, destination_relative_path, find_duplicate_source_items
from tests.helpers import make_item


class ManifestTests(unittest.TestCase):
    def test_missing_manifest_is_first_run_and_round_trips_atomically(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            manifest, exists = load_manifest(dest)
            self.assertFalse(exists)
            self.assertEqual(manifest["schema_version"], 1)
            save_manifest(dest, manifest)
            loaded, exists = load_manifest(dest)
            self.assertTrue(exists)
            self.assertEqual(loaded, manifest)
            self.assertIn("errors", loaded["runs"][-1]) if loaded["runs"] else None

    def test_invalid_manifest_is_rejected_without_replacement(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            path = dest / ".clasifoto-manifest.json"
            path.write_text("{broken", encoding="utf-8")
            with self.assertRaises(ManifestError):
                load_manifest(dest)
            self.assertEqual(path.read_text(encoding="utf-8"), "{broken")

    def test_manifest_replace_failure_keeps_previous_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            save_manifest(dest, {"schema_version": 1, "items": [], "runs": []})
            path = dest / ".clasifoto-manifest.json"
            before = path.read_bytes()
            with patch("clasifoto.manifest_store.os.replace", side_effect=OSError("failed")):
                with self.assertRaises(ManifestError):
                    save_manifest(dest, {"schema_version": 1, "items": [{"x": 1}], "runs": []})
            self.assertEqual(path.read_bytes(), before)


class OrganizerTests(unittest.TestCase):
    def test_hash_is_stable_and_matching_hash_still_requires_exact_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = root / "first.jpg"
            second = root / "second.jpg"
            first.write_bytes(b"first synthetic content")
            second.write_bytes(b"second synthetic content")
            self.assertEqual(sha256_file(first), sha256_file(first))
            with patch("clasifoto.integrity.sha256_file", return_value="simulated-collision"):
                self.assertFalse(same_content(first, second))

    def test_destination_paths_for_month_screenshot_and_unknown_date(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            media = make_item(root, "2024/a.jpg", None)
            self.assertEqual(destination_relative_path(media, Assignment(2024, 3, "month", None, "why")), "2024/03-Marzo/a.jpg")
            self.assertEqual(destination_relative_path(media, Assignment(2024, None, "no_month", None, "why")), "2024/SIN_MES/a.jpg")
            self.assertEqual(destination_relative_path(media, Assignment(None, None, "no_year", None, "why")), "SIN_AÑO/a.jpg")
            shot = make_item(root, "screenshot.jpg", None)
            self.assertEqual(destination_relative_path(shot, Assignment(None, None, "screenshots", None, "why")), "SIN_AÑO/Capturas/screenshot.jpg")

    def test_partial_year_routes_to_sin_mes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            media = make_item(root, "partial.jpg", None)
            self.assertEqual(destination_relative_path(media, Assignment(2024, None, "no_month", None, "why")), "2024/SIN_MES/partial.jpg")

    def test_exact_duplicate_representative_is_alphabetical(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            second = make_item(root, "z.jpg", None)
            first = make_item(root, "a.jpg", None)
            first.source_path.write_bytes(b"same")
            second.source_path.write_bytes(b"same")
            representative, duplicates = find_duplicate_source_items([second, first])
            self.assertEqual(representative["z.jpg"], "a.jpg")
            self.assertEqual(duplicates["z.jpg"], "a.jpg")

    def test_copy_does_not_overwrite_and_uses_next_suffix(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.jpg"
            target = root / "dest" / "photo.jpg"
            source.write_bytes(b"new")
            target.parent.mkdir()
            target.write_bytes(b"old")
            (target.parent / "photo (2).jpg").write_bytes(b"old2")
            result = copy_without_overwrite(source, target)
            self.assertEqual(result.name, "photo (3).jpg")
            self.assertEqual(target.read_bytes(), b"old")
            self.assertEqual(result.read_bytes(), b"new")


if __name__ == "__main__":
    unittest.main()
