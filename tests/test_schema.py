from datetime import date
from src.database.connection import get_connection
from src.database.schema import initialize_schema
from src.processing.build_database import build_processed_database


def test_raw_schema_preserves_source_season():
    con = get_connection(database_path=":memory:")
    try:
        initialize_schema(con)
        con.execute("INSERT INTO matches(match_id, season, match_date) VALUES (?, ?, ?)",
                    ["m1", "2007/08", date(2008, 4, 18)])
        assert con.execute("SELECT season FROM matches").fetchone()[0] == "2007/08"
    finally:
        con.close()


def test_processed_database_standardises_season_without_changing_raw(tmp_path):
    raw_path, processed_path = tmp_path / "raw.duckdb", tmp_path / "processed.duckdb"
    con = get_connection(database_path=raw_path)
    try:
        initialize_schema(con)
        con.execute(
            "INSERT INTO matches(match_id, season, match_date) VALUES "
            "('m08', '2007/08', DATE '2008-04-18'), "
            "('m10', '2009/10', DATE '2010-04-12')"
        )
        con.execute(
            "INSERT INTO ingestion_manifest(match_id, source_file, source_sha256) VALUES "
            "('m08', 'm08.json', 'hash08'), ('m10', 'm10.json', 'hash10')"
        )
    finally:
        con.close()
    result = build_processed_database(raw_path, processed_path)
    second_result = build_processed_database(raw_path, processed_path)
    raw = get_connection(database_path=raw_path, read_only=True)
    processed = get_connection(database_path=processed_path, read_only=True)
    try:
        assert raw.execute("SELECT season FROM matches ORDER BY match_id").fetchall() == [
            ("2007/08",), ("2009/10",)]
        assert processed.execute("SELECT season, source_season FROM matches ORDER BY match_id").fetchall() == [
            ("2008", "2007/08"), ("2010", "2009/10")]
        assert result["matches_changed"] == 2
        assert second_result["matches_changed"] == 0
    finally:
        raw.close()
        processed.close()
