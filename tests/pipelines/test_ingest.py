"""Tests for loading complete Cricsheet JSON documents into raw DuckDB."""
import json
import tempfile
import unittest
from pathlib import Path

import duckdb

from pipelines.ingestion.ingest import load_raw_matches


class RawDuckDBIngestionTests(unittest.TestCase):
    """Verify lossless storage and idempotent updates of raw match documents."""

    def test_creates_database_and_preserves_complete_json(self) -> None:
        """Store nested and optional source fields without flattening or filtering."""
        payload = {
            "meta": {"data_version": "1.3.0", "revision": 2},
            "info": {
                "teams": ["Team A", "Team B"],
                "optional_source_field": {"nested_value": 42},
            },
            "innings": [
                {"overs": [{"deliveries": [{"runs": {"total": 4}}]}]}
            ],
        }
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            source_directory = root / "ipl_json"
            source_directory.mkdir()
            source_file = source_directory / "match-001.json"
            source_file.write_text(json.dumps(payload), encoding="utf-8")

            first_run = load_raw_matches(root)
            self.assertEqual(first_run["inserted"], 1)
            self.assertEqual(first_run["total_rows"], 1)
            self.assertTrue((root / "raw_ipl.duckdb").is_file())

            connection = duckdb.connect(str(root / "raw_ipl.duckdb"), read_only=True)
            try:
                stored = connection.execute(
                    "SELECT raw_json FROM raw_matches WHERE match_id = 'match-001'"
                ).fetchone()[0]
            finally:
                connection.close()
            self.assertEqual(json.loads(stored), payload)

            second_run = load_raw_matches(root)
            self.assertEqual(second_run["inserted"], 0)
            self.assertEqual(second_run["updated"], 0)
            self.assertEqual(second_run["unchanged"], 1)
            self.assertEqual(second_run["total_rows"], 1)


if __name__ == "__main__":
    unittest.main()
