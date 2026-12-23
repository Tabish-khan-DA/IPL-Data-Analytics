"""Tests for safe, lossless extraction of Cricsheet archive contents."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from connectors.cricsheet.downloader import _extract_and_validate


class CricsheetExtractionTests(unittest.TestCase):
    """Check source preservation and archive path safety."""

    def test_extracts_all_files_and_preserves_json_fields(self) -> None:
        """Preserve nested JSON structures and the licence notice."""
        payload = {
            "meta": {"data_version": "1.3.0", "revision": 2},
            "info": {"teams": ["Team A", "Team B"], "optional_field": {"value": 7}},
            "innings": [{"overs": [{"deliveries": [{"runs": {"total": 4}}]}]}],
        }
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            archive_path = root / "sample.zip"
            destination = root / "extracted"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("123456.json", json.dumps(payload))
                archive.writestr("LICENSE.txt", "Cricsheet licence notice")
            files = _extract_and_validate(archive_path, destination)
            self.assertEqual(files, ["123456.json"])
            self.assertEqual(
                json.loads((destination / "123456.json").read_text(encoding="utf-8")),
                payload,
            )
            self.assertEqual(
                (destination / "LICENSE.txt").read_text(encoding="utf-8"),
                "Cricsheet licence notice",
            )

    def test_rejects_path_traversal(self) -> None:
        """Reject archive members that escape the destination folder."""
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            archive_path = root / "unsafe.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("../outside.txt", "unsafe")
            with self.assertRaises(ValueError):
                _extract_and_validate(archive_path, root / "extracted")


if __name__ == "__main__":
    unittest.main()
