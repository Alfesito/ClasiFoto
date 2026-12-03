import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from clasifoto.application import run_organization
from clasifoto.cli import main
from clasifoto.manifest_store import MANIFEST_NAME
from clasifoto.reporting import render_last_report, render_run_report
from tests.helpers import StaticReader


class ApplicationTests(unittest.TestCase):
    def test_end_to_end_copy_preserves_originals_and_reports_assignments(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            paths = []
            for index in range(41):
                path = source / f"img-{index:02}.jpg"
                path.write_bytes(f"synthetic-{index}".encode())
                paths.append((path, path.read_bytes()))
            reader = StaticReader(tags={"EXIF:DateTimeOriginal": "2024:05:18 11:10:23"})
            result = run_organization(source, destination, reader=reader)
            self.assertEqual(result.status, "completada")
            self.assertEqual(result.counts()["copied"], 41)
            self.assertTrue((destination / "2024/05-Mayo/Viaje 01/img-00.jpg").exists())
            self.assertTrue((destination / MANIFEST_NAME).exists())
            self.assertTrue(all(path.read_bytes() == original for path, original in paths))
            report = render_run_report(result)
            self.assertIn("Estado: completada", report)
            self.assertIn("ubicado bajo el mes de inicio 05-Mayo de 2024", report)
            self.assertIn("fecha: original_metadata:EXIF:DateTimeOriginal", report)
            self.assertIn("Errores de manifiesto: 0", report)

    def test_rerun_skips_same_files_and_report_command_can_read_latest_run(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            media = source / "one.jpg"
            media.write_bytes(b"synthetic")
            reader = StaticReader(tags={"EXIF:DateTimeOriginal": "2024:01:02 03:04:05"})
            first = run_organization(source, destination, reader=reader)
            second = run_organization(source, destination, reader=reader)
            self.assertEqual(first.counts()["copied"], 1)
            self.assertEqual(second.counts()["already_present"], 1)
            report = render_last_report(destination)
            self.assertIn("Estado: completada", report)
            self.assertIn("one.jpg", report)

    def test_changed_source_keeps_previous_copy_and_notifies_without_error_status(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            media = source / "one.jpg"
            media.write_bytes(b"original")
            reader = StaticReader(tags={"EXIF:DateTimeOriginal": "2024:01:02 03:04:05"})
            run_organization(source, destination, reader=reader)
            output = destination / "2024/01-Enero/one.jpg"
            media.write_bytes(b"changed")
            result = run_organization(source, destination, reader=reader)
            self.assertEqual(result.status, "completada")
            self.assertEqual(result.counts()["source_modified"], 1)
            self.assertEqual(output.read_bytes(), b"original")
            self.assertEqual(list((destination / "2024/01-Enero").glob("one*")), [output])

    def test_invalid_manifest_fails_before_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            destination.mkdir()
            (source / "one.jpg").write_bytes(b"media")
            (destination / MANIFEST_NAME).write_text("not-json", encoding="utf-8")
            result = run_organization(source, destination, reader=StaticReader())
            self.assertEqual(result.status, "fallida")
            self.assertTrue((source / "one.jpg").exists())
            self.assertFalse((destination / "2024/05-Mayo/one.jpg").exists())

    def test_metadata_error_continues_using_filesystem_date_and_marks_partial(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            media = source / "one.jpg"
            media.write_bytes(b"media")
            reader = StaticReader(tags=None, error="ExifTool warning")
            result = run_organization(source, destination, reader=reader)
            self.assertEqual(result.status, "parcial")
            self.assertEqual(result.counts()["copied"], 1)
            self.assertEqual(result.counts()["metadata_errors"], 1)

    def test_source_duplicates_create_one_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            (source / "z.jpg").write_bytes(b"same")
            (source / "a.jpg").write_bytes(b"same")
            result = run_organization(source, destination, reader=StaticReader())
            self.assertEqual(result.counts()["copied"], 1)
            self.assertEqual(result.counts()["duplicates_skipped"], 1)
            self.assertEqual(len(list(destination.rglob("*.jpg"))), 1)

    def test_metadata_error_on_duplicate_is_reported_as_partial(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            (source / "a.jpg").write_bytes(b"same")
            (source / "b.jpg").write_bytes(b"same")
            result = run_organization(
                source, destination, reader=StaticReader(tags=None, error="synthetic metadata error")
            )
            self.assertEqual(result.status, "parcial")
            self.assertEqual(result.counts()["metadata_errors"], 2)
            self.assertTrue(any("synthetic metadata error" in (item.error or "") for item in result.items))

    def test_new_trip_gets_next_number_and_keeps_previous_folder_name(self):
        class SplitDateReader:
            def read(self, path):
                day = "01" if path.name.startswith("early") else "20"
                return {"EXIF:DateTimeOriginal": f"2024:07:{day} 12:00:00"}, None

        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            for prefix in ("early",):
                for index in range(41):
                    (source / f"{prefix}-{index:02}.jpg").write_bytes(f"{prefix}{index}".encode())
            first = run_organization(source, destination, reader=SplitDateReader())
            self.assertTrue((destination / "2024/07-Julio/Viaje 01/early-00.jpg").exists())
            for index in range(41):
                (source / f"late-{index:02}.jpg").write_bytes(f"late{index}".encode())
            second = run_organization(source, destination, reader=SplitDateReader())
            self.assertTrue((destination / "2024/07-Julio/Viaje 01/early-00.jpg").exists())
            self.assertTrue((destination / "2024/07-Julio/Viaje 02/late-00.jpg").exists())
            self.assertEqual(first.status, "completada")
            self.assertEqual(second.status, "completada")

    def test_cli_organize_and_report_commands(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            (source / "one.jpg").write_bytes(b"media")
            out = io.StringIO()
            with patch("clasifoto.cli.run_organization", side_effect=lambda src, dest: run_organization(src, dest, reader=StaticReader())):
                with redirect_stdout(out):
                    code = main(["organize", str(source), str(destination)])
            self.assertEqual(code, 0)
            self.assertIn("Estado: completada", out.getvalue())
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["report", str(destination)])
            self.assertEqual(code, 0)
            self.assertIn("one.jpg", out.getvalue())

    def test_copy_failure_is_recorded_and_later_files_continue(self):
        from clasifoto.organizer import copy_without_overwrite as actual_copy

        def selective_copy(source_path, target_path):
            if source_path.name == "a.jpg":
                raise OSError("synthetic copy failure")
            return actual_copy(source_path, target_path)

        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            (source / "a.jpg").write_bytes(b"first")
            (source / "b.jpg").write_bytes(b"second")
            with patch("clasifoto.application.copy_without_overwrite", side_effect=selective_copy):
                result = run_organization(source, destination, reader=StaticReader())
            self.assertEqual(result.status, "parcial")
            self.assertEqual(result.counts()["failed"], 1)
            self.assertTrue((destination / "2024/05-Mayo/b.jpg").exists())

    def test_rename_and_source_deletion_never_remove_existing_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            original = source / "old.jpg"
            original.write_bytes(b"same")
            reader = StaticReader()
            run_organization(source, destination, reader=reader)
            destination_copy = destination / "2024/05-Mayo/old.jpg"
            original.rename(source / "new.jpg")
            renamed = run_organization(source, destination, reader=reader)
            self.assertEqual(renamed.counts()["duplicates_skipped"], 1)
            (source / "new.jpg").unlink()
            run_organization(source, destination, reader=reader)
            self.assertEqual(destination_copy.read_bytes(), b"same")
            self.assertEqual(len(list(destination.rglob("*.jpg"))), 1)

    def test_different_contents_with_same_name_get_suffix(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            (source / "one").mkdir(parents=True)
            (source / "two").mkdir()
            (source / "one" / "photo.jpg").write_bytes(b"one")
            (source / "two" / "photo.jpg").write_bytes(b"two")
            result = run_organization(source, destination, reader=StaticReader())
            self.assertEqual(result.status, "completada")
            self.assertTrue((destination / "2024/05-Mayo/photo.jpg").exists())
            self.assertTrue((destination / "2024/05-Mayo/photo (2).jpg").exists())

    def test_external_exact_duplicate_is_reused_and_manifest_has_no_media_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            destination.mkdir()
            media = source / "photo.jpg"
            media.write_bytes(b"unique-synthetic-media")
            external = destination / "existing" / "same.jpg"
            external.parent.mkdir()
            external.write_bytes(media.read_bytes())
            result = run_organization(source, destination, reader=StaticReader())
            self.assertEqual(result.counts()["duplicates_skipped"], 1)
            manifest_text = (destination / MANIFEST_NAME).read_text(encoding="utf-8")
            self.assertNotIn("unique-synthetic-media", manifest_text)
            self.assertIn("existing/same.jpg", manifest_text)

    def test_empty_compatible_scan_completes_and_counts_ignored(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            destination = base / "destination"
            source.mkdir()
            (source / "notes.txt").write_text("not media", encoding="utf-8")
            result = run_organization(source, destination, reader=StaticReader())
            self.assertEqual(result.status, "completada")
            self.assertEqual(result.ignored_count, 1)
            self.assertTrue((destination / MANIFEST_NAME).exists())
            manifest = json.loads((destination / MANIFEST_NAME).read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["runs"]), 1)
            self.assertEqual(manifest["runs"][0]["status"], "completada")
            self.assertIn("errors", manifest["runs"][0])

    def test_cli_returns_failure_code_for_invalid_paths_and_report_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["organize", str(base / "missing"), str(base / "destination")])
            self.assertEqual(code, 2)
            err = io.StringIO()
            with patch("sys.stderr", err):
                code = main(["report", str(base / "destination")])
            self.assertEqual(code, 2)
            self.assertIn("Error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
