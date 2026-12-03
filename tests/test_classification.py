import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from clasifoto.classification import classify_items, is_screenshot, month_folder
from tests.helpers import make_item


class ClassificationTests(unittest.TestCase):
    def test_screenshot_tokens_are_case_insensitive_and_not_substrings(self):
        self.assertTrue(is_screenshot("ScreenShot_001.JPG"))
        self.assertTrue(is_screenshot("2024/captura-pantalla.png"))
        self.assertFalse(is_screenshot("mycaptura.png"))
        self.assertFalse(is_screenshot("screenshotter.jpg"))

    def test_month_names_and_unknown_date_buckets(self):
        self.assertEqual(month_folder(1), "01-Enero")
        self.assertEqual(month_folder(12), "12-Diciembre")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            no_year = make_item(root, "undated.jpg", None)
            no_month = make_item(root, "year-only.jpg", None)
            no_month = type(no_month)(no_month.source_path, no_month.relative_path, "image", None, "unknown", False, None, 2024, None)
            screenshot = make_item(root, "screenshot_undated.png", None)
            assignments = dict((item.relative_path, assignment) for item, assignment in classify_items(
                [no_year, no_month, screenshot], source_root=str(root)
            ))
            self.assertEqual(assignments["undated.jpg"].category, "no_year")
            self.assertEqual(assignments["year-only.jpg"].category, "no_month")
            self.assertEqual(assignments["screenshot_undated.png"].category, "screenshots")
            self.assertIsNone(assignments["screenshot_undated.png"].year)

    def test_exact_trip_threshold_and_window_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            start = datetime(2024, 4, 1, 10)
            forty = [make_item(root, f"a{i:02}.jpg", start) for i in range(40)]
            forty_one = [make_item(root, f"b{i:02}.jpg", start) for i in range(41)]
            exact_window = [make_item(root, f"c{i:02}.jpg", start + (timedelta(hours=168) if i == 40 else timedelta(0))) for i in range(41)]
            assign_40 = dict((item.relative_path, assignment) for item, assignment in classify_items(forty, source_root=str(root)))
            assign_41 = dict((item.relative_path, assignment) for item, assignment in classify_items(forty_one, source_root=str(root)))
            assign_window = dict((item.relative_path, assignment) for item, assignment in classify_items(exact_window, source_root=str(root)))
            self.assertFalse(any(value.category == "trip" for value in assign_40.values()))
            self.assertTrue(all(value.category == "trip" for value in assign_41.values()))
            self.assertFalse(any(value.category == "trip" for value in assign_window.values()))

    def test_two_low_activity_days_split_two_qualifying_trips(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            base = datetime(2024, 5, 1, 9)
            items = []
            for day, count in ((0, 21), (1, 21), (2, 3), (3, 3), (4, 21), (5, 21)):
                for index in range(count):
                    items.append(make_item(root, f"d{day}-{index:02}.jpg", base + timedelta(days=day, minutes=index)))
            output = dict((item.relative_path, assignment) for item, assignment in classify_items(items, source_root=str(root)))
            first_names = {a.trip_name for name, a in output.items() if name.startswith(("d0-", "d1-"))}
            second_names = {a.trip_name for name, a in output.items() if name.startswith(("d4-", "d5-"))}
            quiet = [a for name, a in output.items() if name.startswith(("d2-", "d3-"))]
            self.assertEqual(len(first_names), 1)
            self.assertEqual(len(second_names), 1)
            self.assertNotEqual(first_names, second_names)
            self.assertTrue(all(a.category == "month" for a in quiet))

    def test_ten_across_two_days_does_not_split_and_cross_month_uses_start_month(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            start = datetime(2024, 1, 31, 12)
            items = []
            for index in range(16):
                items.append(make_item(root, f"early{index:02}.jpg", start))
            for index in range(16):
                items.append(make_item(root, f"late{index:02}.jpg", datetime(2024, 2, 3, 12)))
            for index in range(5):
                items.append(make_item(root, f"gap-a{index:02}.jpg", datetime(2024, 2, 1, 12)))
                items.append(make_item(root, f"gap-b{index:02}.jpg", datetime(2024, 2, 2, 12)))
            output = dict((item.relative_path, assignment) for item, assignment in classify_items(items, source_root=str(root)))
            self.assertTrue(all(value.category == "trip" for name, value in output.items() if not name.startswith("gap-")))
            self.assertTrue(all(value.category == "trip" for value in output.values()))
            self.assertEqual(len({value.trip_name for value in output.values()}), 1)
            self.assertTrue(all((value.year, value.month) == (2024, 1) for value in output.values()))

    def test_cross_year_trip_uses_start_year(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            items = []
            days = (
                (datetime(2023, 12, 31, 12), 15),
                (datetime(2024, 1, 1, 12), 15),
                (datetime(2024, 1, 2, 12), 15),
            )
            for day_index, (when, count) in enumerate(days):
                for index in range(count):
                    items.append(make_item(root, f"d{day_index}-{index:02}.jpg", when))
            output = dict((item.relative_path, assignment) for item, assignment in classify_items(items, source_root=str(root)))
            self.assertTrue(all(value.category == "trip" and value.year == 2023 and value.month == 12 for value in output.values()))

    def test_overlapping_quiet_periods_merge_into_one_pause(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            items = []
            days = (
                (datetime(2024, 6, 1, 12), 21),
                (datetime(2024, 6, 2, 12), 21),
                (datetime(2024, 6, 3, 12), 1),
                (datetime(2024, 6, 4, 12), 1),
                (datetime(2024, 6, 5, 12), 1),
                (datetime(2024, 6, 6, 12), 21),
                (datetime(2024, 6, 7, 12), 21),
            )
            for day_index, (when, count) in enumerate(days):
                for index in range(count):
                    items.append(make_item(root, f"d{day_index}-{index:02}.jpg", when))
            output = dict((item.relative_path, assignment) for item, assignment in classify_items(items, source_root=str(root)))
            first = [value for name, value in output.items() if name.startswith(("d0-", "d1-"))]
            second = [value for name, value in output.items() if name.startswith(("d5-", "d6-"))]
            quiet = [value for name, value in output.items() if name.startswith(("d2-", "d3-", "d4-"))]
            self.assertTrue(all(value.category == "trip" for value in first + second))
            self.assertTrue(all(value.category == "month" for value in quiet))
            self.assertEqual(len({value.trip_name for value in first}), 1)
            self.assertEqual(len({value.trip_name for value in second}), 1)
            self.assertNotEqual(first[0].trip_name, second[0].trip_name)

    def test_segments_not_individually_over_threshold_stay_in_month(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            items = []
            for day, count in ((0, 20), (1, 20), (2, 1), (3, 1), (4, 20), (5, 20)):
                for index in range(count):
                    items.append(make_item(root, f"d{day}-{index:02}.jpg", datetime(2024, 8, 1 + day, 12)))
            output = classify_items(items, source_root=str(root))
            self.assertTrue(all(assignment.category == "month" for _, assignment in output))

    def test_previous_trip_name_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            items = [make_item(root, f"p{i:02}.jpg", datetime(2024, 7, 1, 12)) for i in range(41)]
            previous = [{
                "source_root": str(root),
                "source_relative_path": "p00.jpg",
                "classification": {"kind": "trip", "trip_name": "Viaje 08"},
                "destination_relative_path": "2024/07-Julio/Viaje 08/p00.jpg",
            }]
            result = classify_items(items, source_root=str(root), previous_manifest_items=previous)
            self.assertTrue(all(assignment.trip_name == "Viaje 08" for _, assignment in result))


if __name__ == "__main__":
    unittest.main()
