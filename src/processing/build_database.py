"""Incrementally transform raw Cricsheet tables into the curated DuckDB database."""
from pathlib import Path
import duckdb

from src.paths import RAW_DATABASE_PATH, PROCESSED_DATABASE_PATH
from src.processing.cleaning import standardize_match_seasons

PROCESSING_VERSION = "3"


def _quote_identifier(value):
    return '"' + value.replace('"', '""') + '"'


def _sql_string(value):
    return "'" + str(value).replace("'", "''") + "'"


def _database_tables(con, database_name):
    return {
        row[0] for row in con.execute(
            "SELECT table_name FROM duckdb_tables() "
            "WHERE database_name=? AND schema_name='main'",
            [database_name],
        ).fetchall()
    }


def _columns(con, database_name, table_name):
    return [
        row[0] for row in con.execute(
            "SELECT column_name FROM duckdb_columns() "
            "WHERE database_name=? AND schema_name='main' AND table_name=? "
            "ORDER BY column_index",
            [database_name, table_name],
        ).fetchall()
    ]


def build_processed_database(
    raw_path=RAW_DATABASE_PATH,
    processed_path=PROCESSED_DATABASE_PATH,
    force_rebuild=False,
):
    """Update only changed match records; never write to the raw database."""
    raw_path = Path(raw_path).resolve()
    processed_path = Path(processed_path).resolve()
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw DuckDB database not found: {raw_path}")
    if raw_path == processed_path:
        raise ValueError("Raw and processed database paths must be different.")

    processed_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(processed_path))
    try:
        con.execute(f"ATTACH {_sql_string(raw_path)} AS raw (READ_ONLY)")
        con.execute(
            "CREATE TABLE IF NOT EXISTS processing_metadata "
            "(key VARCHAR PRIMARY KEY, value VARCHAR)"
        )
        previous = con.execute(
            "SELECT value FROM processing_metadata WHERE key='processing_version'"
        ).fetchone()
        rebuild = force_rebuild or previous is None or previous[0] != PROCESSING_VERSION

        raw_tables = _database_tables(con, "raw")
        if "ingestion_manifest" not in raw_tables:
            raise RuntimeError(
                "Raw database has no ingestion_manifest. Run raw ingestion first."
            )

        processed_database_name = con.execute("SELECT current_database()").fetchone()[0]
        processed_tables = _database_tables(con, processed_database_name)
        if not rebuild:
            for table in raw_tables:
                raw_columns = _columns(con, "raw", table)
                if table not in processed_tables:
                    rebuild = True
                    break
                processed_columns = _columns(con, processed_database_name, table)
                expected_columns = raw_columns + (
                    ["source_season"]
                    if table == "matches" and "source_season" not in raw_columns
                    else []
                )
                if processed_columns != expected_columns:
                    rebuild = True
                    break

        if rebuild:
            con.execute("DROP VIEW IF EXISTS v_delivery_summary")
            for table in processed_tables:
                if table != "processing_metadata":
                    con.execute(f"DROP TABLE IF EXISTS {_quote_identifier(table)}")
            processed_tables = set()

        raw_hashes = dict(
            con.execute(
                "SELECT match_id, source_sha256 FROM raw.ingestion_manifest"
            ).fetchall()
        )
        raw_ids = set(raw_hashes)

        if rebuild or "ingestion_manifest" not in processed_tables:
            changed_ids = raw_ids
            removed_ids = set()
        else:
            processed_hashes = dict(
                con.execute(
                    "SELECT match_id, source_sha256 FROM ingestion_manifest"
                ).fetchall()
            )
            changed_ids = {
                match_id
                for match_id, digest in raw_hashes.items()
                if processed_hashes.get(match_id) != digest
            }
            removed_ids = set(processed_hashes) - raw_ids

        if changed_ids or removed_ids or rebuild:
            con.execute("BEGIN TRANSACTION")
            try:
                for table in sorted(raw_tables):
                    qtable = _quote_identifier(table)
                    raw_columns = _columns(con, "raw", table)
                    if "match_id" not in raw_columns:
                        continue
                    columns_sql = ", ".join(
                        _quote_identifier(column) for column in raw_columns
                    )

                    # Always create the local table if absent. This avoids confusing
                    # identically named tables in the attached raw catalog.
                    con.execute(
                        f"CREATE TABLE IF NOT EXISTS {qtable} AS "
                        f"SELECT {columns_sql} FROM raw.{qtable} WHERE FALSE"
                    )

                    all_ids = sorted(changed_ids | removed_ids)
                    if all_ids:
                        placeholders = ", ".join("?" for _ in all_ids)
                        con.execute(
                            f"DELETE FROM {qtable} "
                            f"WHERE match_id IN ({placeholders})",
                            all_ids,
                        )

                    if changed_ids:
                        ids = sorted(changed_ids)
                        placeholders = ", ".join("?" for _ in ids)
                        con.execute(
                            f"INSERT INTO {qtable} ({columns_sql}) "
                            f"SELECT {columns_sql} FROM raw.{qtable} "
                            f"WHERE match_id IN ({placeholders})",
                            ids,
                        )

                # Cleaning is applied to the processed DataFrame only.
                con.execute("DROP VIEW IF EXISTS v_delivery_summary")
                matches_df = con.execute("SELECT * FROM matches").df()
                cleaned_matches = standardize_match_seasons(matches_df)
                con.register("_cleaned_matches_df", cleaned_matches)
                con.execute(
                    "CREATE OR REPLACE TABLE matches AS "
                    "SELECT * FROM _cleaned_matches_df"
                )
                con.unregister("_cleaned_matches_df")

                con.execute("""
                    CREATE VIEW v_delivery_summary AS
                    SELECT d.*, i.batting_team, m.season, m.match_date, m.venue, m.city
                    FROM deliveries d
                    JOIN innings i USING(match_id, innings_number)
                    JOIN matches m USING(match_id)
                """)
                con.execute(
                    "INSERT OR REPLACE INTO processing_metadata "
                    "VALUES ('processing_version', ?)",
                    [PROCESSING_VERSION],
                )
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise

        season_counts = con.execute(
            "SELECT season, COUNT(*) AS match_count FROM matches "
            "GROUP BY season ORDER BY TRY_CAST(season AS INTEGER)"
        ).df()
        return {
            "raw_matches": len(raw_ids),
            "processed_matches": len(raw_ids),
            "matches_changed": len(changed_ids),
            "matches_removed": len(removed_ids),
            "season_counts": season_counts,
            "processed_path": processed_path,
        }
    finally:
        con.close()
