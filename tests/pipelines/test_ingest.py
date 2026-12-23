"""Tests for complete, lossless Cricsheet extraction into raw DuckDB tables."""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

import duckdb

from pipelines.ingestion.ingest import load_cricsheet_registers, load_raw_matches


class RawDuckDBIngestionTests(unittest.TestCase):
    """Verify every major Cricsheet JSON section is available in raw DuckDB."""

    def _sample_payload(self) -> dict:
        """Build a representative Cricsheet document with nested and optional fields."""
        return {
            "meta": {
                "data_version": "1.3.0",
                "created": "2026-12-24",
                "revision": 2,
            },
            "info": {
                "balls_per_over": 6,
                "city": "Mumbai",
                "dates": ["2026-04-01"],
                "event": {
                    "name": "Indian Premier League",
                    "match_number": 1,
                    "group": "A",
                    "stage": "League",
                },
                "gender": "male",
                "match_type": "T20",
                "match_type_number": 1,
                "missing": [
                    "reviews",
                    {"powerplays": {"1": ["batting"]}},
                ],
                "officials": {
                    "match_referees": ["Referee A"],
                    "reserve_umpires": ["Reserve A"],
                    "tv_umpires": ["TV Umpire A"],
                    "umpires": ["Umpire A", "Umpire B"],
                },
                "outcome": {
                    "winner": "Mumbai Indians",
                    "by": {"wickets": 5},
                    "method": "D/L",
                },
                "overs": 20,
                "player_of_match": ["Player A"],
                "players": {
                    "Mumbai Indians": ["Player A", "Player B"],
                    "Chennai Super Kings": ["Player C"],
                },
                "registry": {
                    "people": {"Player A": "aaaaaaaa", "Umpire A": "bbbbbbbb"},
                    "venues": {"Wankhede Stadium": "cccccccc"},
                },
                "season": "2026",
                "supersubs": {"Mumbai Indians": "Player B"},
                "team_type": "club",
                "teams": ["Mumbai Indians", "Chennai Super Kings"],
                "toss": {
                    "decision": "field",
                    "winner": "Mumbai Indians",
                    "uncontested": False,
                },
                "venue": "Wankhede Stadium",
                "bowl_out": [{"bowler": "Player A", "outcome": "hit"}],
                "optional_future_info": {"nested": ["preserve", "this"]},
            },
            "innings": [
                {
                    "team": "Chennai Super Kings",
                    "absent_hurt": ["Player C"],
                    "penalty_runs": {"pre": 5, "post": 1},
                    "declared": False,
                    "forfeited": False,
                    "super_over": False,
                    "powerplays": [
                        {"from": 0.1, "to": 5.6, "type": "mandatory"}
                    ],
                    "miscounted_overs": {
                        "3": {"balls": 5, "umpire": "Umpire A"}
                    },
                    "target": {"overs": 20, "runs": 151},
                    "overs": [
                        {
                            "over": 0,
                            "deliveries": [
                                {
                                    "actual_delivery": "0.1",
                                    "batter": "Player A",
                                    "bowler": "Player C",
                                    "non_striker": "Player B",
                                    "extras": {"wides": 1},
                                    "runs": {"batter": 0, "extras": 1, "total": 1},
                                    "review": {
                                        "by": "Mumbai Indians",
                                        "umpire": "Umpire A",
                                        "batter": "Player A",
                                        "decision": "upheld",
                                        "umpires_call": False,
                                    },
                                    "replacements": {
                                        "match": [
                                            {
                                                "in": "Player D",
                                                "out": "Player B",
                                                "reason": "concussion_substitute",
                                                "team": "Chennai Super Kings",
                                            }
                                        ],
                                        "role": [
                                            {
                                                "in": "Player E",
                                                "out": "Player C",
                                                "reason": "injury",
                                                "role": "bowler",
                                            }
                                        ],
                                    },
                                    "wickets": [
                                        {
                                            "kind": "caught",
                                            "player_out": "Player A",
                                            "fielders": [
                                                {"name": "Player B"},
                                                {"name": "Player D"},
                                            ],
                                        }
                                    ],
                                    "future_delivery_field": {"must": "remain"},
                                },
                                {
                                    "actual_delivery": "0.2",
                                    "batter": "Player B",
                                    "bowler": "Player C",
                                    "non_striker": "Player A",
                                    "runs": {
                                        "batter": 4,
                                        "extras": 0,
                                        "total": 4,
                                        "non_boundary": True,
                                    },
                                },
                            ],
                        }
                    ],
                }
            ],
        }

    def test_extracts_all_sections_and_preserves_complete_json(self) -> None:
        """Create raw tables for all sections without changing the original document."""
        payload = self._sample_payload()

        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            source_directory = root / "ipl_json"
            source_directory.mkdir()
            source_file = source_directory / "match-001.json"
            source_file.write_text(
                json.dumps(payload, ensure_ascii=False),
                encoding="utf-8",
            )

            first_run = load_raw_matches(root)
            self.assertEqual(first_run["inserted"], 1)
            self.assertEqual(first_run["total_rows"], 1)
            self.assertEqual(first_run["raw_table_count"], 29)
            self.assertTrue((root / "raw_ipl.duckdb").is_file())

            connection = duckdb.connect(
                str(root / "raw_ipl.duckdb"),
                read_only=True,
            )
            try:
                stored = connection.execute(
                    "SELECT raw_json FROM raw_matches WHERE match_id = 'match-001'"
                ).fetchone()[0]
                self.assertEqual(json.loads(stored), payload)

                expected_counts = {
                    "raw_match_metadata": 1,
                    "raw_match_info": 1,
                    "raw_match_dates": 1,
                    "raw_match_teams": 2,
                    "raw_match_player_of_match": 1,
                    "raw_match_players": 3,
                    "raw_match_officials": 5,
                    "raw_match_registry": 3,
                    "raw_match_events": 1,
                    "raw_match_outcomes": 1,
                    "raw_match_tosses": 1,
                    "raw_match_bowl_outs": 1,
                    "raw_match_supersubs": 1,
                    "raw_match_missing": 2,
                    "raw_innings": 1,
                    "raw_innings_absent_hurt": 1,
                    "raw_innings_penalty_runs": 1,
                    "raw_innings_targets": 1,
                    "raw_innings_powerplays": 1,
                    "raw_innings_miscounted_overs": 1,
                    "raw_overs": 1,
                    "raw_deliveries": 2,
                    "raw_delivery_extras": 1,
                    "raw_delivery_reviews": 1,
                    "raw_delivery_replacements": 2,
                    "raw_wickets": 1,
                    "raw_wicket_fielders": 2,
                }
                for table_name, expected_count in expected_counts.items():
                    actual_count = connection.execute(
                        f"SELECT COUNT(*) FROM {table_name}"
                    ).fetchone()[0]
                    self.assertEqual(
                        actual_count,
                        expected_count,
                        msg=f"Unexpected row count in {table_name}",
                    )

                delivery = connection.execute(
                    """
                    SELECT actual_delivery, batter_runs, extras_runs, total_runs,
                           non_boundary, delivery_json
                    FROM raw_deliveries
                    WHERE match_id = 'match-001'
                      AND delivery_number = 2
                    """
                ).fetchone()
                self.assertEqual(delivery[:5], ("0.2", 4, 0, 4, True))
                self.assertEqual(
                    json.loads(delivery[5])["future_delivery_field"]["must"],
                    "remain",
                )
            finally:
                connection.close()

            # An unchanged second run must not duplicate raw or extracted records.
            second_run = load_raw_matches(root)
            self.assertEqual(second_run["inserted"], 0)
            self.assertEqual(second_run["updated"], 0)
            self.assertEqual(second_run["reprocessed_for_schema"], 0)
            self.assertEqual(second_run["unchanged"], 1)
            self.assertEqual(second_run["table_counts"]["raw_deliveries"], 2)

    def test_existing_json_only_database_is_backfilled_without_redownload(self) -> None:
        """Upgrade a previous one-table raw database from its local JSON files."""
        payload = self._sample_payload()

        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            source_directory = root / "ipl_json"
            source_directory.mkdir()
            source_file = source_directory / "match-001.json"
            raw_text = json.dumps(payload, ensure_ascii=False)
            source_file.write_text(raw_text, encoding="utf-8")

            # Simulate the earlier ingestion version that stored only raw_matches.
            import hashlib
            from datetime import datetime, timezone

            source_hash = hashlib.sha256(source_file.read_bytes()).hexdigest()
            database_path = root / "raw_ipl.duckdb"
            connection = duckdb.connect(str(database_path))
            try:
                connection.execute(
                    """
                    CREATE TABLE raw_matches (
                        source_file VARCHAR PRIMARY KEY,
                        match_id VARCHAR NOT NULL,
                        raw_json JSON NOT NULL,
                        source_sha256 VARCHAR NOT NULL,
                        loaded_at_utc TIMESTAMP WITH TIME ZONE NOT NULL
                    )
                    """
                )
                connection.execute(
                    """
                    INSERT INTO raw_matches
                    VALUES (?, ?, ?::JSON, ?, ?)
                    """,
                    [
                        "match-001.json",
                        "match-001",
                        raw_text,
                        source_hash,
                        datetime.now(timezone.utc),
                    ],
                )
            finally:
                connection.close()

            result = load_raw_matches(root)
            self.assertEqual(result["inserted"], 0)
            self.assertEqual(result["updated"], 0)
            self.assertEqual(result["reprocessed_for_schema"], 1)
            self.assertEqual(result["total_rows"], 1)
            self.assertEqual(result["table_counts"]["raw_deliveries"], 2)

    def test_changed_source_revision_replaces_only_that_match(self) -> None:
        """A revised source file refreshes its extracted rows without duplicates."""
        payload = self._sample_payload()

        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            source_directory = root / "ipl_json"
            source_directory.mkdir()
            source_file = source_directory / "match-001.json"
            source_file.write_text(json.dumps(payload), encoding="utf-8")

            load_raw_matches(root)
            payload["info"]["city"] = "Chennai"
            source_file.write_text(json.dumps(payload), encoding="utf-8")

            result = load_raw_matches(root)
            self.assertEqual(result["updated"], 1)
            self.assertEqual(result["total_rows"], 1)
            self.assertEqual(result["table_counts"]["raw_deliveries"], 2)

            connection = duckdb.connect(
                str(root / "raw_ipl.duckdb"),
                read_only=True,
            )
            try:
                city = connection.execute(
                    "SELECT city FROM raw_match_info WHERE match_id = 'match-001'"
                ).fetchone()[0]
                self.assertEqual(city, "Chennai")
            finally:
                connection.close()



    def test_loads_all_cricsheet_register_files_and_reuses_them(self) -> None:
        """Preserve people, alternate names, venues, and venue-name register data."""
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            register_directory = root / "register"
            register_directory.mkdir()

            register_rows = {
                "people.csv": (
                    ["identifier", "name", "unique_name", "key_bcci", "key_cricinfo"],
                    [
                        ["aaaaaaaa", "Player A", "Player A", "101", "1001"],
                        ["bbbbbbbb", "Official A", "Official A", "", "2002"],
                    ],
                ),
                "names.csv": (
                    ["identifier", "name"],
                    [["aaaaaaaa", "P A"]],
                ),
                "venues.csv": (
                    ["identifier", "name", "unique_name", "key_cricinfo"],
                    [["cccccccc", "Wankhede Stadium", "Wankhede Stadium, Mumbai", "1234"]],
                ),
                "venue_names.csv": (
                    ["identifier", "name"],
                    [["cccccccc", "Wankhede"]],
                ),
            }

            for filename, (headers, rows) in register_rows.items():
                with (register_directory / filename).open(
                    "w",
                    encoding="utf-8",
                    newline="",
                ) as csv_file:
                    writer = csv.writer(csv_file)
                    writer.writerow(headers)
                    writer.writerows(rows)

            first_run = load_cricsheet_registers(root)
            self.assertEqual(first_run["register_files"], 4)
            self.assertEqual(first_run["loaded"], 4)
            self.assertEqual(first_run["unchanged"], 0)
            self.assertEqual(
                first_run["table_counts"]["raw_cricsheet_people_registry"],
                2,
            )
            self.assertEqual(
                first_run["table_counts"]["raw_cricsheet_person_name_variants"],
                1,
            )
            self.assertEqual(
                first_run["table_counts"]["raw_cricsheet_venue_registry"],
                1,
            )
            self.assertEqual(
                first_run["table_counts"]["raw_cricsheet_venue_name_variants"],
                1,
            )
            self.assertEqual(first_run["table_counts"]["raw_register_state"], 4)

            connection = duckdb.connect(
                str(root / "raw_ipl.duckdb"),
                read_only=True,
            )
            try:
                external_ids = connection.execute(
                    """
                    SELECT external_ids_json
                    FROM raw_cricsheet_people_registry
                    WHERE identifier = 'aaaaaaaa'
                    """
                ).fetchone()[0]
                self.assertEqual(
                    json.loads(external_ids),
                    {"key_bcci": "101", "key_cricinfo": "1001"},
                )
            finally:
                connection.close()

            second_run = load_cricsheet_registers(root)
            self.assertEqual(second_run["loaded"], 0)
            self.assertEqual(second_run["updated"], 0)
            self.assertEqual(second_run["unchanged"], 4)
            self.assertEqual(
                second_run["table_counts"]["raw_cricsheet_people_registry"],
                2,
            )

if __name__ == "__main__":
    unittest.main()
